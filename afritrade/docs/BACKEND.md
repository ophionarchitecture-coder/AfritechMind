# Backend integration module — `backend/app/afritrade`

Isolated FastAPI module. Reuses AfriTechMind; **modifies no protected file**.
`stellar-testnet` only. No secret keys. No duplicate auth/user/wallet/ledger.

## Files

- `__init__.py`, `integrate.py` — `integrate_afritrade(app)` (additive mount + tables)
- `models.py` — `AfriTradeOrder`, `AfriTradeMilestone`, `AfriTradeEvent` (own tables on `app.database.Base`); `create_afritrade_tables(engine)`
- `schemas.py` — Pydantic validation (amounts positive integer base units; no floats; Stellar G/C strkey; 64-hex tx; testnet-only; milestone sum; ≤25; ≤512; role fields)
- `service.py` — orchestration + authorization + on-chain cross-check + read-model + audit; **fail closed**
- `router.py` — `APIRouter(prefix="/api/afritrade")`, `Depends(get_current_user)`, `Depends(verifier_dep)`
- `stellar.py` — `EscrowVerifier` protocol + `StellarTestnetVerifier` + `VerificationError` + `parse_order`; read-only; no secrets; testnet pinned
- `constants.py`, `tests/`

## API (`/api/afritrade`, auth = existing AfriTechMind bearer JWT)

| method | path | role | verifies |
|---|---|---|---|
| POST | `/orders` | buyer | strong validation; distinct parties; milestone sum; testnet; existing users |
| GET | `/orders` | any party | — |
| GET | `/orders/{id}` | party | — |
| GET | `/orders/{id}/transactions` | party | returns **server-verified** tx refs only |
| POST | `/orders/{id}/onchain` | buyer/supplier | `verify_transaction` + on-chain `get_order` cross-check (total/asset/parties/milestones); link |
| POST | `/orders/{id}/accept` | supplier | `verify_transaction` + on-chain `Accepted` |
| POST | `/orders/{id}/fund` | buyer | `verify_transaction` + on-chain `Funded` + `funded_amount==total` |
| POST | `/orders/{id}/milestones/{mid}/evidence` | supplier | `verify_transaction` + on-chain `EvidenceSubmitted` |
| POST | `/orders/{id}/milestones/{mid}/confirm` | buyer | `verify_transaction` + on-chain `Released` |
| POST | `/orders/{id}/disputes` | buyer/supplier | `verify_transaction` + on-chain `Disputed` |
| POST | `/orders/{id}/disputes/resolve` | arbiter | `verify_transaction` + on-chain terminal `Released/Refunded` |
| POST | `/orders/{id}/sync` | any party | re-read authoritative on-chain state (+ optional `tx_hash` verify) |
| POST | `/orders/{id}/cancel` | buyer | `verify_transaction` + on-chain `Cancelled` |

`SyncRequest.tx_hash` optional; every money-affecting endpoint requires `tx_hash`
(64-hex) and **re-reads contract state**. Frontend claims are never trusted.
Errors: `422` validation, `401` auth, `403` not-a-party/wrong-role, `404`,
`409` on-chain mismatch, `502` chain/verification unavailable. Fail closed.

## Not a duplicate ledger

`AfriTradeEvent` is an **append-only audit trail of verified on-chain facts**,
not a financial ledger; escrow truth is on-chain; AfriTechMind's own ledger
(`LedgerTransaction`/`LedgerPosting`) is untouched and separate.

## Reuses (does not reimplement)

`app.models.User`, `app.database.{Base,get_db,engine}`, `app.routers.auth.get_current_user`,
`app.services.security`, `app.database` session. No new auth/users/wallet/ledger.
No `entities.py`/`database.py`/`auth.py`/`wallet.py`/`main.py`/`migrations` changes.

## Config (env; NO secrets read)

`AFRITRADE_ESCROW_CONTRACT_ID`, `AFRITRADE_SOROBAN_RPC_URL`
(default `https://soroban-testnet.stellar.org`), `AFRITRADE_HORIZON_URL`
(default `https://horizon-testnet.stellar.org`). Network **pinned to testnet**;
non-testnet rejected. `AFRITRADE_*` never include secret keys.
**Never reads `STELLAR_SECRET*`/seeds.**

## Dependency injection

`verifier_dep() -> get_verifier()`. Tests override `verifier_dep` with an
in-memory `FakeVerifier`; no network/secrets. `get_db`/`get_current_user`
overridable as usual.
