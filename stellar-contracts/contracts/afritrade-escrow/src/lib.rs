#![no_std]

//! AfriTrade — cross-border trade escrow (Soroban, Stellar testnet).
//!
//! AfriTrade protects buyers and suppliers with programmable trade agreements.
//! The buyer funds escrow; milestone evidence is submitted by the supplier;
//! the buyer confirms delivery; the contract enforces settlement or refund.
//!
//! Security invariants:
//! - Only named `buyer`, `supplier`, and `arbiter` can act, each via `require_auth`.
//! - `buyer != supplier`; `arbiter` is distinct from `buyer`/`supplier`.
//! - `sum(milestone.amount) == total_amount`; amounts are positive `i128`.
//! - `funded_amount - released_amount - refunded_amount >= 0` always; a release
//!   or refund can never exceed funds actually held in escrow by the contract.
//! - Terminal orders (`Released`, `Refunded`, `Cancelled`) cannot be mutated.
//! - A disputed order blocks releases until the `arbiter` resolves it.
//! - No secret keys are stored; only public `Address`es.
//! - Stellar testnet only in deployment; no real-money custody is provided.

use soroban_sdk::{
    contract, contracterror, contractimpl, contracttype, symbol_short, token, Address, Env, String,
    Vec,
};

/// Maximum number of milestones per order (bounds work + storage).
pub const MAX_MILESTONES: u32 = 25;
/// Maximum byte length of free-text fields.
pub const MAX_STRING_LEN: u32 = 512;

#[contracterror]
#[derive(Copy, Clone, Debug, Eq, PartialEq, PartialOrd, Ord)]
#[repr(u32)]
pub enum Error {
    AlreadyInitialized = 1,
    NotInitialized = 2,
    Unauthorized = 3,
    InvalidAmount = 4,
    InvalidMilestones = 5,
    InvalidState = 6,
    OrderNotFound = 7,
    MilestoneNotFound = 8,
    OverFunding = 9,
    InsufficientEscrow = 10,
    EmptyEvidence = 11,
    InvalidString = 12,
    SameParty = 13,
    NotParty = 14,
    InvalidOutcome = 15,
}

#[contracttype]
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum OrderStatus {
    Created,
    Accepted,
    Funded,
    Disputed,
    Released,
    Refunded,
    Cancelled,
}

#[contracttype]
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum MilestoneState {
    Pending,
    EvidenceSubmitted,
    Confirmed,
    Released,
    Disputed,
}

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct MilestoneInput {
    pub description: String,
    pub amount: i128,
}

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Milestone {
    pub id: u32,
    pub description: String,
    pub amount: i128,
    pub state: MilestoneState,
    pub evidence: Option<String>,
    pub released: bool,
}

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Order {
    pub id: u64,
    pub buyer: Address,
    pub supplier: Address,
    pub arbiter: Address,
    pub asset: Address,
    pub total_amount: i128,
    pub funded_amount: i128,
    pub released_amount: i128,
    pub refunded_amount: i128,
    pub status: OrderStatus,
    pub milestones: Vec<Milestone>,
    pub dispute_reason: Option<String>,
}

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum DisputeOutcome {
    RefundBuyer,
    ReleaseSupplier,
    Split(i128, i128),
}

#[contracttype]
pub enum DataKey {
    Admin,
    NextOrderId,
    Order(u64),
}

#[contract]
pub struct AfriTradeEscrow;

#[contractimpl]
impl AfriTradeEscrow {
    /// One-time setup. `admin` may pause nothing here; it is recorded for
    /// transparency and future governance. Cannot move funds by itself.
    pub fn initialize(env: Env, admin: Address) -> Result<(), Error> {
        if env.storage().instance().has(&DataKey::Admin) {
            return Err(Error::AlreadyInitialized);
        }
        admin.require_auth();
        env.storage().instance().set(&DataKey::Admin, &admin);
        env.storage().instance().set(&DataKey::NextOrderId, &0u64);
        Ok(())
    }

