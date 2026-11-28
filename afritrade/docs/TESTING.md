# Testing — what was actually run (honest)

**Do not claim a feature works until it has been tested.** Below is exactly
what passed in this environment (Windows, no network restrictions to testnet),
and what is not claimed.

## Automated contract tests — `cargo test -p afritrade-escrow`

**14/14 passed.** (soroban `testutils`, `mock_all_auths`, test SAC token.)
Covered: full journey + settlement + correct token balances; can't release
without evidence; unauthorized release blocked (supplier/arbiter/stranger);
only supplier accepts/submits; only buyer funds; invalid milestones (sum
mismatch, empty, non-positive); party separation (buyer≠supplier, arbiter
distinct); overfunding; dispute blocks release + arbiter-only resolve +
refund; split (sum check); no double-release/overdraw; cancel before funding;
no cancel after funding; order-not-found. Command (Windows):
`cargo +stable-x86_64-pc-windows-gnu test -p afritrade-escrow`. `cargo test exit=0`.

## WASM build — `stellar contract build --package afritrade-escrow`

**Passed.** `target/wasm32v1-none/release/afritrade_escrow.wasm` (~16.8 KB).
(Windows GNU toolchain; no MSVC `link.exe`.) Only warnings: SDK-29 `publish`
deprecation (non-fatal).

## Automated backend tests — `pytest backend/app/afritrade/tests`

**19/19 passed.** (FastAPI `TestClient`, in-memory SQLite, `FakeVerifier`,
no network, no secrets; protected files untouched; additive tables.)
Covered: creation + no-secret output; existing distinct supplier/arbiter;
milestone-sum; reject 0/negative/float amounts; party overlap; network must
be testnet; invalid Stellar address; invalid asset contract; party-only view;
role separation (accept/fund/evidence/resolve); fail-closed on-chain link
(mismatch/failed-tx); **funding not trusted without on-chain `Funded`**;
confirm requires on-chain `Released`; full happy path incl. verified tx refs;
dispute + arbiter resolution; invalid tx hash; sync reconciliation;
not-found/unknown. (`httpx`/`pytest` installed in venv; unrelated
`starlette` `httpx2` deprecation.)

## Live Stellar TESTNET integration — real, verified

- **Deploy + initialize** contract `CDV3J4QYMSMRWUGZJMYFFKU4J7ZOWBKVMHEEJKV66B7NGFZ3JLUT44GB` (testnet).
- **Real end-to-end on testnet** (Stellar CLI + native XLM SAC `CDLZFC3SYJYDZT7K67VZ75HPJVIEUVNIXF47ZG2FB2RMQQVU2HHGCYSC`,
  1 XLM; 0.4/0.6 milestones): create→accept→fund→evidence→confirm→Released,
  escrowed→0, correct SAC `transfer` events; `status="Released"`.
  Real tx hashes recorded in `docs/TESTNET.md`.
- **`StellarTestnetVerifier` against the live contract** (read-only, no keys):
  `get_order` parses `Order`/`Milestone`/`OrderStatus` + `Address`→strkey
  correctly; `escrowed()`; `asset`. **`verify_transaction`** returns SUCCESS
  for real testnet txs; rejects a nonexistent tx; correctly rejects
  `InvalidState (#6)` on-chain attempts. `parse_order` invariant checked.
- A reliable automated version ships as `afritrade/scripts/testnet_e2e.{ps1,sh}`.

## Reliable end-to-end demo

`pwsh afritrade/scripts/testnet_e2e.ps1` or `bash afritrade/scripts/testnet_e2e.sh`:
fresh contract + funded throwaway identities + full journey + asserts
`Released`/escrowed `0`. (Windows PowerShell complex-arg quoting is avoided
via `--milestones-file-path`.) `i128` args are strings; `--source-account`
takes identity names.

## Not claimed

- No production/mainnet; no real-money; no production audit.
- Frontend on-chain signing uses the **user's wallet**; my testnet proof uses
  Stellar CLI + read-only backend verification; not claiming a hardened
  Varial/Freighter wiring in my frontend (it documents the signing + paste
  `tx_hash` flow + emits exact CLI commands).
- Contract events use SDK-29 `publish` (works + verified; not yet migrated to
  `#[contractevent]`).
- No KYC/AML (would be required for real money; out of scope for testnet).
- Backend `requirements.txt` in AfriTechMind lists only `stellar-sdk`; my
  module needs AfriTechMind's existing FastAPI/SQLAlchemy/PyJWT/pwdlib;
  pytest/httpx installed separately for tests.

## Combined: real chain + my backend service + my DB

`service.create_order` -> `service.link_onchain` with `StellarTestnetVerifier`
against live testnet contract order #1: `verify_transaction` (real create tx) +
read-only `get_order` + cross-check (total=10000000, asset=XLM-SAC, parties,
milestone count) + additive `afritrade_*` rows + `onchain_linked` verified
event. **OK.** No secret keys; no protected-file changes.
