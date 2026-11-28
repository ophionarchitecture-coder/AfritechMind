# Security model

## Two hard rules (brief) → satisfied

1. **Never store Stellar secret keys in source code, frontend storage, or the
   database.** Only **public** `G…` addresses + contract `C…` ids + 64-hex tx
   hashes. No `STELLAR_SECRET*`/seeds read anywhere. On-chain signing is done
   by the **user's own wallet** (Varial/Freighter/Stellar CLI); throwaway
   testnet identities in demos live in Stellar CLI's keystore **outside the
   repo**; secrets are never printed/committed. Backend **never signs**.
2. **Never trust frontend claims that funds have been deposited or released.**
   Backend re-verifies **actual transaction results** + **contract state**
   server-side, read-only, **fail closed**. A lying caller cannot move state.

## Server-side verification (fail closed)

- `verify_transaction(tx_hash)` → Soroban RPC `get_transaction`; require
  `GetTransactionStatus.SUCCESS`; validate 64-hex; reject NOT_FOUND/FAILED.
- `get_order`/`get_milestone`/`escrowed` read-only `simulateTransaction`
  contract calls; defensive SCVal→native parsing; **fail closed** on any
  parse/read error; `Address` strkey extraction; invariant `funded-released-refunded ≥ 0`.
- On `/onchain`, cross-check on-chain vs off-chain `total_amount`, `asset`,
  `buyer`, `supplier`, `arbiter`, milestone count. Mismatch → `409`.
- Re-read after `fund`, `evidence`, `confirm`, `dispute`, `resolve`, `cancel`,
  `sync`; only update read-model when verified. **Tested**: a verifier that
  would report funded/released when not → backend refuses (no state change).

## Unauthorized release prevention (on-chain + backend)

- `require_auth()` per party; only `buyer` funds + confirms; only `supplier`
  accepts + submits evidence; only `arbiter` resolves dispute + can refund;
  `admin` cannot move funds; non-parties rejected.
- Backend re-checks `get_current_user` + role; `403`.
- Milestone can't release without `EvidenceSubmitted`; blocked while `Disputed`;
  can't over-release; no double release; terminal orders immutable.
- `resolve_dispute` `Split` must sum to remaining; can't exceed escrowed.

## Safe refund + dispute states

- `raise_dispute` → `Disputed`, blocks release; `resolve_dispute`:
  `RefundBuyer` / `ReleaseSupplier` / `Split`. `refund_buyer` returns all
  remaining escrow to buyer (buyer/arbiter). Remaining computed from on-chain
  `funded-released-refunded`. Cancellation only pre-funding.

## Input validation + authorization

- Pydantic: non-empty bounded strings; **integer base-unit amounts** (no
  floats/scientific/negatives); `total_amount>0`; milestones sum; ≤25; party
  separation; valid Stellar `G…`/`C…` strkey (`Keypair.from_public_key` for
  `G…`); 64-hex tx; **testnet-only**; existing distinct AfriTechMind users.
- Auth: `Depends(get_current_user)` (JWT, `app.services.security`, unchanged).
- Least privilege: no protected-file changes; additive tables; read-only chain.

## Testnet only / not real money

**Stellar testnet only.** Network pinned `STELLAR_TESTNET_PASSPHRASE`
`Test SDF Network ; September 2015`; testnet RPC/Horizon; `network=stellar-testnet`
enforced. **No real-money transfers, no production custody, no mainnet.**
Testnet tokens have no real value. UI states this. Not financial advice.

## Secrets hygiene

- Source/frontend/DB contain no secret keys; `.env` already gitignored;
  demo keystores outside repo; outputs redact; never log keys.
- AfriTrade adds no secret config.

## Not claimed

No production audit; no KYC/AML (would be required for real money; not here);
no mainnet; no automatic dispute oracle (arbiter); contract events use SDK-29
`publish` (deprecated alias; works + verified, not yet `#[contractevent]`).
