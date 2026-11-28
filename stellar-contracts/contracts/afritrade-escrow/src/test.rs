#![cfg(test)]

use super::*;
use soroban_sdk::{testutils::Address as _, token, vec, Env, String};

struct Fx {
    env: Env,
    contract: Address,
    buyer: Address,
    supplier: Address,
    arbiter: Address,
    token_addr: Address,
    total: i128,
}

impl Fx {
    fn client(&self) -> AfriTradeEscrowClient<'_> {
        AfriTradeEscrowClient::new(&self.env, &self.contract)
    }
    fn balance(&self, who: &Address) -> i128 {
        token::Client::new(&self.env, &self.token_addr).balance(who)
    }
    fn contract_balance(&self) -> i128 {
        token::Client::new(&self.env, &self.token_addr).balance(&self.contract)
    }
}

fn s(env: &Env, v: &str) -> String {
    String::from_str(env, v)
}

fn two_milestones(env: &Env, a: i128, b: i128) -> Vec<MilestoneInput> {
    vec![
        env,
        MilestoneInput { description: s(env, "Ship goods"), amount: a },
        MilestoneInput { description: s(env, "Deliver to buyer"), amount: b },
    ]
}

fn setup(total: i128) -> Fx {
    let env = Env::default();
    env.mock_all_auths();

    let admin = Address::generate(&env);
    let buyer = Address::generate(&env);
    let supplier = Address::generate(&env);
    let arbiter = Address::generate(&env);

    let sac = env.register_stellar_asset_contract_v2(admin.clone());
    let token_addr = sac.address();
    token::StellarAssetClient::new(&env, &token_addr).mint(&buyer, &total);

    let contract = env.register(AfriTradeEscrow, ());
    let fx = Fx { env, contract, buyer, supplier, arbiter, token_addr, total };
    fx.client().initialize(&admin);
    fx
}

/// create + accept + fully fund an order; returns id.
fn funded(fx: &Fx, ms: Vec<MilestoneInput>) -> u64 {
    let id = fx.client().create_order(&fx.buyer, &fx.supplier, &fx.arbiter, &fx.token_addr, &fx.total, &ms);
    fx.client().accept_order(&fx.supplier, &id);
    fx.client().fund_escrow(&fx.buyer, &id, &fx.total);
    id
}

#[test]
fn full_journey_funds_and_settles() {
    let total = 1_000i128;
    let fx = setup(total);
    let ms = two_milestones(&fx.env, 400, 600);

    let id = fx.client().create_order(&fx.buyer, &fx.supplier, &fx.arbiter, &fx.token_addr, &total, &ms);
    assert_eq!(id, 0);
    assert_eq!(fx.client().status(&id), OrderStatus::Created);

    fx.client().accept_order(&fx.supplier, &id);
    assert_eq!(fx.client().status(&id), OrderStatus::Accepted);

    let contract_bal_before = fx.contract_balance();
    fx.client().fund_escrow(&fx.buyer, &id, &total);
    assert_eq!(fx.client().status(&id), OrderStatus::Funded);
    assert_eq!(fx.client().escrowed(&id), total);
    assert_eq!(fx.contract_balance(), contract_bal_before + total);
    assert_eq!(fx.balance(&fx.buyer), 0);

    fx.client().submit_milestone(&fx.supplier, &id, &0, &s(&fx.env, "Bill of lading #1"));
    fx.client().confirm_milestone(&fx.buyer, &id, &0);
    assert_eq!(fx.balance(&fx.supplier), 400);
    assert_eq!(fx.client().escrowed(&id), 600);
    assert_eq!(fx.client().status(&id), OrderStatus::Funded);

    fx.client().submit_milestone(&fx.supplier, &id, &1, &s(&fx.env, "Proof of delivery"));
    fx.client().confirm_milestone(&fx.buyer, &id, &1);
    assert_eq!(fx.balance(&fx.supplier), 1000);
    assert_eq!(fx.client().escrowed(&id), 0);
    assert_eq!(fx.client().status(&id), OrderStatus::Released);
}

