"""AfriTrade persistence.

Additive tables bound to AfriTechMind's shared `app.database.Base`. We do NOT
modify `backend/app/models/entities.py`, `backend/app/database.py`, or any
migration. No duplicate user/auth/wallet/ledger tables are created here; these
tables only track AfriTrade order/milestone metadata + a verified audit trail.

Created additively via `create_afritrade_tables(engine)`; existing
AfriTechMind functionality is unaffected. The on-chain contract remains the
source of truth for escrow; columns here cache *server-verified* on-chain facts.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.entities import new_id, utc_now


class AfriTradeOrder(Base):
    __tablename__ = "afritrade_orders"
    __table_args__ = (
        CheckConstraint("total_amount > 0", name="ck_afritrade_total_positive"),
        UniqueConstraint("contract_id", "onchain_order_id", name="uq_afritrade_onchain"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)

    # Identity references AfriTechMind users (NOT a duplicate user table).
    buyer_user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    supplier_user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    arbiter_user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)

    # Public Stellar addresses only. NEVER secret keys. (Reuses nothing private.)
    buyer_stellar_address: Mapped[str | None] = mapped_column(String(80), nullable=True)
    supplier_stellar_address: Mapped[str | None] = mapped_column(String(80), nullable=True)
    arbiter_stellar_address: Mapped[str | None] = mapped_column(String(80), nullable=True)

    # Trade agreement.
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    asset_code: Mapped[str] = mapped_column(String(20), default="XLM")
    asset_contract_id: Mapped[str] = mapped_column(String(120))   # SAC contract address
    total_amount: Mapped[Decimal] = mapped_column(Numeric(38, 0))  # integer base units (e.g. stroops)
    network: Mapped[str] = mapped_column(String(30), default="stellar-testnet")

    # On-chain linkage (server-verified).
    contract_id: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    onchain_order_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    onchain_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    onchain_escrowed: Mapped[Decimal | None] = mapped_column(Numeric(38, 0), nullable=True)
    onchain_released: Mapped[Decimal | None] = mapped_column(Numeric(38, 0), nullable=True)
    onchain_refunded: Mapped[Decimal | None] = mapped_column(Numeric(38, 0), nullable=True)
    onchain_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_tx_hash: Mapped[str | None] = mapped_column(String(120), nullable=True)

    app_status: Mapped[str] = mapped_column(String(30), default="created")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class AfriTradeMilestone(Base):
    __tablename__ = "afritrade_milestones"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_afritrade_milestone_positive"),
        UniqueConstraint("order_id", "onchain_milestone_id", name="uq_afritrade_milestone"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    order_id: Mapped[str] = mapped_column(ForeignKey("afritrade_orders.id"), index=True)
    onchain_milestone_id: Mapped[int] = mapped_column(Integer)
    description: Mapped[str] = mapped_column(String(512))
    amount: Mapped[Decimal] = mapped_column(Numeric(38, 0))  # base units (i128)
    state: Mapped[str] = mapped_column(String(30), default="Pending")
    evidence: Mapped[str | None] = mapped_column(String(512), nullable=True)
    evidence_tx_hash: Mapped[str | None] = mapped_column(String(120), nullable=True)
    released_tx_hash: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class AfriTradeEvent(Base):
    """Append-only audit trail of *server-verified* on-chain facts.

    This is NOT a financial ledger and does not replace AfriTechMind's ledger
    or the on-chain contract; it records verified Stellar references for
    transparency. No secret keys are ever stored.
    """

    __tablename__ = "afritrade_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    order_id: Mapped[str] = mapped_column(ForeignKey("afritrade_orders.id"), index=True)
    kind: Mapped[str] = mapped_column(String(60))
    onchain_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    tx_hash: Mapped[str | None] = mapped_column(String(120), nullable=True)
    actor_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    detail: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


def create_afritrade_tables(engine) -> None:
    """Additively create ONLY AfriTrade tables. Does not touch protected files
    or any existing AfriTechMind table. Safe to call once at startup."""
    Base.metadata.create_all(
        bind=engine,
        tables=[
            AfriTradeOrder.__table__,
            AfriTradeMilestone.__table__,
            AfriTradeEvent.__table__,
        ],
    )
