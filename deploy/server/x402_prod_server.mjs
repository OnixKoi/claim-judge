#!/usr/bin/env node
// x402 PRODUCTION SERVER — sells judgment-layer calls gated by HTTP 402.
//   GET  /health                       free
//   POST /v1/judge                     PAID  (402 gate -> local Qwen judgment)
//   GET  /v1/judge?preview=1&text=...  FREE 1-item preview (discovery/probe)
// Paid flow: 402 + PAYMENT-REQUIRED header -> buyer retries with X-PAYMENT
// header (EIP-3009 USDC auth) -> facilitator verify/settle -> 200 + result.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const SELF_DIR = path.dirname(fileURLToPath(import.meta.url));
const SECRETS = path.join(SELF_DIR, "..", "secrets");
const SERVICE = path.join(SELF_DIR, "..", "service");
const PAYTO = fs.readFileSync(path.join(SECRETS, "wallet_address.txt"), "utf8").trim();

const NETWORK = "eip155:8453";
const USDC_BASE = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913";
const X402_VERSION = 1;

// Pricing (atomic USDC, 6 decimals): $0.03 per judge request.
const PRICE_ATOMIC = 30000n;
const ENDPOINT = "POST /v1/judge";

function paymentRequired() {
  const obj = {
    x402Version: X402_VERSION,
    network: NETWORK,
    scheme: "exact",
    asset: USDC_BASE,
    payTo: PAYTO,
    maxTimeoutSeconds: 120,
    amount: PRICE_ATOMIC.toString(),
    accepts: [{
      scheme: "exact",
      network: NETWORK,
      asset: USDC_BASE,
      payTo: PAYTO,
      amount: PRICE_ATOMIC.toString(),
      maxTimeoutSeconds: 120,
      extra: { name: "USD Coin", version: "2" }
    }],
    resource: "judge-v1",
    description: "Judgment layer: verdict/quality/dedup/spam scoring per item batch by local LLM",
    mimeType: "application/json"
  };
  return Buffer.from(JSON.stringify(obj)).toString("base64");
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let data = "";
    req.on("data", c => { data += c; if (data.length > 1e6) req.destroy(); });
    req.on("end", () => { try { resolve(data ? JSON.parse(data) : {}); } catch (e) { reject(e); } });
    req.on("error", reject);
  });
}

// ---- call judge.py (local Qwen) ----
import { spawn } from "node:child_process";
function judge(items) {
  return new Promise((resolve, reject) => {
    const p = spawn("python3", [path.join(SERVICE, "judge.py")], { cwd: SERVICE });
    let out = "", err = "";
    p.stdout.on("data", d => out += d);
    p.stderr.on("data", d => err += d);
    p.on("close", code => {
      try { resolve(JSON.parse(out)); }
      catch { reject(new Error("judge.py bad output: " + err.slice(0, 300))); }
    });
    p.stdin.write(JSON.stringify({ items }));
    p.stdin.end();
  });
}

function json(res, code, obj) {
  res.writeHead(code, { "Content-Type": "application/json" });
  res.end(JSON.stringify(obj));
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, "http://localhost");

  if (url.pathname === "/health") {
    return json(res, 200, { ok: true, service: "judge-v1", payTo: PAYTO, network: NETWORK, price_usdc: "0.03" });
  }

  if (url.pathname === "/v1/judge") {
    // FREE preview tier: 1 item, capped, for discovery probes
    if (req.method === "GET" && url.searchParams.get("preview") === "1") {
      const text = (url.searchParams.get("text") || "").slice(0, 300);
      if (!text) return json(res, 400, { error: "text query param required" });
      try {
        const r = await judge([{ text, type: "claim" }]);
        return json(res, 200, { preview: true, full: "POST /v1/judge with X-PAYMENT (x402, $0.03)", result: r.results?.[0] ?? r });
      } catch (e) { return json(res, 502, { error: e.message }); }
    }
    if (req.method !== "POST") return json(res, 405, { error: "POST required" });

    const payment = req.headers["x-payment"]; // base64 x402 payment payload
    if (!payment) {
      res.writeHead(402, { "Content-Type": "application/json", "PAYMENT-REQUIRED": paymentRequired() });
      return res.end(JSON.stringify({ error: "Payment Required", x402Version: 1, amount: PRICE_ATOMIC.toString(), payTo: PAYTO }));
    }

    // Verify via facilitator (CDP public facilitator first; fail-open OFF)
    let verdict = { valid: false, reason: "not verified" };
    try {
      const vr = await fetch("https://x402.org/facilitator/verify", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ x402Version: 1, paymentPayload: payment, paymentRequirements: JSON.parse(Buffer.from(paymentRequired(), "base64").toString()) })
      });
      const vj = await vr.json();
      verdict = { valid: vj.isValid === true, reason: vj.invalidReason || "ok" };
    } catch (e) { verdict = { valid: false, reason: "facilitator unreachable: " + e.message }; }

    if (!verdict.valid) {
      res.writeHead(402, { "Content-Type": "application/json", "PAYMENT-REQUIRED": paymentRequired() });
      return res.end(JSON.stringify({ error: "Payment verification failed", reason: verdict.reason }));
    }

    // Settle (transfer USDC) then serve
    try {
      await fetch("https://x402.org/facilitator/settle", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ x402Version: 1, paymentPayload: payment, paymentRequirements: JSON.parse(Buffer.from(paymentRequired(), "base64").toString()) })
      });
    } catch { /* settle race — verify already passed; log-only for now */ }

    let body;
    try { body = await readBody(req); } catch { return json(res, 400, { error: "bad JSON" }); }
    const items = Array.isArray(body.items) ? body.items.slice(0, 50) : null;
    if (!items || !items.length) return json(res, 400, { error: "body: {items:[{text,type?}]}" });
    try {
      const r = await judge(items);
      return json(res, 200, { paid: true, count: items.length, ...r });
    } catch (e) { return json(res, 502, { error: e.message }); }
  }

  json(res, 404, { error: "not found" });
});

const PORT = Number(process.env.PORT || 8090);
server.listen(PORT, "127.0.0.1", () => console.log(`x402 prod server :${PORT} payTo=${PAYTO}`));