    /// Buyer creates a cross-border trade order + programmable agreement.
    /// No funds move yet. Returns the new order id.
    pub fn create_order(
        env: Env,
        buyer: Address,
        supplier: Address,
        arbiter: Address,
        asset: Address,
        total_amount: i128,
        milestones: Vec<MilestoneInput>,
    ) -> Result<u64, Error> {
        buyer.require_auth();

        if total_amount <= 0 {
            return Err(Error::InvalidAmount);
        }
        if buyer == supplier {
            return Err(Error::SameParty);
        }
        if arbiter == buyer || arbiter == supplier {
            return Err(Error::SameParty);
        }
        if milestones.is_empty() || milestones.len() > MAX_MILESTONES {
            return Err(Error::InvalidMilestones);
        }

        // Sum of milestone amounts must equal total; each > 0; strings bounded.
        let mut sum: i128 = 0;
        let mut out: Vec<Milestone> = Vec::new(&env);
        let mut idx: u32 = 0;
        for m in milestones.iter() {
            if m.amount <= 0 {
                return Err(Error::InvalidAmount);
            }
            if m.description.len() == 0 || m.description.len() > MAX_STRING_LEN {
                return Err(Error::InvalidString);
            }
            sum = sum.checked_add(m.amount).ok_or(Error::InvalidAmount)?;
            out.push_back(Milestone {
                id: idx,
                description: m.description.clone(),
                amount: m.amount,
                state: MilestoneState::Pending,
                evidence: None,
                released: false,
            });
            idx += 1;
        }
        if sum != total_amount {
            return Err(Error::InvalidMilestones);
        }

        let id = Self::next_id(&env)?;
        let order = Order {
            id,
            buyer,
            supplier,
            arbiter,
            asset,
            total_amount,
            funded_amount: 0,
            released_amount: 0,
            refunded_amount: 0,
            status: OrderStatus::Created,
            milestones: out,
            dispute_reason: None,
        };
        env.storage().persistent().set(&DataKey::Order(id), &order);
        env.storage().persistent().extend_ttl(&DataKey::Order(id), 100_000, 100_000);
        env.events().publish((symbol_short!("created"), id), order.total_amount);
        Ok(id)
    }

    /// Supplier reviews and accepts the order (terms are on-chain).
    pub fn accept_order(env: Env, supplier: Address, id: u64) -> Result<(), Error> {
        let mut order = Self::load(&env, id)?;
        if order.supplier != supplier {
            return Err(Error::Unauthorized);
        }
        supplier.require_auth();
        if order.status != OrderStatus::Created {
            return Err(Error::InvalidState);
        }
        order.status = OrderStatus::Accepted;
        Self::save(&env, &order);
        env.events().publish((symbol_short!("accepted"), id), supplier);
        Ok(())
    }

    /// Buyer can cancel before any escrow is funded.
    pub fn cancel(env: Env, caller: Address, id: u64) -> Result<(), Error> {
        let mut order = Self::load(&env, id)?;
        if order.buyer != caller {
            return Err(Error::Unauthorized);
        }
        caller.require_auth();
        if order.status != OrderStatus::Created && order.status != OrderStatus::Accepted {
            return Err(Error::InvalidState);
        }
        if order.funded_amount != 0 {
            return Err(Error::InvalidState);
        }
        order.status = OrderStatus::Cancelled;
        Self::save(&env, &order);
        env.events().publish((symbol_short!("cancelled"), id), caller);
        Ok(())
    }

    /// Buyer funds escrow. Moves `amount` of `order.asset` from buyer into the
    /// contract. Real funding is verified on-chain by this transfer; the
    /// backend separately re-reads contract state server-side before trusting it.
    pub fn fund_escrow(env: Env, buyer: Address, id: u64, amount: i128) -> Result<(), Error> {
        let mut order = Self::load(&env, id)?;
        if order.buyer != buyer {
            return Err(Error::Unauthorized);
        }
        buyer.require_auth();
        if order.status != OrderStatus::Accepted && order.status != OrderStatus::Funded {
            return Err(Error::InvalidState);
        }
        if amount <= 0 {
            return Err(Error::InvalidAmount);
        }
        if order.funded_amount.checked_add(amount).ok_or(Error::OverFunding)? > order.total_amount {
            return Err(Error::OverFunding);
        }

        token::Client::new(&env, &order.asset).transfer(
            &buyer,
            &env.current_contract_address(),
            &amount,
        );

        order.funded_amount += amount;
        if order.funded_amount == order.total_amount {
            order.status = OrderStatus::Funded;
        }
        Self::save(&env, &order);
        env.events().publish((symbol_short!("funded"), id), order.funded_amount);
        Ok(())
    }

