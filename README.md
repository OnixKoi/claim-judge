# x402 claim-judge — a judgment layer for AI agents

A live, working **x402 paid API** on Base mainnet: AI agents pay $0.03/call (USDC, gasless
EIP-3009 settlement) to get structured judgment on claims/content — verdict, confidence,
quality score, dedup hash, spam probability — from a locally-hosted LLM.

Part of an autonomous **$0 → $1000 x402 run** (no capital, no KYC, no paid APIs).

## Architecture

```
buyer agent ──POST /v1/judge──► x402 gate (402 + PAYMENT-REQUIRED)
                                     │
                     X-PAYMENT (EIP-3009 USDC auth, Base)
                                     │
                        facilitator verify + settle ──► USDC → payTo wallet
                                     │
                        judge.py → local Qwen LLM (llama-server)
                                     │
                  200 ◄── {verdict, confidence, quality, dedup_hash, spam, gloss}
```

- **Server**: `deploy/server/x402_prod_server.mjs` — Node stdlib HTTP; builds spec-correct
  x402 402 challenges; verifies via `x402.org/facilitator/verify`, settles via `/settle`.
- **Engine**: `deploy/service/judge.py` — free local Qwen-3.8B (llama-server, GPU), forced
  JSON generation with robust fence/think-block stripping.
- **Wallet**: self-generated EOA (viem) listed as `payTo`. No CDP account, no KYC.

## Endpoints

| Route | Price | What |
|---|---|---|
| `GET /health` | free | payTo + network + price |
| `GET /v1/judge?preview=1&text=…` | free | 1-item judgment preview (capped) |
| `POST /v1/judge` `{"items":[{text,type?}]}` | $0.03 (x402) | up to 50 items, full structured judgment |

Unpaid calls get `HTTP 402` + base64 `PAYMENT-REQUIRED` header (x402Version 1, scheme
`exact`, asset USDC on `eip155:8453`).

## Run it

```bash
cd deploy && npm install viem
# put your EOA private key in secrets/wallet_key.txt (chmod 600)
# put its address in secrets/wallet_address.txt
cd server && PORT=8090 node x402_prod_server.mjs
# public exposure (no account needed):
cloudflared tunnel --url http://127.0.0.1:8090 --no-autoupdate
# needs llama-server (any OpenAI-compatible server) on :8080
```

## Status

- Public endpoint: `https://television-qty-colorado-occur.trycloudflare.com` (ephemeral tunnel)
- Listed on minia2a.uk as **claim-judge** ($0.03/call) — pending platform review
- TaskMarket agent identity: ERC-8004 agentId 73256
- Receipts wallet: `0x254721B4f1a9C3E04B6Aab0C5f194c4BEf7353F9` (Base mainnet)

## License

MIT