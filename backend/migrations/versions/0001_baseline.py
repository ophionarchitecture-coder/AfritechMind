"""baseline: create all registered AfriTechMind tables (PostgreSQL-portable)

Revision ID: 0001_baseline
Revises:
Create Date: (generated; static baseline)

Proper baseline so a FRESH, EMPTY production database (e.g. Render managed
PostgreSQL) can be provisioned with `alembic upgrade head`. Previously the only
revision `fb1ab308f5a1` assumed `users`/`wallets`/`ledger_accounts` already
existed AND raised `RuntimeError` on non-SQLite. This baseline creates every
registered model table + index + constraint BEFORE `fb1ab308f5a1`, which then
becomes a no-op on a fresh DB. SQLite + PostgreSQL portable; no manual tables.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_baseline"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ---- users ----
    op.create_table(
        "users",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("display_name", sa.String(120), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    # ---- businesses (merchant) ----
    op.create_table(
        "businesses",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("owner_user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("legal_name", sa.String(200), nullable=True),
        sa.Column("country_code", sa.String(2), nullable=False),
        sa.Column("business_type", sa.String(60), nullable=False),
        sa.Column("verification_status", sa.String(30), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_businesses_owner_user_id", "businesses", ["owner_user_id"])

    # ---- wallets ----
    op.create_table(
        "wallets",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("owner_user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("business_id", sa.String(36), sa.ForeignKey("businesses.id"), nullable=True),
        sa.Column("currency", sa.String(20), nullable=False),
        sa.Column("network", sa.String(30), nullable=False),
        # Stellar PUBLIC address only. Never store secret keys here.
        sa.Column("stellar_public_address", sa.String(80), nullable=True),
        sa.Column("provider_name", sa.String(80), nullable=True),
        sa.Column("provider_account_name", sa.String(120), nullable=True),
        sa.Column("provider_account_number", sa.String(30), nullable=True),
        sa.Column("provider_reference", sa.String(120), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_wallets_owner_user_id", "wallets", ["owner_user_id"])
    op.create_index("ix_wallets_business_id", "wallets", ["business_id"])
    # personal wallets unique when business_id IS NULL
    op.create_index(
        "uq_personal_wallet_owner_currency_network", "wallets",
        ["owner_user_id", "currency", "network"], unique=True,
        sqlite_where=sa.text("business_id IS NULL"),
        postgresql_where=sa.text("business_id IS NULL"),
    )
    # business wallets unique when business_id IS NOT NULL
    op.create_index(
        "uq_business_wallet_business_currency_network", "wallets",
        ["business_id", "currency", "network"], unique=True,
        sqlite_where=sa.text("business_id IS NOT NULL"),
        postgresql_where=sa.text("business_id IS NOT NULL"),
    )

    # ---- ledger_accounts ----
    op.create_table(
        "ledger_accounts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("account_code", sa.String(100), nullable=False),
        sa.Column("owner_user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("business_id", sa.String(36), sa.ForeignKey("businesses.id"), nullable=True),
        sa.Column("wallet_id", sa.String(36), sa.ForeignKey("wallets.id"), nullable=True),
        sa.Column("currency", sa.String(20), nullable=False),
        sa.Column("account_type", sa.String(30), nullable=False),
        sa.Column("normal_balance", sa.String(10), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ledger_accounts_account_code", "ledger_accounts", ["account_code"], unique=True)
    op.create_index("ix_ledger_accounts_owner_user_id", "ledger_accounts", ["owner_user_id"])
    op.create_index("ix_ledger_accounts_business_id", "ledger_accounts", ["business_id"])
    op.create_index("ix_ledger_accounts_wallet_id", "ledger_accounts", ["wallet_id"])

    # ---- ledger_transactions ----
    op.create_table(
        "ledger_transactions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("reference", sa.String(100), nullable=False),
        sa.Column("idempotency_key", sa.String(120), nullable=True),
        sa.Column("transaction_type", sa.String(40), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("description", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("posted_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("idempotency_key", name="uq_ledger_transaction_idempotency_key"),
    )
    op.create_index("ix_ledger_transactions_reference", "ledger_transactions", ["reference"], unique=True)

    # ---- ledger_postings ----
    op.create_table(
        "ledger_postings",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("transaction_id", sa.String(36), sa.ForeignKey("ledger_transactions.id"), nullable=False),
        sa.Column("account_id", sa.String(36), sa.ForeignKey("ledger_accounts.id"), nullable=False),
        sa.Column("currency", sa.String(20), nullable=False),
        sa.Column("side", sa.String(10), nullable=False),
        sa.Column("amount", sa.Numeric(30, 7), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_posting_amount_positive"),
        sa.CheckConstraint("side IN ('debit', 'credit')", name="ck_posting_side"),
    )
    op.create_index("ix_ledger_postings_transaction_id", "ledger_postings", ["transaction_id"])
    op.create_index("ix_ledger_postings_account_id", "ledger_postings", ["account_id"])
    op.create_index("ix_posting_account_currency", "ledger_postings", ["account_id", "currency"])

    # ---- savings_vaults ----
    op.create_table(
        "savings_vaults",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("owner_user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("wallet_id", sa.String(36), sa.ForeignKey("wallets.id"), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("currency", sa.String(20), nullable=False),
        sa.Column("target_amount", sa.Numeric(30, 7), nullable=False),
        sa.Column("maturity_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("requires_dual_authorization", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("target_amount > 0", name="ck_vault_target_positive"),
    )
    op.create_index("ix_savings_vaults_owner_user_id", "savings_vaults", ["owner_user_id"])

    # ---- vault_authorizers ----
    op.create_table(
        "vault_authorizers",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("vault_id", sa.String(36), sa.ForeignKey("savings_vaults.id"), nullable=False),
        sa.Column("trusted_user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("vault_id", name="uq_vault_authorizer_vault"),
    )
    op.create_index("ix_vault_authorizers_vault_id", "vault_authorizers", ["vault_id"])

    # ---- withdrawal_requests ----
    op.create_table(
        "withdrawal_requests",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("vault_id", sa.String(36), sa.ForeignKey("savings_vaults.id"), nullable=False),
        sa.Column("requested_by_user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("currency", sa.String(20), nullable=False),
        sa.Column("amount", sa.Numeric(30, 7), nullable=False),
        sa.Column("destination", sa.String(255), nullable=False),
        sa.Column("reason", sa.String(500), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="pending_owner_confirmation"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_withdrawal_amount_positive"),
    )
    op.create_index("ix_withdrawal_requests_vault_id", "withdrawal_requests", ["vault_id"])

    # ---- withdrawal_approvals ----
    op.create_table(
        "withdrawal_approvals",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("withdrawal_request_id", sa.String(36), sa.ForeignKey("withdrawal_requests.id"), nullable=False),
        sa.Column("approver_user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("decision", sa.String(10), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("withdrawal_request_id", "approver_user_id", name="uq_withdrawal_approver"),
        sa.CheckConstraint("decision IN ('approved', 'rejected')", name="ck_withdrawal_decision"),
    )
    op.create_index("ix_withdrawal_approvals_withdrawal_request_id", "withdrawal_approvals", ["withdrawal_request_id"])

    # ---- business_memberships (merchant) ----
    op.create_table(
        "business_memberships",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("business_id", sa.String(36), sa.ForeignKey("businesses.id"), nullable=False),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("role", sa.String(30), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("invited_by_user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("business_id", "user_id", name="uq_business_membership_user"),
    )
    op.create_index("ix_business_memberships_business_id", "business_memberships", ["business_id"])
    op.create_index("ix_business_memberships_user_id", "business_memberships", ["user_id"])

    # ---- merchant_applications (merchant) ----
    op.create_table(
        "merchant_applications",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("applicant_user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("business_name", sa.String(160), nullable=False),
        sa.Column("legal_name", sa.String(200), nullable=True),
        sa.Column("country_code", sa.String(2), nullable=False),
        sa.Column("business_type", sa.String(60), nullable=False),
        sa.Column("registration_number", sa.String(100), nullable=True),
        sa.Column("website", sa.String(255), nullable=True),
        sa.Column("description", sa.String(1000), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("reviewed_by_user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("review_notes", sa.String(1000), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_merchant_applications_applicant_user_id", "merchant_applications", ["applicant_user_id"])


def downgrade() -> None:
    op.drop_table("merchant_applications")
    op.drop_table("business_memberships")
    op.drop_table("withdrawal_approvals")
    op.drop_table("withdrawal_requests")
    op.drop_table("vault_authorizers")
    op.drop_table("savings_vaults")
    op.drop_table("ledger_postings")
    op.drop_table("ledger_transactions")
    op.drop_table("ledger_accounts")
    op.drop_table("wallets")
    op.drop_table("businesses")
    op.drop_table("users")
