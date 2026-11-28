# Core user journey + states

## Journey

1. **Buyer creates order** — `POST /api/afritrade/orders`. Supplies title,
   supplier + arbiter (AfriTechMind users, distinct; buyer≠supplier, arbiter
   distinct 3rd party), **public** Stellar addresses, `asset_code`,
   `asset_contract_id`, `total_amount` (integer base units), `milestones[]`
   (amounts must **sum to total**; count ≤ 25; strings ≤ 512). **Testnet only.**
2. **On-chain create** — buyer's wallet signs `create_order` on `afritrade-escrow`.
3. **Link on-chain** — `POST /orders/{id}/onchain` with `contract_id`,
   `onchain_order_id`, `tx_hash`. Backend verifies tx success **and**
   cross-checks on-chain `total_amount`, `asset`, parties, milestone count vs
   off-chain. Fail closed.
4. **Supplier accepts** — on-chain `accept_order`; `POST /orders/{id}/accept`.
5. **Buyer funds escrow** — on-chain `fund_escrow` (SAC transfer buyer→contract;
   no overfunding); `POST /orders/{id}/fund`. Backend re-reads on-chain
   `Funded` + `funded_amount == total`. **Not trusting the frontend.**
6. **Supplier submits milestone evidence** — on-chain `submit_milestone`
   (non-empty, ≤512); `POST /orders/{id}/milestones/{mid}/evidence`.
7. **Buyer confirms delivery** — on-chain `confirm_milestone` (releases that
   milestone's amount to supplier; blocked while disputed/unfunded;
   can't over-release); `POST /orders/{id}/milestones/{mid}/confirm`.
8. **Settlement / refund** — when all milestones released → `Released`; or
   `refund_buyer` / dispute `resolve_dispute`. Contract enforces permitted paths.
9. **Verifiable references** — `GET /orders/{id}/transactions` returns
   server-verified tx hashes; CLI prints `stellar.expert` testnet links.
10. **Dispute** — buyer or supplier `raise_dispute` (blocks release);
    **arbiter** `resolve_dispute`: `RefundBuyer` | `ReleaseSupplier` |
    `Split(buyer, supplier)` (split must sum to remaining escrowed).
    `POST /orders/{id}/disputes` + `POST /orders/{id}/disputes/resolve`.
11. **Cancel** — buyer `cancel` before funding.
12. **Sync** — `POST /orders/{id}/sync` re-reads authoritative on-chain state.

## On-chain `OrderStatus`

`Created → Accepted → Funded → Disputed → Released | Refunded`, plus
`Cancelled`. Terminal: `Released`, `Refunded`, `Cancelled`.

## On-chain `MilestoneState`

`Pending → EvidenceSubmitted → Released`, plus `Confirmed`/`Disputed`,
and `released: bool`.

## Off-chain `app_status` (read model; chain is source of truth)

`created → onchain_pending → active → disputed → released | refunded | cancelled`.

## Authorization

- **buyer**: create, fund, confirm milestones, raise dispute, cancel, view.
- **supplier**: accept, submit evidence, raise dispute, view.
- **arbiter**: resolve disputes, safe refund, view. Cannot act outside contract.
- Only parties can view; non-parties get 403.
- Backend roles re-checked; contract `require_auth` re-checked on-chain.

## Not in scope (testnet/demo)

No real-money settlement, no production custody, no mainnet, no KYC/AML
(production would add it), no automatic on-chain dispute oracle (arbiter
resolves), no fiat conversion. See `docs/SECURITY.md`.
