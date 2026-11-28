# Architecture — clear separation

AfriTrade deliberately separates **frontend**, **backend**, **contract**, and
**blockchain services**, and builds on AfriTechMind without duplicating it.

```
┌─────────────────────────────────────────────────────────────────────┐
│ Frontend (afritrade/frontend)                                        │
│  static UI; roles buyer/supplier/arbiter; shows orders, milestones,  │
│  verified tx refs. NEVER sees secret keys. Submits public data +     │
│  tx_hash. Reuses AfriTechMind auth token. No on-chain signing here.  │
└───────────────┬─────────────────────────────────────────────────────┘
                │ HTTPS JSON  (Authorization: Bearer <AfriTechMind JWT>)
                ▼
┌─────────────────────────────────────────────────────────────────────┐
│ Backend integration module (backend/app/afritrade)                   │
│  FastAPI router /api/afritrade; validation; AUTHORIZATION; own      │
│  read-model tables; verified audit trail. NOT a duplicate auth/     │
│  user/wallet/ledger. Source of truth = on-chain contract.           │
└───────────────┬─────────────────────────────────────────────────────┘
                │ server-side verification (read-only)                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│ Blockchain service (backend/app/afritrade/stellar.py)                │
│  Stellar TESTNET ONLY. Soroban RPC + Horizon. verify_transaction    │
│  + read-only contract calls (get_order/get_milestone/escrowed/...). │
│  Fail closed. No secret keys. No transaction signing server-side.   │
└───────────────┬─────────────────────────────────────────────────────┘
                │ signed tx submitted by USER'S OWN wallet             ▼
┌─────────────────────────────────────────────────────────────────────┐
│ Contract (stellar-contracts/contracts/afritrade-escrow)              │
│  Soroban escrow. Authoritative state. require_auth. invariants.     │
│  SAC token transfers. No secrets.                                   │
└─────────────────────────────────────────────────────────────────────┘
```

## Layer responsibilities

- **Frontend** — collect input, show state, trigger user-wallet on-chain
  signing, pass `tx_hash` to backend. No trust decisions, no secret keys.
- **Backend** — authN/authZ (reuses `app.routers.auth.get_current_user`),
  strong validation, order/milestone read-model, **independently verify**
  on-chain facts, expose verified tx references, error handling + status.
- **Contract** — escrow logic + fund safety; the authoritative truth.
- **Blockchain service** — read-only adapter to Stellar testnet; re-checks
  tx + contract state; **no keys**; no signing; network pinned to testnet.

## What AfriTrade reuses (no duplication)

- `app.models.User` — identity (no new user table).
- `app.database.Base` + `app.database.get_db` + `app.database.engine` — additive
  AfriTrade tables only (`afritrade_orders`, `afritrade_milestones`,
  `afritrade_events`).
- `app.routers.auth.get_current_user` — authentication/authorization base.
- `app.services.security` — JWT/password utilities (unchanged).
- Existing AfriTechMind **wallet**/**ledger** remain separate; AfriTrade's
  escrow lives on-chain; AfriTrade does **not** create a second ledger.
- Existing `stellar-contracts` Soroban workspace + `savings-vault` untouched;
  `afritrade-escrow` added as an extra member.

See `docs/INTEGRATION.md`.
