"""AfriTrade REAL BACKEND INTEGRATION VERIFICATION.

Router-level end-to-end against the deployed STELLAR TESTNET contract using:

- REAL AfriTechMind JWT authentication (app.services.security.create_access_token
  + app.routers.auth.get_current_user; NO dependency override of auth; real
  bearer tokens; real User rows in a DISPOSABLE DB). Not fake auth.
- EXISTING read-only verifier `StellarTestnetVerifier`. Not a fake verifier.
- DEPLOYED contract `CDV3J4QYMSMRWUGZJMYFFKU4J7ZOWBKVMHEEJKV66B7NGFZ3JLUT44GB`.
- DISPOSABLE testnet identities + DISPOSABLE test records + DISPOSABLE temp DB.
- NO production data, NO real balances, NO protected-file changes, NO migrations,
  NO main.py edit, NO integration activation, NO secret keys exposed/stored.
- On-chain actions are performed by disposable user wallets via Stellar CLI
  (signing); the backend is read-only + verifying.

Run: pytest backend/app/afritrade/tests/test_real_backend_integration.py
Skipped automatically if `stellar` CLI or testnet is unavailable.
"""

from __future__ import annotations

import json
import os
import tempfile

import pytest

# Disposable, test-only secret for issuing real JWTs. NOT production secret.
os.environ["JWT_SECRET"] = "afritrade-integration-test-secret-not-production-0123456789"
os.environ.setdefault("JWT_SECRET", "afritrade-integration-test-secret-not-production-0123456789")
os.environ["APP_ENV"] = "test"

from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.database import Base, get_db  # noqa: E402
import app.models.entities  # noqa: E402,F401  register all models on Base
from app.models import User, Wallet, LedgerAccount  # noqa: E402
from app.routers.auth import router as auth_router  # noqa: E402
from app.routers.wallet import router as wallet_router  # noqa: E402
from app.routers.merchant import router as merchant_router  # noqa: E402
from app.routers.finance import router as finance_router  # noqa: E402
from app.afritrade.router import router as afritrade_router, verifier_dep  # noqa: E402
from app.afritrade.models import create_afritrade_tables  # noqa: E402
from app.services.security import create_access_token  # noqa: E402
import app.services.security as _sec  # noqa: E402
_sec.JWT_SECRET = os.environ["JWT_SECRET"]

from app.afritrade.tests import _stellar_cli as cli  # noqa: E402

CONTRACT_ID = os.environ.get("AFRITRADE_TEST_CONTRACT_ID", "CDV3J4QYMSMRWUGZJMYFFKU4J7ZOWBKVMHEEJKV66B7NGFZ3JLUT44GB")
XLM_SAC_DEFAULT = "CDLZFC3SYJYDZT7K67VZ75HPJVIEUVNIXF47ZG2FB2RMQQVU2HHGCYSC"
TOTAL = "10000000"
REAL_FAILED_TX = "c201aeca9929b615dba2a2586322056efbbdb56bdc7bb42966a4328b5a5ba8b0"  # real testnet successful=false
NONEXISTENT_TX = "0" * 64

stellar_required = pytest.mark.skipif(not cli.have_stellar(), reason="stellar CLI not on PATH")

# ---------------- disposable app + db ----------------

