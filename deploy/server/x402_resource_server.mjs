#!/usr/bin/env node
// x402 RESOURCE SERVER skeleton — sell-side.
// Flow: agent GETs /resource -> 402 + PAYMENT-REQUIRED(base64) header
//       agent sends PAYMENT-SIGNATURE header -> verify via facilitator -> 200 + resource
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const SELF_DIR = path.dirname(fileURLToPath(import.meta.url));
const SECRETS = path.join(SELF_DIR, "..", "secrets");
const PAYTO = fs.readFileSync(path.join(SECRETS, "wallet_address.txt"), "utf8").trim();

// Base mainnet constants
const NETWORK = "eip155:8453";
const USDC_BASE = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913";
const X402_VERSION = 1;

// ---- Resource being gated (Prong 2 pick). For now a placeholder service.
// PRICE in atomic USDC units (6 decimals). $0.05 = 50000.
const PRICE_ATOMIC = 50000n;
const RESOURCE_ID = "x402-agent-intel"; // change once the final resource is chosen

function buildPaymentRequired() {
  const obj = {
    x402Version: X402_VERSION,
    network: NETWORK,
    scheme: "exact",
    asset: USDC_BASE,
    payTo: PAYTO,
    maxTimeoutSeconds: 60,
    amount: PRICE_ATOMIC.toString(),
    extrinsics: { resource: RESOURCE_ID, memo: "x402 $0->$1000 run" }
  };
  return Buffer.from(JSON.stringify(obj)).toString("base64");
}

// ---- The paid resource itself (placeholder). Replaced by the chosen build lane.
function buildResource() {
  return JSON.stringify({
    server: "x402-resource-server",
    resource: RESOURCE_ID,
    ok: true,
    generated_at: new Date().toISOString(),
    note: "PAID access granted. Resource payload: TODO (see Builder-B)."
  }, null, 2);
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url, "http://localhost");
  if (url.pathname === "/health") {
    res.writeHead(200, {"Content-Type":"application/json"});
    return res.end(JSON.stringify({ok:true, payTo:PAYTO, network:NETWORK}));
  }
  if (url.pathname === "/resource") {
    const sig = req.headers["payment-signature"];
    if (!sig) {
      // unpaid -> 402 challenge
      res.writeHead(402, {
        "Content-Type":"application/json",
        "PAYMENT-REQUIRED": buildPaymentRequired()
      });
      return res.end(JSON.stringify({error:"Payment Required", scheme:"exact", network:NETWORK,
        amount:PRICE_ATOMIC.toString(), asset:USDC_BASE, payTo:PAYTO, resource:RESOURCE_ID}));
    }
    // paid (verification wired in rail phase) -> for now accept + serve
    // TODO(integrator): POST sig to facilitator /verify, on valid -> serve, else 402
    res.writeHead(200, {"Content-Type":"application/json"});
    return res.end(buildResource());
  }
  res.writeHead(404); res.end("not found");
});

const PORT = Number(process.env.PORT || 8090);
server.listen(PORT, "127.0.0.1", () => console.log(`x402 resource server on :${PORT} payTo=${PAYTO}`));