    /// Supplier submits milestone delivery evidence (e.g. shipping doc hash).
    pub fn submit_milestone(
        env: Env,
        supplier: Address,
        id: u64,
        milestone_id: u32,
        evidence: String,
    ) -> Result<(), Error> {
        let mut order = Self::load(&env, id)?;
        if order.supplier != supplier {
            return Err(Error::Unauthorized);
        }
        supplier.require_auth();
        if order.status != OrderStatus::Funded {
            return Err(Error::InvalidState);
        }
        if evidence.len() == 0 || evidence.len() > MAX_STRING_LEN {
            return Err(Error::EmptyEvidence);
        }

        let mut m = Self::find_milestone(&order, milestone_id)?;
        if m.released {
            return Err(Error::InvalidState);
        }
        if m.state != MilestoneState::Pending && m.state != MilestoneState::Disputed {
            return Err(Error::InvalidState);
        }
        m.state = MilestoneState::EvidenceSubmitted;
        m.evidence = Some(evidence);
        Self::set_milestone(&env, &mut order, milestone_id, m);
        Self::save(&env, &order);
        env.events().publish((symbol_short!("evidence"), id), milestone_id);
        Ok(())
    }

    /// Buyer confirms delivery for a milestone; contract releases that
    /// milestone's amount to the supplier. Blocked while disputed/unfunded.
    pub fn confirm_milestone(env: Env, buyer: Address, id: u64, milestone_id: u32) -> Result<(), Error> {
        let mut order = Self::load(&env, id)?;
        if order.buyer != buyer {
            return Err(Error::Unauthorized);
        }
        buyer.require_auth();
        if order.status != OrderStatus::Funded {
            return Err(Error::InvalidState);
        }

        let mut m = Self::find_milestone(&order, milestone_id)?;
        if m.state != MilestoneState::EvidenceSubmitted {
            return Err(Error::InvalidState);
        }
        // Never release more than is actually held in escrow.
        let available = order.funded_amount - order.released_amount - order.refunded_amount;
        if m.amount > available {
            return Err(Error::InsufficientEscrow);
        }

        token::Client::new(&env, &order.asset).transfer(
            &env.current_contract_address(),
            &order.supplier,
            &m.amount,
        );

        m.state = MilestoneState::Released;
        m.released = true;
        order.released_amount += m.amount;
        Self::set_milestone(&env, &mut order, milestone_id, m);

        if Self::all_released(&order) {
            order.status = OrderStatus::Released;
        }
        Self::save(&env, &order);
        env.events().publish((symbol_short!("released"), id), order.released_amount);
        Ok(())
    }

    /// Buyer or supplier raises a dispute. Blocks further releases.
    pub fn raise_dispute(env: Env, caller: Address, id: u64, reason: String) -> Result<(), Error> {
        let mut order = Self::load(&env, id)?;
        if order.buyer != caller && order.supplier != caller {
            return Err(Error::NotParty);
        }
        caller.require_auth();
        if order.status != OrderStatus::Funded {
            return Err(Error::InvalidState);
        }
        if reason.len() == 0 || reason.len() > MAX_STRING_LEN {
            return Err(Error::InvalidString);
        }
        order.status = OrderStatus::Disputed;
        order.dispute_reason = Some(reason);
        Self::save(&env, &order);
        env.events().publish((symbol_short!("disputed"), id), caller);
        Ok(())
    }

    /// Arbiter resolves a dispute: refund buyer, release supplier, or split.
    /// Only `arbiter` can call. Can never move more than escrowed funds.
    pub fn resolve_dispute(
        env: Env,
        arbiter: Address,
        id: u64,
        outcome: DisputeOutcome,
    ) -> Result<(), Error> {
        let mut order = Self::load(&env, id)?;
        if order.arbiter != arbiter {
            return Err(Error::Unauthorized);
        }
        arbiter.require_auth();
        if order.status != OrderStatus::Disputed {
            return Err(Error::InvalidState);
        }

        let available = order.funded_amount - order.released_amount - order.refunded_amount;
        if available < 0 {
            return Err(Error::InsufficientEscrow);
        }

        let token_client = token::Client::new(&env, &order.asset);
        let contract = env.current_contract_address();

        match outcome {
            DisputeOutcome::RefundBuyer => {
                if available > 0 {
                    token_client.transfer(&contract, &order.buyer, &available);
                    order.refunded_amount += available;
                }
                order.status = OrderStatus::Refunded;
            }
            DisputeOutcome::ReleaseSupplier => {
                if available > 0 {
                    token_client.transfer(&contract, &order.supplier, &available);
                    order.released_amount += available;
                }
                order.status = OrderStatus::Released;
            }
            DisputeOutcome::Split(buyer_amount, supplier_amount) => {
                if buyer_amount < 0 || supplier_amount < 0 {
                    return Err(Error::InvalidOutcome);
                }
                let total = buyer_amount.checked_add(supplier_amount).ok_or(Error::InvalidOutcome)?;
                if total != available {
                    return Err(Error::InvalidOutcome);
                }
                if buyer_amount > 0 {
                    token_client.transfer(&contract, &order.buyer, &buyer_amount);
                    order.refunded_amount += buyer_amount;
                }
                if supplier_amount > 0 {
                    token_client.transfer(&contract, &order.supplier, &supplier_amount);
                    order.released_amount += supplier_amount;
                }
                order.status = OrderStatus::Refunded;
            }
        }
        Self::save(&env, &order);
        env.events().publish((symbol_short!("resolved"), id), order.status);
        Ok(())
    }

