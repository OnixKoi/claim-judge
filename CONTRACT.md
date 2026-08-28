# X402 — $0 → $1000 RUN · Execution Plan & CONTRACT v1

> Operator: Hermes (orchestrator) · Fleet model: glm-5.3-flash lanes (cheap tier)
> Workspace: `/run/media/roshixoni/Last Drive/Hermes Vault/workspace/x402-money-run`
> Live report: `https://onixkoi.tail2973d1.ts.net/` · Report server: `report/reporter.py` (port 8020)

---

## 0. Honest framing (I owe you pushback, not a hype loop)

The x402 protocol is **real and live** (Linux Foundation-governed since Apr 2026; founder members Coinbase, Stripe,
Cloudflare, AWS, Google, Visa, Mastercard, Circle, Shopify; CDP has processed 100M+ x402 payments). It is a
sell-access rail: you wrap an endpoint/data/tool with a 402, an agent pays you in USDC (EIP-3009 gasless on Base)
and gets the resource. **You earn on the *seller* side.**

**The hard truth:** infrastructure is solved; **demand/attribution is the cold-start bottleneck.** The ecosystem
reports *one documented indie success* so far. A brand-new API listed today will **not** organically pull $1000 in a
week. So we do not bet the week on "build it and they come." We run **two prongs in parallel**:

- **Prong 1 — Fast cash (bounty/earn).** A real, well-funded x402 / stablecoin bounty that pays USDC for
  *building/integrating* something. One good one cleared = the shortest $0→$1000 path. (Lane B found bountybook.io
  jobs + Teneo / Injective / Neynar / Base incentives to validate.)
- **Prong 2 — The durable engine.** An x402-gated resource with a defensible niche, registered on live marketplaces.
  This is the repeatable income that could actually compound toward $1M.

**Probability honesty:** clearing $1000 in 7 days from $0 is **low but not zero** — it hinges on Prong 1 landing a
real bounty and/or a marketplace listing catching early-early-mover traffic. We maximize the odds by attacking both
and shipping the resource fast; we do not pretend the resource alone guarantees revenue in a week.

---

## 1. The rail (SOLVED — asset #1)

- **Wallet (receiver):** `0x254721B4f1a9C3E04B6Aab0C5f194c4BEf7353F9` (Base mainnet, 0 USDC, verified on-chain).
- **Key:** `deploy/secrets/wallet_key.txt` (chmod 0600). **Never echo the key; never commit.**
- **Answer that unblocked it:** x402's `payTo` is just an EOA address. No merchant registration, no KYC. Generate
  with `viem`/`ethers`, list as `payTo` in the 402 body. (Lane D, confirmed.)
- **Buy side (payer) EIP-3009:** gasless USDC `TransferWithAuthorization` → payer pays gas, funds settle to our
  address automatically. We do not need to sign or fund to receive.

---

## 2. Prong-1 targets (fast cash) — to confirm before committing

| Target | Why | Gate to pass (evidence) |
|---|---|---|
| bountybook.io x402/agent jobs | 20 real current postings found | Does a posting pay real USDC, no-KYC, achievable in ≤7 days by an agent? |
| Teneo "Expedition Hub" earn | x402 upgrade = "real agent monetization" | Is there a live paid task (data/query/earn) or only retroactive airdrop? |
| Injective x402 incentives | 1¢ perps data, "watch an agent pay" | Any paid integration incentive / testnet-to-mainnet reward? |
| Neynar / Farcaster x402 | existing agent ecosystem already buying | A paid task, grant, or a service we can undercut? |
| Base / Coinbase x402 grants | ecosystem bootstrapping | Any open grant for x402 tooling that pays cash? |

---

## 3. Prong-2 resource candidates (durable engine) — ranked by lane-C demand evidence

Decision rule: pick ONE resource we can genuinely build from $0 with local quality that competes on price against a
premium cloud provider in a category where supply is thin but demand real. Final pick is made once lanes A/C land.

| # | Candidate | Sell | Defensible price | From-$0 build |
|---|---|---|---|---|
| 1 | Real-time structured data / enrichment feed | per-call micro-fee | match/undercut market | free web scrape → clean JSON, local compute |
| 2 | Local-LLM task offload (Qwen-3.8B) | per-call inference | undercut cloud | llama-server already running |
| 3 | Compute/quality-check micro-service | per-call | undercut | local python + node |
| 4 | Image gen (SD1.5, GTX 1660S) | per-call | undercut cloud | existing local SD pipeline |
| 5 | Content/grounding/fact-check aux | per-call | match market | local + web |

---

## 4. Agent-team assignment (build phase)

- **Builder-A:** x402 resource server (402 challenge → verify via facilitator → serve resource). Owns
  `deploy/server/`. Self-contained, one file. Must `curl` return 402 when unpaid.
- **Builder-B:** resource implementation (the chosen #1-5 data/inference). Owns its own module.
- **Builder-C:** facilitator wiring (verify + settle via CDP x402 facilitator or self-hosted) so a real payment lands
  in our wallet. Owns `deploy/rail/`.
- **Integrator (me):** splice, `node --check`, live smoke test (unpaid→402, paid→200), verify a real USDC settlement
  into the wallet. **Never trust self-reports.**
- **Distributor:** register on live marketplace(s) once resource is live.

---

## 5. Build contract (rules for every agent)

- Edit **only your own file(s)**. Never touch the CONTRACT, the reporter, or a teammate's file.
- Each builder runs `node --check` (or `python3 -m py_compile`) on its own file before replying.
- No secrets in code. Read wallet/key from `deploy/secrets/` — do not paste the key. Print the address, never the key.
- A deliverable is only "done" when **verified** by the integrator with an actual HTTP round-trip showing 402→200
  and an on-chain settlement.
- Report status lines to `report/status.json` log so the live page reflects real progress.

---

## 6. Status ledger (append-only)

- 2026-08-27T21:28 — Run started; 4 research lanes dispatched.
- 2026-08-27T21:30 — Live report up at `https://onixkoi.tail2973d1.ts.net/`.
- 2026-08-27T21:31 — Lane D done: no-KYC rail confirmed. Base wallet `0x2547…53F9` created + verified on-chain. **Asset #1.**
- 2026-08-27T21:32 — Lane B: found bountybook.io jobs (20) — validating real-USDC pay.