#[test]
fn cannot_release_without_evidence() {
    let fx = setup(500);
    let id = funded(&fx, two_milestones(&fx.env, 250, 250));
    assert!(fx.client().try_confirm_milestone(&fx.buyer, &id, &0).is_err());
    assert_eq!(fx.balance(&fx.supplier), 0);
}

#[test]
fn unauthorized_release_blocked() {
    let fx = setup(500);
    let id = funded(&fx, two_milestones(&fx.env, 250, 250));
    fx.client().submit_milestone(&fx.supplier, &id, &0, &s(&fx.env, "evidence"));
    let stranger = Address::generate(&fx.env);
    assert!(fx.client().try_confirm_milestone(&fx.supplier, &id, &0).is_err());
    assert!(fx.client().try_confirm_milestone(&fx.arbiter, &id, &0).is_err());
    assert!(fx.client().try_confirm_milestone(&stranger, &id, &0).is_err());
    assert_eq!(fx.client().escrowed(&id), 500);
}

#[test]
fn only_supplier_can_accept_and_submit() {
    let fx = setup(500);
    let id = fx.client().create_order(&fx.buyer, &fx.supplier, &fx.arbiter, &fx.token_addr, &fx.total, &two_milestones(&fx.env, 250, 250));
    assert!(fx.client().try_accept_order(&fx.buyer, &id).is_err());
    assert!(fx.client().try_accept_order(&fx.arbiter, &id).is_err());
    fx.client().accept_order(&fx.supplier, &id);
    fx.client().fund_escrow(&fx.buyer, &id, &fx.total);
    assert!(fx.client().try_submit_milestone(&fx.buyer, &id, &0, &s(&fx.env, "x")).is_err());
}

#[test]
fn only_buyer_can_fund() {
    let fx = setup(500);
    let id = fx.client().create_order(&fx.buyer, &fx.supplier, &fx.arbiter, &fx.token_addr, &fx.total, &two_milestones(&fx.env, 250, 250));
    fx.client().accept_order(&fx.supplier, &id);
    assert!(fx.client().try_fund_escrow(&fx.supplier, &id, &fx.total).is_err());
    assert!(fx.client().try_fund_escrow(&fx.arbiter, &id, &fx.total).is_err());
}

#[test]
fn invalid_milestones_rejected() {
    let fx = setup(1000);
    let bad = two_milestones(&fx.env, 400, 500); // sum mismatch
    assert!(fx.client().try_create_order(&fx.buyer, &fx.supplier, &fx.arbiter, &fx.token_addr, &fx.total, &bad).is_err());
    let empty: Vec<MilestoneInput> = vec![&fx.env];
    assert!(fx.client().try_create_order(&fx.buyer, &fx.supplier, &fx.arbiter, &fx.token_addr, &fx.total, &empty).is_err());
    let neg = vec![
        &fx.env,
        MilestoneInput { description: s(&fx.env, "x"), amount: 1000 },
        MilestoneInput { description: s(&fx.env, "y"), amount: -1 },
    ];
    assert!(fx.client().try_create_order(&fx.buyer, &fx.supplier, &fx.arbiter, &fx.token_addr, &fx.total, &neg).is_err());
    let ok = two_milestones(&fx.env, 1, 1);
    assert!(fx.client().try_create_order(&fx.buyer, &fx.supplier, &fx.arbiter, &fx.token_addr, &0, &ok).is_err());
}

#[test]
fn party_separation_enforced() {
    let fx = setup(500);
    let ms = two_milestones(&fx.env, 250, 250);
    assert!(fx.client().try_create_order(&fx.buyer, &fx.buyer, &fx.arbiter, &fx.token_addr, &fx.total, &ms).is_err());
    assert!(fx.client().try_create_order(&fx.buyer, &fx.supplier, &fx.buyer, &fx.token_addr, &fx.total, &ms).is_err());
    assert!(fx.client().try_create_order(&fx.buyer, &fx.supplier, &fx.supplier, &fx.token_addr, &fx.total, &ms).is_err());
}

