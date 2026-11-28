# Integration with AfriTechMind + protected files

AfriTrade is **inside** AfriTechMind and **isolated**. It builds on existing
infrastructure and **does not duplicate auth, user database, wallet system, or
ledger**. It ultimately integrates into AfriTechMind's **Merchant Workspace**
without changing existing AfriTechMind functionality.

## Protected files — NOT independently modified

These are untouched (no protected file is edited by AfriTrade):

- `backend/app/models/entities.py`
- `backend/app/database.py`
- `backend/app/routers/auth.py`
- `backend/app/routers/wallet.py`
- `backend/app/main.py`
- `backend/migrations/`  (Alembic; not created/modified)

AfriTrade adds **no** Alembic migration; own additive tables via
`create_afritrade_tables`.

## How to mount (additive; documented, NOT applied to main.py)

Because `backend/app/main.py` is protected, AfriTrade does **not** edit it.
A human can mount it with a tiny additive change, or a separate runner:

```python
from app.main import app                      # existing AfriTechMind app
from app.afritrade.integrate import integrate_afritrade
integrate_afritrade(app)                      # adds /api/afritrade/* + own tables
```

`integrate_afritrade(app, create_tables=True)`:
1. `create_afritrade_tables(app.database.engine)` — `Base.metadata.create_all`
   **only** `afritrade_orders`, `afritrade_milestones`, `afritrade_events`
   (additive; existing tables untouched; no protected-file change).
2. `app.include_router(afritrade_router)`.

Equivalent minimal two-line change in `main.py` (for a human; not applied):
```python
from app.afritrade.integrate import integrate_afritrade
integrate_afritrade(app)
```
or `app.include_router(app.afritrade.router)` + `create_afritrade_tables(engine)`.

## Reused (not reimplemented)

- **Authentication/authorization:** `app.routers.auth.get_current_user` (JWT),
  `app.services.security`. No second auth system.
- **Identity:** `app.models.User`. Supplier/arbiter resolved to existing users
  (by id or email). No duplicate user table.
- **Existing AfriTechMind Merchant Workspace** (not modified): `app.routers.merchant`
  `/api/merchant/*`, `app.models.Business`, `BusinessMembership`,
  `MerchantApplication`, Alembic `backend/migrations/versions/fb1ab308f5a1_*`.
  AfriTrade is mounted **alongside** it; no change to merchant; future
  integration may reference `Business` for supplier identity (not done now).
- **Database:** `app.database.{Base, get_db, engine}`; `app.models`. No new
  session/engine; no `database.py` change.
- **Wallet/Stellar:** reuses public-address concept; **not** a duplicate
  wallet; **not** AfriTechMind's NGN internal ledger; **not** `savings-vault`.
  `wallets.stellar_public_address` pattern respected (public only; no secrets).
- **No `migrations/`.** Own additive tables created via helper.

## Stellar workspace (additive member; nothing removed)

`stellar-contracts` workspace `members = ["contracts/*"]`. Added
`stellar-contracts/contracts/afritrade-escrow/`. Existing `savings-vault`
untouched; root `Cargo.toml`/`Cargo.lock` not modified by us; shared
`soroban-sdk 29`. Build with `stellar contract build --package afritrade-escrow`.
Note: existing `savings-vault` on-chain contract is itself a hello-world stub;
AfriTrade does not rely on it.

## Blockchain service boundary

`backend/app/afritrade/stellar.py`. **`EscrowVerifier` protocol**;
`StellarTestnetVerifier` (real); tests inject `FakeVerifier`. Frontend never
talks to Stellar directly for state changes; user wallet signs; backend
re-verifies. No secret keys anywhere.

## Configuration (env; no secrets)

`AFRITRADE_ESCROW_CONTRACT_ID`, `AFRITRADE_SOROBAN_RPC_URL`,
`AFRITRADE_HORIZON_URL`. Testnet pinned. AfriTechMind's own `JWT_SECRET`,
`DATABASE_URL` reused unchanged (already handled by `app.database`/`app.services.security`).

## No change to existing behavior

No existing route/table/contract altered; no protected file edited; additive
tables; new router. Existing AfriTechMind app runs unchanged if AfriTrade is
not mounted.

## Merchant Workspace (existing + future)

AfriTechMind already has a **Merchant Workspace** (`app.routers.merchant`
`/api/merchant/*`; `Business`/`BusinessMembership`/`MerchantApplication`;
`backend/migrations` Alembic `fb1ab308f5a1_add_merchant_workspace_foundation`).
AfriTrade is an isolated module mounted **alongside** it; **no change** to
existing Merchant code; not modifying `main.py`/`entities.py`/`database.py`/
`auth.py`/`wallet.py`/`migrations`. AfriTrade currently keys suppliers to
`app.models.User`; a documented next step is referencing `Business` for
supplier identity + business-scoped escrow, **without** duplicating Merchant.
See `docs/AGENTS.md`.
