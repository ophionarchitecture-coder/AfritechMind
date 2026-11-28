"""AfriTrade orchestration.

Server-side verification + read-model maintenance. Reuses AfriTechMind
`app.models.User` and `app.database`; never duplicates auth/users/wallet/ledger;
never holds Stellar secret keys; never trusts frontend claims. The on-chain
`afritrade-escrow` contract is the source of truth; we only record facts we
have independently re-verified on-chain.

Authorization is enforced here (and at the router) using the authenticated
AfriTechMind user.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import User
from app.afritrade.constants import (
    APP_STATUS_ACTIVE,
    APP_STATUS_CANCELLED,
    APP_STATUS_CREATED,
    APP_STATUS_DISPUTED,
    APP_STATUS_ONCHAIN_PENDING,
    APP_STATUS_REFUNDED,
    APP_STATUS_RELEASED,
    MAX_STRING_LEN,
    NETWORK_NAME,
    ORDER_STATUS_ACCEPTED,
    ORDER_STATUS_CANCELLED,
    ORDER_STATUS_DISPUTED,
    ORDER_STATUS_FUNDED,
    ORDER_STATUS_REFUNDED,
    ORDER_STATUS_RELEASED,
    MILESTONE_EVIDENCE_SUBMITTED,
    MILESTONE_RELEASED,
)
from app.afritrade.models import AfriTradeEvent, AfriTradeMilestone, AfriTradeOrder
from app.afritrade.schemas import CreateOrderRequest
from app.afritrade.stellar import EscrowVerifier, OnChainOrder, VerificationError

VALID_STELLAR_PREFIXES = ("G",)


def _err(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ---------------- user resolution (reuses app.models.User) ----------------

def resolve_user(db: Session, *, user_id: str | None, email: str | None, role: str) -> User:
    if not user_id and not email:
        raise _err(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Provide {role}_user_id or {role}_email.")
    q = select(User)
    if user_id:
        q = q.where(User.id == user_id)
    else:
        q = q.where(User.email == (email or "").strip().lower())
    user = db.scalar(q)
    if user is None or not user.is_active:
        raise _err(status.HTTP_404_NOT_FOUND, f"{role.capitalize()} account was not found.")
    return user


def _validate_stellar_public_key(value: str | None, field: str) -> str | None:
    if value is None:
        return None
    value = value.strip()
    try:
        from stellar_sdk import Keypair

        Keypair.from_public_key(value)
    except Exception as exc:
        raise _err(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Invalid {field}.") from exc
    return value


# ---------------- order loading + authorization ----------------

def load_order(db: Session, order_id: str) -> AfriTradeOrder:
    order = db.get(AfriTradeOrder, order_id)
    if order is None:
        raise _err(status.HTTP_404_NOT_FOUND, "AfriTrade order not found.")
    return order


def _role(order: AfriTradeOrder, user_id: str) -> str | None:
    if order.buyer_user_id == user_id:
        return "buyer"
    if order.supplier_user_id == user_id:
        return "supplier"
    if order.arbiter_user_id == user_id:
        return "arbiter"
    return None


def require_party(db: Session, order_id: str, user: User, roles: tuple[str, ...]) -> AfriTradeOrder:
    order = load_order(db, order_id)
    role = _role(order, user.id)
    if role is None:
        raise _err(status.HTTP_403_FORBIDDEN, "You are not a party to this AfriTrade order.")
    if role not in roles:
        raise _err(status.HTTP_403_FORBIDDEN, f"Only a {', '.join(roles)} can perform this action.")
    return order


def list_orders_for_user(db: Session, user_id: str) -> list[AfriTradeOrder]:
    return list(
        db.scalars(
            select(AfriTradeOrder)
            .where(
                or_(
                    AfriTradeOrder.buyer_user_id == user_id,
                    AfriTradeOrder.supplier_user_id == user_id,
                    AfriTradeOrder.arbiter_user_id == user_id,
                )
            )
            .order_by(AfriTradeOrder.created_at.desc())
        ).all()
    )


def milestones_for(db: Session, order_id: str) -> list[AfriTradeMilestone]:
    return list(
        db.scalars(
            select(AfriTradeMilestone)
            .where(AfriTradeMilestone.order_id == order_id)
            .order_by(AfriTradeMilestone.onchain_milestone_id)
        ).all()
    )


def events_for(db: Session, order_id: str) -> list[AfriTradeEvent]:
    return list(
        db.scalars(
            select(AfriTradeEvent)
            .where(AfriTradeEvent.order_id == order_id)
            .order_by(AfriTradeEvent.created_at.desc())
        ).all()
    )


def _record_event(
    db: Session, order: AfriTradeOrder, kind: str, *,
    tx_hash: str | None, actor_user_id: str | None, verified: bool,
    onchain_status: str | None = None, detail: str | None = None,
) -> None:
    db.add(
        AfriTradeEvent(
            order_id=order.id, kind=kind, onchain_status=onchain_status,
            tx_hash=tx_hash, actor_user_id=actor_user_id,
            detail=(detail[:1000] if detail else None), verified=verified,
        )
    )


# ---------------- creation ----------------

def create_order(db: Session, buyer: User, req: CreateOrderRequest) -> AfriTradeOrder:
    supplier = resolve_user(db, user_id=req.supplier_user_id, email=req.supplier_email, role="supplier")
    arbiter = resolve_user(db, user_id=req.arbiter_user_id, email=req.arbiter_email, role="arbiter")

    if supplier.id == buyer.id:
        raise _err(status.HTTP_422_UNPROCESSABLE_CONTENT, "buyer and supplier must be different users.")
    if arbiter.id in (buyer.id, supplier.id):
        raise _err(status.HTTP_422_UNPROCESSABLE_CONTENT, "arbiter must be a distinct third party.")

    total = int(req.total_amount)
    milestone_sum = sum(int(m.amount) for m in req.milestones)
    if milestone_sum != total:
        raise _err(status.HTTP_422_UNPROCESSABLE_CONTENT, "Milestone amounts must sum to total_amount.")

    buyer_addr = _validate_stellar_public_key(req.buyer_stellar_address, "buyer_stellar_address")
    supplier_addr = _validate_stellar_public_key(req.supplier_stellar_address, "supplier_stellar_address")
    arbiter_addr = _validate_stellar_public_key(req.arbiter_stellar_address, "arbiter_stellar_address")

    order = AfriTradeOrder(
        buyer_user_id=buyer.id,
        supplier_user_id=supplier.id,
        arbiter_user_id=arbiter.id,
        buyer_stellar_address=buyer_addr,
        supplier_stellar_address=supplier_addr,
        arbiter_stellar_address=arbiter_addr,
        title=req.title.strip(),
        description=(req.description.strip() if req.description else None),
        asset_code=req.asset_code.strip().upper(),
        asset_contract_id=req.asset_contract_id.strip(),
        total_amount=Decimal(total),
        network=NETWORK_NAME,
        app_status=APP_STATUS_CREATED,
    )
    db.add(order)
    db.flush()

    for i, m in enumerate(req.milestones):
        db.add(
            AfriTradeMilestone(
                order_id=order.id,
                onchain_milestone_id=i,
                description=m.description,
                amount=Decimal(int(m.amount)),
                state="Pending",
            )
        )

    _record_event(db, order, "order_created", tx_hash=None, actor_user_id=buyer.id, verified=False,
                  detail="Draft order; on-chain create_order must still be submitted + verified.")
    db.commit()
    db.refresh(order)
    return order


# ---------------- on-chain sync / verification ----------------

def _apply_onchain(db: Session, order: AfriTradeOrder, oc: OnChainOrder) -> None:
    order.onchain_status = oc.status
    order.onchain_escrowed = Decimal(oc.escrowed)
    order.onchain_released = Decimal(oc.released_amount)
    order.onchain_refunded = Decimal(oc.refunded_amount)
    order.onchain_verified = True
    order.last_verified_at = _now()

    mapping = {
        ORDER_STATUS_RELEASED: APP_STATUS_RELEASED,
        ORDER_STATUS_REFUNDED: APP_STATUS_REFUNDED,
        ORDER_STATUS_CANCELLED: APP_STATUS_CANCELLED,
        ORDER_STATUS_DISPUTED: APP_STATUS_DISPUTED,
    }
    order.app_status = mapping.get(oc.status, APP_STATUS_ACTIVE)

    by_id = {m.id: m for m in oc.milestones}
    for m in milestones_for(db, order.id):
        oc_m = by_id.get(m.onchain_milestone_id)
        if oc_m is not None:
            m.state = oc_m.state
            m.evidence = oc_m.evidence
            m.updated_at = _now()


def _sync_from_chain(db: Session, order: AfriTradeOrder, verifier: EscrowVerifier, *, tx_hash: str | None,
                     actor_user_id: str | None, kind: str) -> OnChainOrder:
    if not order.contract_id or order.onchain_order_id is None:
        raise _err(status.HTTP_409_CONFLICT, "Order is not linked to an on-chain escrow yet.")

    if tx_hash:
        try:
            verifier.verify_transaction(tx_hash)
        except VerificationError as exc:
            raise _err(status.HTTP_502_BAD_GATEWAY, f"On-chain verification failed: {exc}") from exc

    try:
        oc = verifier.get_order(order.contract_id, order.onchain_order_id)
    except VerificationError as exc:
        raise _err(status.HTTP_502_BAD_GATEWAY, f"Could not read on-chain escrow: {exc}") from exc

    _apply_onchain(db, order, oc)
    if tx_hash:
        order.last_tx_hash = tx_hash
    _record_event(db, order, kind, tx_hash=tx_hash, actor_user_id=actor_user_id, verified=True,
                  onchain_status=oc.status, detail=None)
    db.commit()
    db.refresh(order)
    return oc


def link_onchain(
    db: Session, order: AfriTradeOrder, verifier: EscrowVerifier, *,
    contract_id: str, onchain_order_id: int, tx_hash: str, actor_user_id: str,
) -> OnChainOrder:
    """Verify a user-submitted on-chain `create_order` tx + matching contract
    state, then link this off-chain record. Never trusts the frontend."""
    try:
        verifier.verify_transaction(tx_hash)
    except VerificationError as exc:
        raise _err(status.HTTP_502_BAD_GATEWAY, f"On-chain verification failed: {exc}") from exc

    try:
        oc = verifier.get_order(contract_id, onchain_order_id)
    except VerificationError as exc:
        raise _err(status.HTTP_502_BAD_GATEWAY, f"Could not read on-chain escrow: {exc}") from exc

    # Cross-check on-chain facts against this off-chain order (fail closed).
    problems = []
    if oc.total_amount != int(order.total_amount):
        problems.append("total_amount mismatch")
    if oc.asset != order.asset_contract_id:
        problems.append("asset mismatch")
    if order.buyer_stellar_address and oc.buyer != order.buyer_stellar_address:
        problems.append("buyer address mismatch")
    if order.supplier_stellar_address and oc.supplier != order.supplier_stellar_address:
        problems.append("supplier address mismatch")
    if order.arbiter_stellar_address and oc.arbiter != order.arbiter_stellar_address:
        problems.append("arbiter address mismatch")
    if len(oc.milestones) != len(milestones_for(db, order.id)):
        problems.append("milestone count mismatch")
    if problems:
        raise _err(status.HTTP_409_CONFLICT, "On-chain order does not match: " + "; ".join(problems))

    order.contract_id = contract_id
    order.onchain_order_id = onchain_order_id
    order.app_status = APP_STATUS_ONCHAIN_PENDING
    _apply_onchain(db, order, oc)
    order.last_tx_hash = tx_hash
    _record_event(db, order, "onchain_linked", tx_hash=tx_hash, actor_user_id=actor_user_id,
                  verified=True, onchain_status=oc.status)
    db.commit()
    db.refresh(order)
    return oc


# ---------------- workflow actions (each re-verifies on-chain) ----------------

def accept_order(db: Session, order: AfriTradeOrder, verifier: EscrowVerifier, *, user: User, tx_hash: str | None) -> OnChainOrder:
    oc = _sync_from_chain(db, order, verifier, tx_hash=tx_hash, actor_user_id=user.id, kind="supplier_accepted")
    if oc.status != ORDER_STATUS_ACCEPTED and oc.status not in (ORDER_STATUS_FUNDED,):
        raise _err(status.HTTP_409_CONFLICT, f"On-chain status is {oc.status}, not Accepted.")
    return oc


def record_funding(db: Session, order: AfriTradeOrder, verifier: EscrowVerifier, *, user: User, tx_hash: str) -> OnChainOrder:
    oc = _sync_from_chain(db, order, verifier, tx_hash=tx_hash, actor_user_id=user.id, kind="escrow_funded")
    if oc.status != ORDER_STATUS_FUNDED:
        raise _err(status.HTTP_409_CONFLICT, f"On-chain escrow is not Funded (status={oc.status}).")
    if oc.funded_amount != int(order.total_amount):
        raise _err(status.HTTP_409_CONFLICT, "On-chain funded_amount does not match total_amount.")
    return oc


def record_evidence(
    db: Session, order: AfriTradeOrder, verifier: EscrowVerifier, *, user: User,
    milestone_id: int, evidence: str, tx_hash: str,
) -> OnChainOrder:
    if len(evidence) > MAX_STRING_LEN:
        raise _err(status.HTTP_422_UNPROCESSABLE_CONTENT, "Evidence too long.")
    oc = _sync_from_chain(db, order, verifier, tx_hash=tx_hash, actor_user_id=user.id, kind="milestone_evidence")
    target = next((m for m in oc.milestones if m.id == milestone_id), None)
    if target is None:
        raise _err(status.HTTP_404_NOT_FOUND, "Milestone not found.")
    if target.state != MILESTONE_EVIDENCE_SUBMITTED and target.state != MILESTONE_RELEASED:
        raise _err(status.HTTP_409_CONFLICT, f"On-chain milestone state is {target.state}.")
    # store off-chain reference to evidence tx
    for m in milestones_for(db, order.id):
        if m.onchain_milestone_id == milestone_id:
            m.evidence_tx_hash = tx_hash
            m.evidence = evidence
    db.commit()
    return oc


def confirm_milestone(
    db: Session, order: AfriTradeOrder, verifier: EscrowVerifier, *, user: User, milestone_id: int, tx_hash: str,
) -> OnChainOrder:
    oc = _sync_from_chain(db, order, verifier, tx_hash=tx_hash, actor_user_id=user.id, kind="milestone_confirmed")
    target = next((m for m in oc.milestones if m.id == milestone_id), None)
    if target is None:
        raise _err(status.HTTP_404_NOT_FOUND, "Milestone not found.")
    if target.state != MILESTONE_RELEASED or not target.released:
        raise _err(status.HTTP_409_CONFLICT, f"On-chain milestone is not Released (state={target.state}).")
    for m in milestones_for(db, order.id):
        if m.onchain_milestone_id == milestone_id:
            m.released_tx_hash = tx_hash
    db.commit()
    return oc


def raise_dispute(
    db: Session, order: AfriTradeOrder, verifier: EscrowVerifier, *, user: User, reason: str, tx_hash: str,
) -> OnChainOrder:
    oc = _sync_from_chain(db, order, verifier, tx_hash=tx_hash, actor_user_id=user.id, kind="dispute_raised")
    if oc.status != ORDER_STATUS_DISPUTED:
        raise _err(status.HTTP_409_CONFLICT, f"On-chain status is {oc.status}, not Disputed.")
    return oc


def resolve_dispute(
    db: Session, order: AfriTradeOrder, verifier: EscrowVerifier, *, user: User, tx_hash: str,
    expect_terminal: str | None = None,
) -> OnChainOrder:
    oc = _sync_from_chain(db, order, verifier, tx_hash=tx_hash, actor_user_id=user.id, kind="dispute_resolved")
    if oc.status not in (ORDER_STATUS_RELEASED, ORDER_STATUS_REFUNDED):
        raise _err(status.HTTP_409_CONFLICT, f"On-chain status is {oc.status}, not a resolved terminal state.")
    if expect_terminal and oc.status != expect_terminal:
        raise _err(status.HTTP_409_CONFLICT, f"On-chain terminal status {oc.status} != expected {expect_terminal}.")
    return oc


def sync_order(db: Session, order: AfriTradeOrder, verifier: EscrowVerifier, *, user: User, tx_hash: str | None) -> OnChainOrder:
    return _sync_from_chain(db, order, verifier, tx_hash=tx_hash, actor_user_id=user.id, kind="synced")


def cancel_order(db: Session, order: AfriTradeOrder, verifier: EscrowVerifier, *, user: User, tx_hash: str) -> OnChainOrder:
    oc = _sync_from_chain(db, order, verifier, tx_hash=tx_hash, actor_user_id=user.id, kind="cancelled")
    if oc.status != ORDER_STATUS_CANCELLED:
        raise _err(status.HTTP_409_CONFLICT, f"On-chain status is {oc.status}, not Cancelled.")
    return oc