#[test]
fn overfunding_rejected() {
    let fx = setup(500);
    let id = fx.client().create_order(&fx.buyer, &fx.supplier, &fx.arbiter, &fx.token_addr, &fx.total, &two_milestones(&fx.env, 250, 250));
    fx.client().accept_order(&fx.supplier, &id);
    assert!(fx.client().try_fund_escrow(&fx.buyer, &id, &(fx.total + 1)).is_err());
    fx.client().fund_escrow(&fx.buyer, &id, &200);
    assert!(fx.client().try_fund_escrow(&fx.buyer, &id, &400).is_err());
    fx.client().fund_escrow(&fx.buyer, &id, &300);
    assert_eq!(fx.client().status(&id), OrderStatus::Funded);
}

#[test]
fn dispute_blocks_release_and_arbiter_resolves_refund() {
    let fx = setup(500);
    let id = funded(&fx, two_milestones(&fx.env, 250, 250));
    fx.client().submit_milestone(&fx.supplier, &id, &0, &s(&fx.env, "evidence"));
    fx.client().raise_dispute(&fx.buyer, &id, &s(&fx.env, "goods not as described"));
    assert_eq!(fx.client().status(&id), OrderStatus::Disputed);

    assert!(fx.client().try_confirm_milestone(&fx.buyer, &id, &0).is_err());
    assert!(fx.client().try_resolve_dispute(&fx.buyer, &id, &DisputeOutcome::RefundBuyer).is_err());
    assert!(fx.client().try_resolve_dispute(&fx.supplier, &id, &DisputeOutcome::ReleaseSupplier).is_err());

    let buyer_before = fx.balance(&fx.buyer);
    fx.client().resolve_dispute(&fx.arbiter, &id, &DisputeOutcome::RefundBuyer);
    assert_eq!(fx.client().status(&id), OrderStatus::Refunded);
    assert_eq!(fx.balance(&fx.buyer), buyer_before + 500);
    assert_eq!(fx.client().escrowed(&id), 0);
}

#[test]
fn dispute_split_outcome() {
    let fx = setup(500);
    let id = funded(&fx, two_milestones(&fx.env, 250, 250));
    fx.client().raise_dispute(&fx.supplier, &id, &s(&fx.env, "partial delivery"));
    assert!(fx.client().try_resolve_dispute(&fx.arbiter, &id, &DisputeOutcome::Split(100, 100)).is_err());
    fx.client().resolve_dispute(&fx.arbiter, &id, &DisputeOutcome::Split(200, 300));
    assert_eq!(fx.balance(&fx.supplier), 300);
    assert_eq!(fx.client().escrowed(&id), 0);
}

#[test]
fn cannot_double_release_or_overdraw() {
    let fx = setup(500);
    let id = funded(&fx, two_milestones(&fx.env, 250, 250));
    fx.client().submit_milestone(&fx.supplier, &id, &0, &s(&fx.env, "e"));
    fx.client().confirm_milestone(&fx.buyer, &id, &0);
    assert!(fx.client().try_confirm_milestone(&fx.buyer, &id, &0).is_err());
    assert_eq!(fx.balance(&fx.supplier), 250);
    assert_eq!(fx.client().escrowed(&id), 250);
    let got = fx.balance(&fx.buyer);
    fx.client().refund_buyer(&fx.arbiter, &id);
    assert_eq!(fx.balance(&fx.buyer), got + 250);
    assert_eq!(fx.client().escrowed(&id), 0);
}

#[test]
fn cancel_before_funding() {
    let fx = setup(500);
    let id = fx.client().create_order(&fx.buyer, &fx.supplier, &fx.arbiter, &fx.token_addr, &fx.total, &two_milestones(&fx.env, 250, 250));
    fx.client().accept_order(&fx.supplier, &id);
    fx.client().cancel(&fx.buyer, &id);
    assert_eq!(fx.client().status(&id), OrderStatus::Cancelled);
    assert!(fx.client().try_fund_escrow(&fx.buyer, &id, &fx.total).is_err());
}

#[test]
fn cannot_cancel_after_funding() {
    let fx = setup(500);
    let id = funded(&fx, two_milestones(&fx.env, 250, 250));
    assert!(fx.client().try_cancel(&fx.buyer, &id).is_err());
}

#[test]
fn order_not_found() {
    let fx = setup(100);
    assert!(fx.client().try_get_order(&999).is_err());
    assert!(fx.client().try_status(&999).is_err());
}