@pytest.fixture()
def env(tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    db_path = tmp_path / "afritrade_integration.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)                 # disposable schema; NOT a migration
    create_afritrade_tables(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    app = FastAPI()
    app.include_router(auth_router)
    app.include_router(wallet_router)
    app.include_router(merchant_router)
    app.include_router(finance_router)
    app.include_router(afritrade_router)             # NOT modifying main.py; test-app only

    def override_db():
        s = Session()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_db
    # NOTE: no override of get_current_user, no override of verifier_dep.
    assert app.dependency_overrides.get(verifier_dep) is None

    # disposable AfriTechMind users (real User rows + REAL JWTs later)
    s = Session()
    users = {}
    for key, email in [("buyer", "it-buyer@example.com"), ("supplier", "it-supplier@example.com"),
                       ("arbiter", "it-arbiter@example.com"), ("ordinary", "it-ordinary@example.com")]:
        u = User(id=key, email=email, display_name=key, password_hash="x", is_active=True)
        s.add(u); users[key] = u
    s.commit(); s.close()

    client = TestClient(app)

    def auth(key: str) -> dict:
        token = create_access_token(key)             # REAL AfriTechMind JWT (HS256, iss, exp)
        return {"Authorization": f"Bearer {token}"}

    yield type("E", (), {"client": client, "users": users, "Session": Session, "auth": staticmethod(auth), "db_path": str(db_path)})


# ---------------- real on-chain identities + order ----------------

@pytest.fixture(scope="module")
def chain():
    if not cli.have_stellar():
        pytest.skip("stellar CLI not available")
    stamp = os.environ.get("AFRITRADE_IT_STAMP", str(os.getpid()))
    names = {k: f"afritrade-it-{k}-{stamp}" for k in ("buyer", "supplier", "arbiter")}
    pks = {}
    for role, name in names.items():
        cli.keys_generate(name); cli.keys_fund(name); pks[role] = cli.keys_address(name)
    asset = os.environ.get("AFRITRADE_TEST_XLM_SAC", XLM_SAC_DEFAULT) or cli.native_sac()

    with tempfile.TemporaryDirectory() as d:
        ms = os.path.join(d, "milestones.json")
        with open(ms, "w") as f:
            json.dump([{"description": "Ship goods", "amount": "4000000"},
                       {"description": "Deliver to buyer", "amount": "6000000"}], f)
        yield type("C", (), {"names": names, "pk": pks, "asset": asset, "milestones_file": ms,
                             "contract": CONTRACT_ID, "total": TOTAL, "ms_path": ms})


def _milestones_file(d):
    p = os.path.join(d, "milestones.json")
    with open(p, "w") as f:
        json.dump([{"description": "Ship goods", "amount": "4000000"},
                   {"description": "Deliver to buyer", "amount": "6000000"}], f)
    return p


def _create_offchain_and_onchain(e, chain, ms_path, title="IT order"):
    """Create real off-chain order (real JWT buyer) + real on-chain order (CLI
    disposable buyer wallet), then link via router with real JWT."""
    c = e.client
    body = {
        "title": title,
        "supplier_email": e.users["supplier"].email,
        "arbiter_email": e.users["arbiter"].email,
        "buyer_stellar_address": chain.pk["buyer"],
        "supplier_stellar_address": chain.pk["supplier"],
        "arbiter_stellar_address": chain.pk["arbiter"],
        "asset_code": "XLM",
        "asset_contract_id": chain.asset,
        "total_amount": TOTAL,
        "milestones": [{"description": "Ship goods", "amount": "4000000"},
                       {"description": "Deliver to buyer", "amount": "6000000"}],
        "network": "stellar-testnet",
    }
    r = c.post("/api/afritrade/orders", json=body, headers=e.auth("buyer"))
    assert r.status_code == 201, r.text
    order = r.json(); oid = order["id"]

    onchain_id, create_tx = cli.create_order_onchain(
        chain.contract, chain.names["buyer"], chain.pk["buyer"], chain.pk["supplier"], chain.pk["arbiter"],
        chain.asset, TOTAL, ms_path,
    )
    link = c.post(f"/api/afritrade/orders/{oid}/onchain",
                  json={"contract_id": chain.contract, "onchain_order_id": onchain_id, "tx_hash": create_tx},
                  headers=e.auth("buyer"))
    assert link.status_code == 200, link.text
    return oid, onchain_id, create_tx


# ---------------- (3,4,5) order creation, linking, authz, fail-closed tx, journey ----------------

@stellar_required
def test_real_jwt_order_creation_and_onchain_linking(env, chain, tmp_path):
    e = env; oid_onchain = None
    c = e.client
    # real JWT required
    assert c.post("/api/afritrade/orders", json={}).status_code in (401, 422)
    assert c.post("/api/afritrade/orders", json={}, headers={"Authorization": "Bearer not-a-real-jwt"}).status_code == 401

    oid, onchain_id, create_tx = _create_offchain_and_onchain(e, chain, _milestones_file(tmp_path))
    oid_onchain = onchain_id

    # read back with real JWT; party-only
    got = c.get(f"/api/afritrade/orders/{oid}", headers=e.auth("buyer"))
    assert got.status_code == 200 and got.json()["order"]["onchain_verified"] is True
    assert got.json()["order"]["onchain_order_id"] == oid_onchain
    assert c.get(f"/api/afritrade/orders/{oid}", headers=e.auth("supplier")).status_code == 200

    # ---- (5) nonexistent + failed + invalid Stellar tx rejected (real verifier) ----
    # nonexistent 64-hex on /fund (order not funded anyway) -> not 200; and on /onchain for a fresh order
    assert c.post(f"/api/afritrade/orders/{oid}/fund", json={"tx_hash": NONEXISTENT_TX}, headers=e.auth("buyer")).status_code in (409, 502)
    # invalid format
    assert c.post(f"/api/afritrade/orders/{oid}/fund", json={"tx_hash": "deadbeef"}, headers=e.auth("buyer")).status_code == 422
    # real failed testnet tx rejected
    r = c.post(f"/api/afritrade/orders/{oid}/sync", json={"tx_hash": REAL_FAILED_TX}, headers=e.auth("buyer"))
    assert r.status_code == 502, r.text
    # a real but unrelated tx (the create_order tx) is not proof of funding
    assert c.post(f"/api/afritrade/orders/{oid}/fund", json={"tx_hash": create_tx}, headers=e.auth("buyer")).status_code in (409, 502)


@stellar_required
def test_real_full_journey_accept_fund_evidence_confirm_settlement(env, chain, tmp_path):
    e = env; c = e.client; ms = _milestones_file(tmp_path)
    oid, onchain_id, _ = _create_offchain_and_onchain(e, chain, ms, title="journey")
    cn = chain.contract; names = chain.names; pk = chain.pk

    # on-chain accept (disposable supplier wallet signs) + router verify with real JWT supplier
    t_accept = cli.tx_hash(cli.invoke(cn, names["supplier"], "accept_order", ["--supplier", pk["supplier"], "--id", str(onchain_id)]))
    r = c.post(f"/api/afritrade/orders/{oid}/accept", json={"tx_hash": t_accept}, headers=e.auth("supplier"))
    assert r.status_code == 200, r.text; assert r.json()["onchain_status"] == "Accepted"

    # on-chain fund (disposable buyer wallet) + router verify
    t_fund = cli.tx_hash(cli.invoke(cn, names["buyer"], "fund_escrow", ["--buyer", pk["buyer"], "--id", str(onchain_id), "--amount", TOTAL]))
    r = c.post(f"/api/afritrade/orders/{oid}/fund", json={"tx_hash": t_fund}, headers=e.auth("buyer"))
    assert r.status_code == 200, r.text
    assert r.json()["onchain_status"] == "Funded" and r.json()["escrowed"] == TOTAL

    # milestone 0 evidence + confirm
    t_ev0 = cli.tx_hash(cli.invoke(cn, names["supplier"], "submit_milestone", ["--supplier", pk["supplier"], "--id", str(onchain_id), "--milestone_id", "0", "--evidence", "BOL-12345"]))
    r = c.post(f"/api/afritrade/orders/{oid}/milestones/0/evidence", json={"evidence": "BOL-12345", "tx_hash": t_ev0}, headers=e.auth("supplier"))
    assert r.status_code == 200, r.text
    t_c0 = cli.tx_hash(cli.invoke(cn, names["buyer"], "confirm_milestone", ["--buyer", pk["buyer"], "--id", str(onchain_id), "--milestone_id", "0"]))
    r = c.post(f"/api/afritrade/orders/{oid}/milestones/0/confirm", json={"tx_hash": t_c0}, headers=e.auth("buyer"))
    assert r.status_code == 200, r.text; assert int(r.json()["order"]["onchain_released"]) == 4000000

    # milestone 1 evidence + confirm -> settlement
    t_ev1 = cli.tx_hash(cli.invoke(cn, names["supplier"], "submit_milestone", ["--supplier", pk["supplier"], "--id", str(onchain_id), "--milestone_id", "1", "--evidence", "POD-67890"]))
    assert c.post(f"/api/afritrade/orders/{oid}/milestones/1/evidence", json={"evidence": "POD-67890", "tx_hash": t_ev1}, headers=e.auth("supplier")).status_code == 200
    t_c1 = cli.tx_hash(cli.invoke(cn, names["buyer"], "confirm_milestone", ["--buyer", pk["buyer"], "--id", str(onchain_id), "--milestone_id", "1"]))
    r = c.post(f"/api/afritrade/orders/{oid}/milestones/1/confirm", json={"tx_hash": t_c1}, headers=e.auth("buyer"))
    assert r.status_code == 200, r.text; assert r.json()["onchain_status"] == "Released"

    # settlement verification: sync + transactions + on-chain read
    sync = c.post(f"/api/afritrade/orders/{oid}/sync", json={}, headers=e.auth("buyer"))
    assert sync.status_code == 200 and sync.json()["onchain_status"] == "Released"
    txs = c.get(f"/api/afritrade/orders/{oid}/transactions", headers=e.auth("buyer")).json()
    assert any(e["tx_hash"] == t_c1 for e in txs["verified_events"])
    # verifiable references; no secrets
    blob = json.dumps(txs).lower()
    assert "secret" not in [k for k in txs.keys()] and "seed" not in blob

    # order in terminal state; released amounts
    o = c.get(f"/api/afritrade/orders/{oid}", headers=e.auth("buyer")).json()["order"]
    assert o["onchain_status"] == "Released" and int(o["onchain_released"]) == int(TOTAL) and int(o["onchain_escrowed"]) == 0


@stellar_required
def test_real_dispute_and_arbiter_settlement(env, chain, tmp_path):
    e = env; c = e.client; ms = _milestones_file(tmp_path)
    oid, onchain_id, _ = _create_offchain_and_onchain(e, chain, ms, title="dispute")
    cn = chain.contract; names = chain.names; pk = chain.pk
    cli.invoke(cn, names["supplier"], "accept_order", ["--supplier", pk["supplier"], "--id", str(onchain_id)])
    t_fund = cli.tx_hash(cli.invoke(cn, names["buyer"], "fund_escrow", ["--buyer", pk["buyer"], "--id", str(onchain_id), "--amount", TOTAL]))
    assert c.post(f"/api/afritrade/orders/{oid}/fund", json={"tx_hash": t_fund}, headers=e.auth("buyer")).status_code == 200

    # buyer raises dispute on-chain + router verify
    t_disp = cli.tx_hash(cli.invoke(cn, names["buyer"], "raise_dispute", ["--caller", pk["buyer"], "--id", str(onchain_id), "--reason", "goods not as described"]))
    r = c.post(f"/api/afritrade/orders/{oid}/disputes", json={"reason": "goods not as described", "tx_hash": t_disp}, headers=e.auth("buyer"))
    assert r.status_code == 200, r.text; assert r.json()["onchain_status"] == "Disputed"

    # arbiter resolves on-chain (RefundBuyer) + router verify (arbiter-only)
    t_res = cli.tx_hash(cli.invoke(cn, names["arbiter"], "resolve_dispute", ["--arbiter", pk["arbiter"], "--id", str(onchain_id), "--outcome", "RefundBuyer"]))
    r = c.post(f"/api/afritrade/orders/{oid}/disputes/resolve", json={"outcome": "RefundBuyer", "tx_hash": t_res}, headers=e.auth("arbiter"))
    assert r.status_code == 200, r.text; assert r.json()["onchain_status"] == "Refunded"
    assert int(r.json()["order"]["onchain_refunded"]) == int(TOTAL)


# ---------------- (4) authorization: ordinary authenticated user cannot do privileged/unauthorized actions ----------------

@stellar_required
def test_ordinary_user_cannot_do_arbiter_or_unauthorized_actions(env, chain, tmp_path):
    e = env; c = e.client; ms = _milestones_file(tmp_path)
    oid, onchain_id, _ = _create_offchain_and_onchain(e, chain, ms, title="authz")
    ordinary = e.auth("ordinary")          # real JWT, NOT a party, NOT arbiter
    buyer = e.auth("buyer"); supplier = e.auth("supplier"); arbiter = e.auth("arbiter")
    cn = chain.contract; names = chain.names; pk = chain.pk
    cli.invoke(cn, names["supplier"], "accept_order", ["--supplier", pk["supplier"], "--id", str(onchain_id)])
    t_fund = cli.tx_hash(cli.invoke(cn, names["buyer"], "fund_escrow", ["--buyer", pk["buyer"], "--id", str(onchain_id), "--amount", TOTAL]))
    c.post(f"/api/afritrade/orders/{oid}/fund", json={"tx_hash": t_fund}, headers=buyer)

    # ordinary (authenticated, non-party) cannot view
    assert c.get(f"/api/afritrade/orders/{oid}", headers=ordinary).status_code == 403
    assert c.get(f"/api/afritrade/orders/{oid}/transactions", headers=ordinary).status_code == 403

    # ordinary cannot perform arbiter-only action
    assert c.post(f"/api/afritrade/orders/{oid}/disputes/resolve", json={"outcome": "RefundBuyer", "tx_hash": "a" * 64}, headers=ordinary).status_code == 403
    # ordinary cannot perform buyer-only actions
    assert c.post(f"/api/afritrade/orders/{oid}/fund", json={"tx_hash": "a" * 64}, headers=ordinary).status_code == 403
    assert c.post(f"/api/afritrade/orders/{oid}/milestones/0/confirm", json={"tx_hash": "a" * 64}, headers=ordinary).status_code == 403
    assert c.post(f"/api/afritrade/orders/{oid}/cancel", json={"tx_hash": "a" * 64}, headers=ordinary).status_code == 403
    # ordinary cannot perform supplier-only actions
    assert c.post(f"/api/afritrade/orders/{oid}/accept", json={}, headers=ordinary).status_code == 403
    assert c.post(f"/api/afritrade/orders/{oid}/milestones/0/evidence", json={"evidence": "x", "tx_hash": "a" * 64}, headers=ordinary).status_code == 403
    # ordinary cannot raise dispute
    assert c.post(f"/api/afritrade/orders/{oid}/disputes", json={"reason": "x", "tx_hash": "a" * 64}, headers=ordinary).status_code == 403
    # ordinary cannot link on-chain
    assert c.post(f"/api/afritrade/orders/{oid}/onchain", json={"contract_id": cn, "onchain_order_id": onchain_id, "tx_hash": "a" * 64}, headers=ordinary).status_code == 403

    # role separation among parties: supplier cannot arbiter-resolve; buyer cannot accept-as-supplier; supplier cannot buyer-fund
    assert c.post(f"/api/afritrade/orders/{oid}/disputes/resolve", json={"outcome": "RefundBuyer", "tx_hash": "a" * 64}, headers=supplier).status_code == 403
    assert c.post(f"/api/afritrade/orders/{oid}/disputes/resolve", json={"outcome": "RefundBuyer", "tx_hash": "a" * 64}, headers=buyer).status_code == 403
    assert c.post(f"/api/afritrade/orders/{oid}/accept", json={}, headers=buyer).status_code == 403
    assert c.post(f"/api/afritrade/orders/{oid}/fund", json={"tx_hash": "a" * 64}, headers=supplier).status_code == 403

    # arbiter cannot do buyer/supplier-only actions
    assert c.post(f"/api/afritrade/orders/{oid}/fund", json={"tx_hash": "a" * 64}, headers=arbiter).status_code == 403
    assert c.post(f"/api/afritrade/orders/{oid}/accept", json={}, headers=arbiter).status_code == 403

    # unauthenticated cannot do anything
    assert c.post(f"/api/afritrade/orders/{oid}/disputes/resolve", json={"outcome": "RefundBuyer", "tx_hash": "a" * 64}).status_code == 401


# ---------------- (6) existing merchant + personal wallet unaffected ----------------

def test_merchant_and_personal_wallet_unaffected(env):
    """No testnet needed. Disposable DB; real JWT; existing routers intact."""
    e = env; c = e.client

    # personal wallet: register real user on disposable db -> NGN wallet + ledger, JWT
    reg = c.post("/api/auth/register", json={
        "email": "it-wallet@example.com", "display_name": "IT Wallet",
        "password": "StrongPass123!word",  # disposable
    })
    assert reg.status_code == 201, reg.text
    tok = reg.json()["access_token"]
    h = {"Authorization": "Bearer " + tok}
    w = c.get("/api/wallet", headers=h)
    assert w.status_code == 200 and w.json()["wallet"]["currency"] == "NGN"
    assert w.json()["wallet"]["balance"] in ("0","0.0000000")
    # simulated deposit on disposable wallet (no real money)
    dep = c.post("/api/wallet/simulate-deposit", json={"amount": "100.00", "source": "demo_bank", "idempotency_key": "it-wallet-key-0001"}, headers=h)
    assert dep.status_code == 200, dep.text
    assert c.get("/api/wallet", headers=h).json()["wallet"]["balance"].startswith("100")
    txns = c.get("/api/wallet/transactions", headers=h)
    assert txns.status_code == 200 and len(txns.json()["transactions"]) >= 1
    # finance summary still works
    assert c.get("/api/finance/summary", headers=h).status_code == 200

    # merchant workspace unaffected
    app = c.post("/api/merchant/applications", json={
        "business_name": "IT Cocoa", "country_code": "NG", "business_type": "trade",
    }, headers=h)
    assert app.status_code in (200, 201), app.text
    assert c.get("/api/merchant/applications/me", headers=h).status_code == 200
    ws = c.get("/api/merchant/workspaces", headers=h)
    assert ws.status_code == 200, ws.text

    # AfriTrade did not shadow existing routes
    paths = c.app.openapi()["paths"]
    assert "/api/merchant/workspaces" in paths and "/api/wallet" in paths and "/api/afritrade/orders" in paths