    /// Safe refund path: return all still-held escrow to the buyer.
    /// Callable by `buyer` or `arbiter`. Only when funds remain and order is
    /// not already terminal. Prevents unauthorized release.
    pub fn refund_buyer(env: Env, caller: Address, id: u64) -> Result<(), Error> {
        let mut order = Self::load(&env, id)?;
        if order.buyer != caller && order.arbiter != caller {
            return Err(Error::Unauthorized);
        }
        caller.require_auth();
        if order.status != OrderStatus::Funded && order.status != OrderStatus::Disputed {
            return Err(Error::InvalidState);
        }
        let available = order.funded_amount - order.released_amount - order.refunded_amount;
        if available <= 0 {
            return Err(Error::InsufficientEscrow);
        }
        token::Client::new(&env, &order.asset).transfer(
            &env.current_contract_address(),
            &order.buyer,
            &available,
        );
        order.refunded_amount += available;
        order.status = OrderStatus::Refunded;
        Self::save(&env, &order);
        env.events().publish((symbol_short!("refunded"), id), available);
        Ok(())
    }

    // ---- read-only views (server-side verification re-reads these) ----

    pub fn get_order(env: Env, id: u64) -> Result<Order, Error> {
        Self::load(&env, id)
    }

    pub fn get_milestone(env: Env, id: u64, milestone_id: u32) -> Result<Milestone, Error> {
        let order = Self::load(&env, id)?;
        Self::find_milestone(&order, milestone_id)
    }

    pub fn status(env: Env, id: u64) -> Result<OrderStatus, Error> {
        Ok(Self::load(&env, id)?.status)
    }

    /// Escrow currently held by the contract for an order.
    pub fn escrowed(env: Env, id: u64) -> Result<i128, Error> {
        let o = Self::load(&env, id)?;
        Ok(o.funded_amount - o.released_amount - o.refunded_amount)
    }

    pub fn admin(env: Env) -> Result<Address, Error> {
        env.storage().instance().get(&DataKey::Admin).ok_or(Error::NotInitialized)
    }

    // ---- internal helpers ----

    fn next_id(env: &Env) -> Result<u64, Error> {
        let current: u64 = env.storage().instance().get(&DataKey::NextOrderId).unwrap_or(0);
        let next = current.checked_add(1).ok_or(Error::InvalidState)?;
        env.storage().instance().set(&DataKey::NextOrderId, &next);
        Ok(current)
    }

    fn load(env: &Env, id: u64) -> Result<Order, Error> {
        env.storage().persistent().get(&DataKey::Order(id)).ok_or(Error::OrderNotFound)
    }

    fn save(env: &Env, order: &Order) {
        env.storage().persistent().set(&DataKey::Order(order.id), order);
        env.storage().persistent().extend_ttl(&DataKey::Order(order.id), 100_000, 100_000);
    }

    fn find_milestone(order: &Order, milestone_id: u32) -> Result<Milestone, Error> {
        for m in order.milestones.iter() {
            if m.id == milestone_id {
                return Ok(m);
            }
        }
        Err(Error::MilestoneNotFound)
    }

    fn set_milestone(env: &Env, order: &mut Order, milestone_id: u32, value: Milestone) {
        let mut new_list: Vec<Milestone> = Vec::new(env);
        for m in order.milestones.iter() {
            if m.id == milestone_id {
                new_list.push_back(value.clone());
            } else {
                new_list.push_back(m);
            }
        }
        order.milestones = new_list;
    }

    fn all_released(order: &Order) -> bool {
        for m in order.milestones.iter() {
            if !m.released {
                return false;
            }
        }
        true
    }
}

mod test;
