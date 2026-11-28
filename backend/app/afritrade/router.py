"""AfriTrade API router (isolated; prefix /api/afritrade).

Reuses AfriTechMind auth (`get_current_user`). Does NOT modify protected
AfriTechMind files. Strong input validation (Pydantic) + explicit
authorization + server-side on-chain verification. No secret keys.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.routers.auth import get_current_user
from app.afritrade import service
from app.afritrade.schemas import (
    ConfirmRequest,
    CreateOrderRequest,
    DisputeRequest,
    EvidenceRequest,
    FundRequest,
    LinkOnChainRequest,
    ResolveDisputeRequest,
    SyncRequest,
    TxHashRequest,
)
from app.afritrade.stellar import EscrowVerifier, get_verifier

router = APIRouter(prefix="/api/afritrade", tags=["AfriTrade"])


def verifier_dep() -> EscrowVerifier:
    return get_verifier()


def _milestones(db: Session, order_id: str):
    return [
        {
            "id": m.id,
            "onchain_milestone_id": m.onchain_milestone_id,
            "description": m.description,
            "amount": str(int(m.amount)),
            "state": m.state,
            "evidence": m.evidence,
            "evidence_tx_hash": m.evidence_tx_hash,
            "released_tx_hash": m.released_tx_hash,
        }
        for m in service.milestones_for(db, order_id)
    ]


def _serialize(db: Session, order, *, with_events: bool = False) -> dict:
    out = {
        "id": order.id,
        "network": order.network,
        "app_status": order.app_status,
        "title": order.title,
        "description": order.description,
        "buyer_user_id": order.buyer_user_id,
        "supplier_user_id": order.supplier_user_id,
        "arbiter_user_id": order.arbiter_user_id,
        "buyer_stellar_address": order.buyer_stellar_address,
        "supplier_stellar_address": order.supplier_stellar_address,
        "arbiter_stellar_address": order.arbiter_stellar_address,
        "asset_code": order.asset_code,
        "asset_contract_id": order.asset_contract_id,
        "total_amount": str(int(order.total_amount)),
        "contract_id": order.contract_id,
        "onchain_order_id": order.onchain_order_id,
        "onchain_status": order.onchain_status,
        "onchain_escrowed": (None if order.onchain_escrowed is None else str(int(order.onchain_escrowed))),
        "onchain_released": (None if order.onchain_released is None else str(int(order.onchain_released))),
        "onchain_refunded": (None if order.onchain_refunded is None else str(int(order.onchain_refunded))),
        "onchain_verified": order.onchain_verified,
        "last_verified_at": order.last_verified_at.isoformat() if order.last_verified_at else None,
        "last_tx_hash": order.last_tx_hash,
        "milestones": _milestones(db, order.id),
        "created_at": order.created_at.isoformat(),
        "updated_at": order.updated_at.isoformat(),
    }
    if with_events:
        out["events"] = [
            {
                "kind": e.kind,
                "onchain_status": e.onchain_status,
                "tx_hash": e.tx_hash,
                "actor_user_id": e.actor_user_id,
                "verified": e.verified,
                "detail": e.detail,
                "created_at": e.created_at.isoformat(),
            }
            for e in service.events_for(db, order.id)
        ]
    return out


@router.post("/orders", status_code=status.HTTP_201_CREATED)
def create_order(
    req: CreateOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    verifier: EscrowVerifier = Depends(verifier_dep),
):
    order = service.create_order(db, current_user, req)
    return _serialize(db, order, with_events=True)


@router.get("/orders")
def list_orders(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return {"success": True, "orders": [_serialize(db, o) for o in service.list_orders_for_user(db, current_user.id)]}


@router.get("/orders/{order_id}")
def get_order(order_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    order = service.require_party(db, order_id, current_user, ("buyer", "supplier", "arbiter"))
    return {"success": True, "order": _serialize(db, order, with_events=True)}


@router.get("/orders/{order_id}/transactions")
def list_transactions(order_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    order = service.require_party(db, order_id, current_user, ("buyer", "supplier", "arbiter"))
    events = service.events_for(db, order.id)
    return {
        "success": True,
        "network": order.network,
        "contract_id": order.contract_id,
        "onchain_order_id": order.onchain_order_id,
        "last_tx_hash": order.last_tx_hash,
        "verified_events": [
            {"kind": e.kind, "tx_hash": e.tx_hash, "onchain_status": e.onchain_status, "created_at": e.created_at.isoformat()}
            for e in events if e.verified
        ],
        "note": "Only server-verified on-chain references are listed. No secret keys.",
    }


@router.post("/orders/{order_id}/onchain")
def link_onchain(
    order_id: str, req: LinkOnChainRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    verifier: EscrowVerifier = Depends(verifier_dep),
):
    order = service.require_party(db, order_id, current_user, ("buyer", "supplier"))
    oc = service.link_onchain(db, order, verifier, contract_id=req.contract_id,
                              onchain_order_id=req.onchain_order_id, tx_hash=req.tx_hash, actor_user_id=current_user.id)
    return {"success": True, "order": _serialize(db, order, with_events=True), "onchain_status": oc.status}


@router.post("/orders/{order_id}/accept")
def accept_order(
    order_id: str, req: SyncRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    verifier: EscrowVerifier = Depends(verifier_dep),
):
    order = service.require_party(db, order_id, current_user, ("supplier",))
    oc = service.accept_order(db, order, verifier, user=current_user, tx_hash=req.tx_hash)
    return {"success": True, "onchain_status": oc.status, "order": _serialize(db, order)}


@router.post("/orders/{order_id}/fund")
def record_funding(
    order_id: str, req: FundRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    verifier: EscrowVerifier = Depends(verifier_dep),
):
    order = service.require_party(db, order_id, current_user, ("buyer",))
    oc = service.record_funding(db, order, verifier, user=current_user, tx_hash=req.tx_hash)
    return {"success": True, "onchain_status": oc.status, "escrowed": str(oc.escrowed), "order": _serialize(db, order)}


@router.post("/orders/{order_id}/milestones/{milestone_id}/evidence")
def record_evidence(
    order_id: str, milestone_id: int, req: EvidenceRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    verifier: EscrowVerifier = Depends(verifier_dep),
):
    order = service.require_party(db, order_id, current_user, ("supplier",))
    oc = service.record_evidence(db, order, verifier, user=current_user, milestone_id=milestone_id,
                                 evidence=req.evidence, tx_hash=req.tx_hash)
    return {"success": True, "onchain_status": oc.status, "order": _serialize(db, order)}


@router.post("/orders/{order_id}/milestones/{milestone_id}/confirm")
def confirm_milestone(
    order_id: str, milestone_id: int, req: ConfirmRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    verifier: EscrowVerifier = Depends(verifier_dep),
):
    order = service.require_party(db, order_id, current_user, ("buyer",))
    oc = service.confirm_milestone(db, order, verifier, user=current_user, milestone_id=milestone_id, tx_hash=req.tx_hash)
    return {"success": True, "onchain_status": oc.status, "order": _serialize(db, order)}


@router.post("/orders/{order_id}/disputes")
def raise_dispute(
    order_id: str, req: DisputeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    verifier: EscrowVerifier = Depends(verifier_dep),
):
    order = service.require_party(db, order_id, current_user, ("buyer", "supplier"))
    oc = service.raise_dispute(db, order, verifier, user=current_user, reason=req.reason, tx_hash=req.tx_hash)
    return {"success": True, "onchain_status": oc.status, "order": _serialize(db, order)}


@router.post("/orders/{order_id}/disputes/resolve")
def resolve_dispute(
    order_id: str, req: ResolveDisputeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    verifier: EscrowVerifier = Depends(verifier_dep),
):
    order = service.require_party(db, order_id, current_user, ("arbiter",))
    oc = service.resolve_dispute(db, order, verifier, user=current_user, tx_hash=req.tx_hash)
    return {"success": True, "onchain_status": oc.status, "order": _serialize(db, order)}


@router.post("/orders/{order_id}/sync")
def sync_order(
    order_id: str, req: SyncRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    verifier: EscrowVerifier = Depends(verifier_dep),
):
    order = service.require_party(db, order_id, current_user, ("buyer", "supplier", "arbiter"))
    oc = service.sync_order(db, order, verifier, user=current_user, tx_hash=req.tx_hash)
    return {"success": True, "onchain_status": oc.status, "order": _serialize(db, order, with_events=True)}


@router.post("/orders/{order_id}/cancel")
def cancel_order(
    order_id: str, req: TxHashRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    verifier: EscrowVerifier = Depends(verifier_dep),
):
    order = service.require_party(db, order_id, current_user, ("buyer",))
    oc = service.cancel_order(db, order, verifier, user=current_user, tx_hash=req.tx_hash)
    return {"success": True, "onchain_status": oc.status, "order": _serialize(db, order)}
