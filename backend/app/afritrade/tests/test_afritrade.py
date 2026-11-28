"""AfriTrade backend tests: authorization, validation, fail-closed verification.

No network, no secret keys, no protected-file changes. Uses in-memory SQLite +
a `FakeVerifier`. Run: `pytest backend/app/afritrade/tests`.
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.models import User
from app.routers.auth import get_current_user
from app.afritrade.router import router as afritrade_router, verifier_dep
from app.afritrade.models import create_afritrade_tables
from app.afritrade.stellar import OnChainMilestone, VerificationError
from app.afritrade.tests.fakes import ASSET, CONTRACT_ID, FAKE_TX, FakeVerifier, make_order

# Stellar test keys (throwaway, public-only; no secrets anywhere).
BUYER_PK = "GBJGNJYHWUCQAENHMQJCXYFIJ265GN5C7JLJMPZWDXJZDMST2MJJCFZD"
SUPPLIER_PK = "GD3HPTKNTGAZYYPH4VNTPOHWQKIKXGPDHJWSPHZFUFLWCIFN4HDFEPUB"
ARBITER_PK = "GD3HUWWRTDFEGYSULDV7QHIKZZ26BCCABLS4NQG7GHCGGDJU2Y56KZBS"
OTHER_PK = "GDUO5O7Y7MLAWBMZJBHIXREEWYSAVPMIC2BZVTMA7IPWUDU66UTLEH52"


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine, tables=[User.__table__])
    create_afritrade_tables(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    s = Session()
    try:
        yield s
    finally:
        s.close()


def _mk_user(db, uid, email, name):
    u = User(id=uid, email=email, display_name=name, password_hash="x", is_active=True)
    db.add(u)
    db.commit()
    return u


@pytest.fixture()
def users(db_session):
    buyer = _mk_user(db_session, "u-buyer", "buyer@example.com", "Buyer")
    supplier = _mk_user(db_session, "u-supplier", "supplier@example.com", "Supplier")
    arbiter = _mk_user(db_session, "u-arbiter", "arbiter@example.com", "Arbiter")
    return buyer, supplier, arbiter


def build_client(db_session, current_user, verifier):
    app = FastAPI()
    app.include_router(afritrade_router)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_current_user] = lambda: current_user
    app.dependency_overrides[verifier_dep] = lambda: verifier
    return TestClient(app)


def order_payload(supplier_email="supplier@example.com", arbiter_email="arbiter@example.com", **over):
    p = {
        "title": "Cross-border cocoa shipment",
        "description": "500kg cocoa",
        "supplier_email": supplier_email,
        "arbiter_email": arbiter_email,
        "buyer_stellar_address": BUYER_PK,
        "supplier_stellar_address": SUPPLIER_PK,
        "arbiter_stellar_address": ARBITER_PK,
        "asset_code": "XLM",
        "asset_contract_id": ASSET,
        "total_amount": "1000",
        "network": "stellar-testnet",
        "milestones": [
            {"description": "Ship goods", "amount": "400"},
            {"description": "Deliver to buyer", "amount": "600"},
        ],
    }
    p.update(over)
    return p


def create_order(client, **over):
    r = client.post("/api/afritrade/orders", json=order_payload(**over))
    assert r.status_code == 201, r.text
    return r.json()


def link_onchain(client, order_id, verifier, **over):
    body = {"contract_id": CONTRACT_ID, "onchain_order_id": 0, "tx_hash": FAKE_TX}
    body.update(over)
    return client.post(f"/api/afritrade/orders/{order_id}/onchain", json=body)


# ---------------- creation + validation ----------------

def test_create_order_ok_and_no_secrets(db_session, users):
    buyer, supplier, arbiter = users
    client = build_client(db_session, buyer, FakeVerifier())
    out = create_order(client)
    assert out["network"] == "stellar-testnet"
    assert out["total_amount"] == "1000"
    assert len(out["milestones"]) == 2
    assert out["onchain_verified"] is False
    # No secret key material anywhere in response.
    assert "secret" not in str(out).lower()


def test_create_order_requires_existing_supplier_and_arbiter(db_session, users):
    buyer, _, _ = users
    client = build_client(db_session, buyer, FakeVerifier())
    assert client.post("/api/afritrade/orders", json=order_payload(supplier_email="ghost@example.com")).status_code == 404
    assert client.post("/api/afritrade/orders", json=order_payload(arbiter_email="ghost@example.com")).status_code == 404


def test_create_order_rejects_bad_milestone_sum(db_session, users):
    buyer, _, _ = users
    client = build_client(db_session, buyer, FakeVerifier())
    r = client.post("/api/afritrade/orders", json=order_payload(milestones=[{"description": "x", "amount": "999"}], total_amount="1000"))
    assert r.status_code == 422


def test_create_order_rejects_non_positive_and_float_amounts(db_session, users):
    buyer, _, _ = users
    client = build_client(db_session, buyer, FakeVerifier())
    assert client.post("/api/afritrade/orders", json=order_payload(total_amount="0", milestones=[{"description": "x", "amount": "0"}])).status_code == 422
    assert client.post("/api/afritrade/orders", json=order_payload(total_amount="-5", milestones=[{"description": "x", "amount": "-5"}])).status_code == 422
    assert client.post("/api/afritrade/orders", json=order_payload(total_amount="1.5", milestones=[{"description": "x", "amount": "1.5"}])).status_code == 422


def test_create_order_rejects_party_overlap_and_bad_network(db_session, users):
    buyer, supplier, arbiter = users
    client = build_client(db_session, buyer, FakeVerifier())
    # supplier == buyer
    r = client.post("/api/afritrade/orders", json=order_payload(supplier_email="buyer@example.com"))
    assert r.status_code == 422
    # arbiter == buyer
    r = client.post("/api/afritrade/orders", json=order_payload(arbiter_email="buyer@example.com"))
    assert r.status_code == 422
    # arbiter == supplier
    r = client.post("/api/afritrade/orders", json=order_payload(arbiter_email="supplier@example.com"))
    assert r.status_code == 422
    # mainnet / wrong network
    r = client.post("/api/afritrade/orders", json=order_payload(network="stellar-mainnet"))
    assert r.status_code == 422


def test_create_order_rejects_invalid_stellar_address(db_session, users):
    buyer, _, _ = users
    client = build_client(db_session, buyer, FakeVerifier())
    assert client.post("/api/afritrade/orders", json=order_payload(buyer_stellar_address="not-a-key")).status_code == 422
    assert client.post("/api/afritrade/orders", json=order_payload(supplier_stellar_address="SAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA")).status_code == 422


def test_create_order_rejects_invalid_asset_contract(db_session, users):
    buyer, _, _ = users
    client = build_client(db_session, buyer, FakeVerifier())
    assert client.post("/api/afritrade/orders", json=order_payload(asset_contract_id="G" + "A" * 55)).status_code == 422


# ---------------- authorization ----------------

def test_authorization_party_only(db_session, users):
    buyer, supplier, arbiter = users
    other = _mk_user(db_session, "u-other", "other@example.com", "Other")
    v = FakeVerifier(make_order())
    buyer_client = build_client(db_session, buyer, v)
    order = create_order(buyer_client)
    oid = order["id"]

    # stranger cannot view
    other_client = build_client(db_session, other, v)
    assert other_client.get(f"/api/afritrade/orders/{oid}").status_code == 403
    assert other_client.get(f"/api/afritrade/orders/{oid}/transactions").status_code == 403

    # supplier can view
    sup_client = build_client(db_session, supplier, v)
    assert sup_client.get(f"/api/afritrade/orders/{oid}").status_code == 200


def test_role_separation(db_session, users):
    buyer, supplier, arbiter = users
    v = FakeVerifier(make_order(status="Accepted", funded_amount=1000, supplier=SUPPLIER_PK))
    # link requires buyer or supplier; create as buyer
    bc = build_client(db_session, buyer, v)
    order = create_order(bc)
    oid = order["id"]
    assert link_onchain(bc, oid, v).status_code == 200

    sup = build_client(db_session, supplier, v)
    arb = build_client(db_session, arbiter, v)

    # Only supplier can accept
    assert bc.post(f"/api/afritrade/orders/{oid}/accept", json={}).status_code == 403
    assert arb.post(f"/api/afritrade/orders/{oid}/accept", json={}).status_code == 403

    # Only buyer can fund
    assert sup.post(f"/api/afritrade/orders/{oid}/fund", json={"tx_hash": FAKE_TX}).status_code == 403

    # Only supplier can submit evidence
    assert bc.post(f"/api/afritrade/orders/{oid}/milestones/0/evidence", json={"evidence": "doc", "tx_hash": FAKE_TX}).status_code == 403

    # Only arbiter can resolve dispute
    assert bc.post(f"/api/afritrade/orders/{oid}/disputes/resolve", json={"outcome": "RefundBuyer", "tx_hash": FAKE_TX}).status_code == 403
    assert sup.post(f"/api/afritrade/orders/{oid}/disputes/resolve", json={"outcome": "RefundBuyer", "tx_hash": FAKE_TX}).status_code == 403


# ---------------- fail-closed on-chain verification ----------------

def test_link_onchain_verifies_and_cross_checks(db_session, users):
    buyer, supplier, arbiter = users
    v = FakeVerifier(make_order(status="Accepted"))
    bc = build_client(db_session, buyer, v)
    order = create_order(bc)
    r = link_onchain(bc, order["id"], v)
    assert r.status_code == 200, r.text
    assert r.json()["onchain_status"] == "Accepted"
    assert v.verified_txs == [FAKE_TX]


def test_link_onchain_fails_closed_on_mismatch(db_session, users):
    buyer, _, _ = users
    # on-chain total differs from off-chain order
    v = FakeVerifier(make_order(total_amount=9999))
    bc = build_client(db_session, buyer, v)
    order = create_order(bc)
    r = link_onchain(bc, order["id"], v)
    assert r.status_code == 409
    # order not linked
    g = bc.get(f"/api/afritrade/orders/{order['id']}")
    assert g.json()["order"]["onchain_verified"] is False


def test_link_onchain_fails_closed_on_failed_tx(db_session, users):
    buyer, _, _ = users
    v = FakeVerifier(make_order(), good_tx=False)  # verify_transaction raises
    bc = build_client(db_session, buyer, v)
    order = create_order(bc)
    r = link_onchain(bc, order["id"], v)
    assert r.status_code == 502


def test_funding_not_trusted_without_onchain_funded(db_session, users):
    buyer, supplier, arbiter = users
    # verifier would claim funded but isn't really; backend re-reads chain.
    v = FakeVerifier(make_order(status="Accepted", funded_amount=0))
    bc = build_client(db_session, buyer, v)
    order = create_order(bc)
    oid = order["id"]
    assert link_onchain(bc, oid, v).status_code == 200
    # user claims funding via tx_hash, but on-chain order is NOT funded
    r = bc.post(f"/api/afritrade/orders/{oid}/fund", json={"tx_hash": FAKE_TX})
    assert r.status_code == 409
    g = bc.get(f"/api/afritrade/orders/{oid}")
    assert g.json()["order"]["onchain_status"] != "Funded"


def test_confirm_milestone_requires_onchain_release(db_session, users):
    buyer, supplier, arbiter = users
    v = FakeVerifier(make_order(status="Funded", funded_amount=1000))
    bc = build_client(db_session, buyer, v)
    order = create_order(bc)
    oid = order["id"]
    assert link_onchain(bc, oid, v).status_code == 200
    # milestone not released on-chain -> confirm fails closed
    r = bc.post(f"/api/afritrade/orders/{oid}/milestones/0/confirm", json={"tx_hash": FAKE_TX})
    assert r.status_code == 409


def test_full_happy_path_with_onchain_release(db_session, users):
    buyer, supplier, arbiter = users
    v = FakeVerifier(make_order(status="Accepted"))
    bc = build_client(db_session, buyer, v)
    order = create_order(bc)
    oid = order["id"]
    assert link_onchain(bc, oid, v).status_code == 200

    # supplier accepted on-chain; now funded
    v.order.status = "Funded"
    v.order.funded_amount = 1000
    r = bc.post(f"/api/afritrade/orders/{oid}/fund", json={"tx_hash": FAKE_TX})
    assert r.status_code == 200, r.text
    assert r.json()["onchain_status"] == "Funded"

    # supplier submits milestone evidence on-chain
    v.order.milestones[0] = OnChainMilestone(0, "Ship goods", 400, "EvidenceSubmitted", "BOL-1", False)
    sup = build_client(db_session, supplier, v)
    r = sup.post(f"/api/afritrade/orders/{oid}/milestones/0/evidence", json={"evidence": "BOL-1", "tx_hash": FAKE_TX})
    assert r.status_code == 200, r.text

    # buyer confirms -> milestone released on-chain
    v.order.milestones[0] = OnChainMilestone(0, "Ship goods", 400, "Released", "BOL-1", True)
    v.order.released_amount = 400
    r = bc.post(f"/api/afritrade/orders/{oid}/milestones/0/confirm", json={"tx_hash": FAKE_TX})
    assert r.status_code == 200, r.text
    assert r.json()["order"]["onchain_released"] == "400"

    # verified transaction references are exposed; no secrets
    tx = bc.get(f"/api/afritrade/orders/{oid}/transactions").json()
    assert any(e["tx_hash"] == FAKE_TX for e in tx["verified_events"])
    import json as _json; assert not any(k.lower()=="secret" or k.lower()=="secret_key" or k.lower()=="seed" for k in tx.keys())


def test_dispute_and_resolution_flow(db_session, users):
    buyer, supplier, arbiter = users
    v = FakeVerifier(make_order(status="Funded", funded_amount=1000))
    bc = build_client(db_session, buyer, v)
    order = create_order(bc)
    oid = order["id"]
    assert link_onchain(bc, oid, v).status_code == 200

    # raise dispute on-chain -> Disputed
    v.order.status = "Disputed"
    r = bc.post(f"/api/afritrade/orders/{oid}/disputes", json={"reason": "not delivered", "tx_hash": FAKE_TX})
    assert r.status_code == 200, r.text

    # arbiter resolves on-chain -> Refunded
    v.order.status = "Refunded"
    v.order.refunded_amount = 1000
    arb = build_client(db_session, arbiter, v)
    r = arb.post(f"/api/afritrade/orders/{oid}/disputes/resolve", json={"outcome": "RefundBuyer", "tx_hash": FAKE_TX})
    assert r.status_code == 200, r.text
    assert r.json()["onchain_status"] == "Refunded"


def test_invalid_tx_hash_rejected(db_session, users):
    buyer, _, _ = users
    v = FakeVerifier(make_order(status="Accepted"))
    bc = build_client(db_session, buyer, v)
    order = create_order(bc)
    oid = order["id"]
    assert link_onchain(bc, oid, v).status_code == 200
    assert bc.post(f"/api/afritrade/orders/{oid}/fund", json={"tx_hash": "deadbeef"}).status_code == 422
    assert bc.post(f"/api/afritrade/orders/{oid}/fund", json={"tx_hash": "z" * 64}).status_code == 422


def test_sync_reconciles_from_chain(db_session, users):
    buyer, _, _ = users
    v = FakeVerifier(make_order(status="Accepted"))
    bc = build_client(db_session, buyer, v)
    order = create_order(bc)
    oid = order["id"]
    assert link_onchain(bc, oid, v).status_code == 200
    v.order.status = "Funded"
    v.order.funded_amount = 1000
    r = bc.post(f"/api/afritrade/orders/{oid}/sync", json={})
    assert r.status_code == 200
    assert r.json()["onchain_status"] == "Funded"


def test_order_not_found_and_unknown_order(db_session, users):
    buyer, _, _ = users
    bc = build_client(db_session, buyer, FakeVerifier())
    assert bc.get("/api/afritrade/orders/nope").status_code == 404  # unknown order
    assert bc.get("/api/afritrade/orders").status_code == 200
