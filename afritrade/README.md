# AfriTrade — Trust Across African Borders

**AfriTrade** is an independent, modular **cross-border trade escrow** feature
that lives inside **AfriTechMind** (`AfriTechMind/`). African businesses no
longer have to choose between trusting a stranger and risking their money:
AfriTrade protects **buyers and suppliers** with **programmable trade
agreements** and **escrow settlement on the Stellar network**.

> **Stellar TESTNET only. No real-money transfers. No production custody.
> No secret keys stored. Testnet tokens are not real money.**

AfriTrade will ultimately plug into AfriTechMind's **Merchant Workspace**.

---

## Core user journey (implemented end-to-end)

1. **Buyer creates** a cross-border trade order.
2. **Supplier reviews and accepts** the order.
3. **Both parties agree** amount, asset, delivery milestones and conditions
   (on-chain `total_amount`, `asset`, `milestones`, `arbiter`).
4. **Buyer funds escrow** through a **Soroban smart contract**.
5. **Supplier submits delivery milestone evidence.**
6. **Buyer confirms delivery** or **raises a dispute.**
7. The **contract enforces** permitted **settlement or refund** (incl.
   **safe refund** + **dispute states** + **arbiter** resolution:
   `RefundBuyer` / `ReleaseSupplier` / `Split`).
8. The application displays **verifiable Stellar transaction references**
   (tx hashes + `stellar.expert` testnet links).

See [`docs/JOURNEY.md`](docs/JOURNEY.md).

---

## What's here (isolated; nothing in AfriTechMind was modified)

```
afritrade/
  README.md                 this file
  HACKATHON.md              3-5 line hackathon README
  docs/
    ARCHITECTURE.md         clear separation: frontend / backend / contract / blockchain
    JOURNEY.md              buyer-to-supplier workflow + states
    CONTRACT.md             Soroban contract API + invariants
    BACKEND.md              backend integration module + API
    SECURITY.md             security model + no-secret-keys + fail-closed verification
    TESTNET.md              Stellar testnet deployment + CONTRACT ID + demo
    TESTING.md              what was actually tested (honest) + how to re-run
    INTEGRATION.md          exact integration points + protected files untouched
    AGENTS.md
  scripts/
    testnet_e2e.ps1 / .sh   reliable end-to-end testnet demo
  frontend/                 isolated buyer/supplier/arbiter UI (static, no framework)
stellar-contracts/contracts/afritrade-escrow/   Soroban escrow contract + tests
backend/app/afritrade/                           isolated backend integration module + tests
```

**Contract:** `stellar-contracts/contracts/afritrade-escrow` (`afritrade-escrow`
crate; `soroban-sdk 29`; `#![no_std]`; WASM `afritrade_escrow.wasm`).
**Backend:** `backend/app/afritrade` (FastAPI; reuses `app.database`,
`app.models`, `app.routers.auth`, `app.services.security`).
**Frontend:** `afritrade/frontend`.
**Blockchain service:** `backend/app/afritrade/stellar.py`.

---

## Technical direction (per brief)

- **Stellar testnet only.** No mainnet. No real-money transfers. No production custody.
- **Soroban smart contract** for escrow logic.
- **Stellar SDK** (`stellar-sdk 17.0.1`, Soroban RPC + Horizon testnet) for network interaction.
- **Clear separation** between frontend, backend, contract and blockchain services.
- **Server-side verification** of transaction results + contract state (fail closed).
- **Strong input validation** + **authorization** (party + role; reuses AfriTechMind auth).
- **Automated tests** for contract + backend. Nothing claimed as working until tested.
- **No duplicate auth, user database, wallet system, or ledger.**
- **Never store Stellar secret keys** in source, frontend storage, or the database.

---

## Security highlights

See [`docs/SECURITY.md`](docs/SECURITY.md). In short: only **public** addresses;
user wallets sign on-chain; backend is read-only + verifying; **not trusting
frontend claims**; re-checks tx success + contract state; invariants prevent
unauthorized release + over-release + double-release; safe refund + dispute;
`arbiter` cannot move funds except via contract rules; no secret keys.

---

## Quick start (reliable end-to-end testnet demo)

```powershell
# Windows PowerShell
pwsh afritrade/scripts/testnet_e2e.ps1
```
```bash
# macOS / Linux
bash afritrade/scripts/testnet_e2e.sh
```
Full instructions: [`docs/TESTNET.md`](docs/TESTNET.md). Pre-deployed example
contract id + explorer link are in `docs/TESTNET.md`.

**Run tests:**
```bash
cargo +stable-x86_64-pc-windows-gnu test -p afritrade-escrow   # 14 contract tests
cd backend && .venv/bin/pytest app/afritrade/tests             # 19 backend tests (Windows: .venv\Scripts\python -m pytest app\afritrade\tests)
```

**Frontend:** open `afritrade/frontend/index.html` (serve statically), point API
at AfriTechMind backend, reuse your AfriTechMind sign-in. See `docs/INTEGRATION.md`.
