# Agent instructions — AfriTrade

AfriTrade is an **isolated AfriTechMind module** (cross-border trade escrow,
Stellar **testnet** only). Build/extend **only** inside `afritrade/` +
`stellar-contracts/contracts/afritrade-escrow/` + `backend/app/afritrade/`.
**Do not change existing AfriTechMind functionality.**

## Protected — never independently modify

`backend/app/models/entities.py`, `backend/app/database.py`,
`backend/app/routers/auth.py`, `backend/app/routers/wallet.py`,
`backend/app/main.py`, `backend/migrations/` (Alembic).
Reuse `app.database`, `app.models`, `app.routers.auth`, `app.services.security`.
**No duplicate auth, user DB, wallet, or ledger.** Mount additively via
`app.afritrade.integrate.integrate_afritrade`.

## Non-negotiables

- **Stellar testnet only.** No mainnet. No real-money transfers. No production custody.
- **Never store Stellar secret keys** in source, frontend storage, or DB. Only
  public addresses + contract ids + tx hashes. User wallet signs; backend never signs.
- **Never trust frontend claims.** Server re-verifies transaction results +
  contract state on-chain. **Fail closed.**
- Soroban contract `afritrade-escrow`: `require_auth`, party separation,
  `sum(milestones)==total`, no overfunding, no unauthorized release, no
  over-release/double-release, safe refund + dispute + arbiter, terminal
  immutability, `i128` integer base units.
- Strong input validation + authorization.
- **Don't claim a feature works until it has been tested.** Add tests; run
  `cargo test -p afritrade-escrow` + `pytest backend/app/afritrade/tests`.

## Build / test / deploy

See `stellar-contracts/AGENTS.md`, `docs/TESTNET.md`, `docs/TESTING.md`.
Soroban: `stellar contract build --package afritrade-escrow` (not `cargo build
--target wasm32v1-none`); `cargo test`; `stellar contract deploy/invoke` testnet.
On Windows use GNU toolchain to avoid MSVC `link.exe`; `i128` args are strings;
complex types via `--*-file-path`; `--source-account` = identity name.
