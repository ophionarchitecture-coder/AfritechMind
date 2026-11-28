# Soroban escrow contract — `afritrade-escrow`

Path: `stellar-contracts/contracts/afritrade-escrow/src/lib.rs`
Crate `afritrade-escrow 0.1.0`, `soroban-sdk 29`, `#![no_std]`, `contracttype`,
`contracterror`, `Result<_, Error>`. WASM `afritrade_escrow.wasm`.
**Stellar testnet only. No secret keys. No real-money custody.**

## Parties

`buyer`, `supplier`, `arbiter`, plus `admin` (recorded; cannot move funds).
`buyer != supplier`; `arbiter` distinct from both. Every mutating call uses
`require_auth()`. `admin` cannot release funds.

## State

```rust
pub struct Order {
    id: u64, buyer: Address, supplier: Address, arbiter: Address, asset: Address,
    total_amount: i128, funded_amount: i128, released_amount: i128, refunded_amount: i128,
    status: OrderStatus, milestones: Vec<Milestone>, dispute_reason: Option<String>,
}
pub struct Milestone { id: u32, description: String, amount: i128, state: MilestoneState,
                       evidence: Option<String>, released: bool }
pub struct MilestoneInput { description: String, amount: i128 }
pub enum OrderStatus { Created, Accepted, Funded, Disputed, Released, Refunded, Cancelled }
pub enum MilestoneState { Pending, EvidenceSubmitted, Confirmed, Released, Disputed }
pub enum DisputeOutcome { RefundBuyer, ReleaseSupplier, Split(i128, i128) } // tuple (Soroban has no named-field variants)
pub enum DataKey { Admin, NextOrderId, Order(u64) }   // persistent storage
pub enum Error { ... }                                // contracterror u32
```

## Entry points

| fn | who | effect |
|---|---|---|
| `initialize(admin)` | admin | one-time; records admin |
| `create_order(buyer, supplier, arbiter, asset, total_amount, milestones) -> u64` | buyer | validate; `sum(m.amount)==total_amount`; total>0; each m>0; ≤25; strings ≤512; party separation; `Created` |
| `accept_order(supplier, id)` | supplier | `Created→Accepted` |
| `cancel(caller, id)` | buyer | pre-funding; `→Cancelled`; can't cancel once funded |
| `fund_escrow(buyer, id, amount)` | buyer | SAC `transfer` buyer→contract; no overfunding; `→Funded` when `funded==total` |
| `submit_milestone(supplier, id, milestone_id, evidence)` | supplier | non-empty ≤512; `Pending/Disputed→EvidenceSubmitted`; not if released |
| `confirm_milestone(buyer, id, milestone_id)` | buyer | `EvidenceSubmitted→Released`; SAC `transfer` contract→supplier `m.amount`; can't exceed escrowed; `→Released` when all released |
| `raise_dispute(caller, id, reason)` | buyer/supplier | `Funded→Disputed`; non-empty ≤512; blocks release |
| `resolve_dispute(arbiter, id, outcome)` | arbiter | `Disputed→Released/Refunded`; `RefundBuyer`/`ReleaseSupplier` remaining; `Split(b,s)` `b+s==remaining`, `b,s≥0`; can't move more than escrowed |
| `refund_buyer(caller, id)` | buyer/arbiter | `Funded/Disputed` + remaining>0 → contract→buyer remaining; `→Refunded` |
| `get_order(id)`, `get_milestone(id,m)`, `status(id)`, `escrowed(id)`, `admin()` | any | read-only (used for server-side verification) |

## Fund-safety invariants (enforced on-chain + tested)

- `sum(milestone.amount) == total_amount`; all amounts `i128 > 0`.
- `funded_amount - released_amount - refunded_amount >= 0`; release/refund
  **cannot exceed** funds actually held; **no double release**; **no overfunding**.
- Terminal orders (`Released`, `Refunded`, `Cancelled`) cannot be mutated.
- Dispute blocks release until `arbiter` resolves.
- Only named parties + `arbiter`, each `require_auth`. No unauthorized release.
- Asset moved only via `token::Client::transfer`; only SAC `asset`.
- No secret keys stored; only public `Address`.

## Events

`created`, `accepted`, `cancelled`, `funded`, `evidence`, `released`,
`disputed`, `resolved`, `refunded` (Soroban events; currently `env.events().publish`,
SDK-29-deprecated alias; output verified in testnet runs).

## Build / test / deploy

See `docs/TESTNET.md`. (`stellar contract build --package afritrade-escrow`;
`cargo test -p afritrade-escrow`; `stellar contract deploy …`.)

## Honesty

On-chain logic is proven by **14 host tests** + a **real testnet end-to-end**
(create→accept→fund→evidence→confirm×2→`Released`, escrowed→0, correct SAC
transfers). `savings-vault` (existing) is unaffected.
