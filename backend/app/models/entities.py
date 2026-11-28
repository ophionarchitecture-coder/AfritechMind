from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def new_id() -> str:
    return str(uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Business(Base):
    __tablename__ = "businesses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    owner_user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id"), index=True
    )
    name: Mapped[str] = mapped_column(String(160))
    legal_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    country_code: Mapped[str] = mapped_column(String(2))
    business_type: Mapped[str] = mapped_column(String(60))
    verification_status: Mapped[str] = mapped_column(
        String(30), default="unverified"
    )
    status: Mapped[str] = mapped_column(String(20), default="active")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )


class BusinessMembership(Base):
    __tablename__ = "business_memberships"
    __table_args__ = (
        UniqueConstraint(
            "business_id", "user_id",
            name="uq_business_membership_user",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    business_id: Mapped[str] = mapped_column(
        ForeignKey("businesses.id"), index=True
    )
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id"), index=True
    )
    role: Mapped[str] = mapped_column(String(30), default="staff")
    status: Mapped[str] = mapped_column(String(20), default="active")
    invited_by_user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    joined_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )


class MerchantApplication(Base):
    __tablename__ = "merchant_applications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    applicant_user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id"), index=True
    )
    business_name: Mapped[str] = mapped_column(String(160))
    legal_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    country_code: Mapped[str] = mapped_column(String(2))
    business_type: Mapped[str] = mapped_column(String(60))
    registration_number: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )
    website: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="pending")
    reviewed_by_user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    review_notes: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )


class Wallet(Base):
    __tablename__ = "wallets"
    __table_args__ = (
        Index(
            "uq_personal_wallet_owner_currency_network",
            "owner_user_id", "currency", "network",
            unique=True,
            sqlite_where=text("business_id IS NULL"),
            postgresql_where=text("business_id IS NULL"),
        ),
        Index(
            "uq_business_wallet_business_currency_network",
            "business_id", "currency", "network",
            unique=True,
            sqlite_where=text("business_id IS NOT NULL"),
            postgresql_where=text("business_id IS NOT NULL"),
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    owner_user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id"), index=True
    )
    business_id: Mapped[str | None] = mapped_column(
        ForeignKey("businesses.id"), nullable=True, index=True
    )
    currency: Mapped[str] = mapped_column(String(20))
    network: Mapped[str] = mapped_column(String(30))

    # Stellar public address only. Never store the secret key here.
    stellar_public_address: Mapped[str | None] = mapped_column(String(80), nullable=True)

    # These fields are populated only with details issued by a real provider.
    provider_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    provider_account_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    provider_account_number: Mapped[str | None] = mapped_column(String(30), nullable=True)
    provider_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class LedgerAccount(Base):
    __tablename__ = "ledger_accounts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    account_code: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    owner_user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id"), nullable=True, index=True
    )
    business_id: Mapped[str | None] = mapped_column(
        ForeignKey("businesses.id"), nullable=True, index=True
    )
    wallet_id: Mapped[str | None] = mapped_column(
        ForeignKey("wallets.id"), nullable=True, index=True
    )
    currency: Mapped[str] = mapped_column(String(20))
    account_type: Mapped[str] = mapped_column(String(30))
    normal_balance: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class LedgerTransaction(Base):
    __tablename__ = "ledger_transactions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    reference: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    idempotency_key: Mapped[str | None] = mapped_column(
        String(120), unique=True, nullable=True
    )
    transaction_type: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    posted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class LedgerPosting(Base):
    __tablename__ = "ledger_postings"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_posting_amount_positive"),
        CheckConstraint("side IN ('debit', 'credit')", name="ck_posting_side"),
        Index("ix_posting_account_currency", "account_id", "currency"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    transaction_id: Mapped[str] = mapped_column(
        ForeignKey("ledger_transactions.id"), index=True
    )
    account_id: Mapped[str] = mapped_column(
        ForeignKey("ledger_accounts.id"), index=True
    )
    currency: Mapped[str] = mapped_column(String(20))
    side: Mapped[str] = mapped_column(String(10))
    amount: Mapped[Decimal] = mapped_column(Numeric(30, 7))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class SavingsVault(Base):
    __tablename__ = "savings_vaults"
    __table_args__ = (
        CheckConstraint("target_amount > 0", name="ck_vault_target_positive"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    owner_user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id"), index=True
    )
    wallet_id: Mapped[str] = mapped_column(ForeignKey("wallets.id"))
    name: Mapped[str] = mapped_column(String(100))
    currency: Mapped[str] = mapped_column(String(20))
    target_amount: Mapped[Decimal] = mapped_column(Numeric(30, 7))
    maturity_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    requires_dual_authorization: Mapped[bool] = mapped_column(
        Boolean, default=True
    )
    status: Mapped[str] = mapped_column(String(20), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class VaultAuthorizer(Base):
    __tablename__ = "vault_authorizers"
    __table_args__ = (
        UniqueConstraint("vault_id", name="uq_vault_authorizer_vault"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    vault_id: Mapped[str] = mapped_column(
        ForeignKey("savings_vaults.id"), index=True
    )
    trusted_user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    accepted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class WithdrawalRequest(Base):
    __tablename__ = "withdrawal_requests"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_withdrawal_amount_positive"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    vault_id: Mapped[str] = mapped_column(
        ForeignKey("savings_vaults.id"), index=True
    )
    requested_by_user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    currency: Mapped[str] = mapped_column(String(20))
    amount: Mapped[Decimal] = mapped_column(Numeric(30, 7))
    destination: Mapped[str] = mapped_column(String(255))
    reason: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(30), default="pending_owner_confirmation")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class WithdrawalApproval(Base):
    __tablename__ = "withdrawal_approvals"
    __table_args__ = (
        UniqueConstraint(
            "withdrawal_request_id", "approver_user_id",
            name="uq_withdrawal_approver",
        ),
        CheckConstraint(
            "decision IN ('approved', 'rejected')",
            name="ck_withdrawal_decision",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    withdrawal_request_id: Mapped[str] = mapped_column(
        ForeignKey("withdrawal_requests.id"), index=True
    )
    approver_user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    decision: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
