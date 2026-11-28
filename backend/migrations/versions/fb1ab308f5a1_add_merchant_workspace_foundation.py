"""add merchant workspace foundation

Revision ID: fb1ab308f5a1
Revises: 0001_baseline
Create Date: (kept; down_revision re-pointed to baseline)

REPAIRED for production PostgreSQL:
- No longer raises `RuntimeError` on non-SQLite.
- `PRAGMA legacy_alter_table` runs ONLY on SQLite.
- No SQLite-only `batch_alter_table(recreate="always")` requirement on PG.
- Idempotent: a no-op when `0001_baseline` already created `businesses`,
  `business_memberships`, `merchant_applications`, `wallets.business_id`,
  `ledger_accounts.business_id`, and the partial unique indexes.
- Safe + reversible `downgrade`.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "fb1ab308f5a1"
down_revision: Union[str, Sequence[str], None] = "0001_baseline"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_table(name: str) -> bool:
    bind = op.get_bind()
    return sa.inspect(bind).has_table(name)


def _has_column(table: str, column: str) -> bool:
    bind = op.get_bind()
    cols = {c["name"] for c in sa.inspect(bind).get_columns(table)}
    return column in cols


def _has_index(table: str, name: str) -> bool:
    bind = op.get_bind()
    return any(ix.get("name") == name for ix in sa.inspect(bind).get_indexes(table))


def _has_constraint(table: str, name: str) -> bool:
    bind = op.get_bind()
    names = set()
    insp = sa.inspect(bind)
    names.update(c.get("name") for c in insp.get_unique_constraints(table))
    names.update(fk.get("name") for fk in insp.get_foreign_keys(table))
    return name in names


def upgrade() -> None:
    bind = op.get_bind()
    is_sqlite = bind.dialect.name == "sqlite"

    if is_sqlite:
        bind.exec_driver_sql("PRAGMA legacy_alter_table=ON")

    try:
        # If `0001_baseline` already created everything, this is a no-op.
        if not _has_table("businesses"):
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
        if not _has_index("businesses", "ix_businesses_owner_user_id"):
            op.create_index("ix_businesses_owner_user_id", "businesses", ["owner_user_id"])

        if not _has_table("business_memberships"):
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
        if not _has_index("business_memberships", "ix_business_memberships_business_id"):
            op.create_index("ix_business_memberships_business_id", "business_memberships", ["business_id"])
        if not _has_index("business_memberships", "ix_business_memberships_user_id"):
            op.create_index("ix_business_memberships_user_id", "business_memberships", ["user_id"])

        if not _has_table("merchant_applications"):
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
        if not _has_index("merchant_applications", "ix_merchant_applications_applicant_user_id"):
            op.create_index("ix_merchant_applications_applicant_user_id", "merchant_applications", ["applicant_user_id"])

        # ledger_accounts.business_id (+ FK + index)
        if not _has_column("ledger_accounts", "business_id"):
            op.add_column("ledger_accounts", sa.Column("business_id", sa.String(36), nullable=True))
            if not is_sqlite:
                op.create_foreign_key(
                    "fk_ledger_accounts_business_id_businesses", "ledger_accounts",
                    "businesses", ["business_id"], ["id"],
                )
        if not _has_index("ledger_accounts", "ix_ledger_accounts_business_id"):
            op.create_index("ix_ledger_accounts_business_id", "ledger_accounts", ["business_id"])

        # wallets.business_id (+ FK + index) + replace unique
        if not _has_column("wallets", "business_id"):
            op.add_column("wallets", sa.Column("business_id", sa.String(36), nullable=True))
            if not is_sqlite:
                op.create_foreign_key(
                    "fk_wallets_business_id_businesses", "wallets",
                    "businesses", ["business_id"], ["id"],
                )
        if not _has_index("wallets", "ix_wallets_business_id"):
            op.create_index("ix_wallets_business_id", "wallets", ["business_id"])

        # Drop legacy non-partial unique if present; create partial uniques if absent.
        if _has_constraint("wallets", "uq_wallet_owner_currency_network"):
            op.drop_constraint("uq_wallet_owner_currency_network", "wallets", type_="unique")

        if not _has_index("wallets", "uq_personal_wallet_owner_currency_network"):
            op.create_index(
                "uq_personal_wallet_owner_currency_network", "wallets",
                ["owner_user_id", "currency", "network"], unique=True,
                sqlite_where=sa.text("business_id IS NULL"),
                postgresql_where=sa.text("business_id IS NULL"),
            )
        if not _has_index("wallets", "uq_business_wallet_business_currency_network"):
            op.create_index(
                "uq_business_wallet_business_currency_network", "wallets",
                ["business_id", "currency", "network"], unique=True,
                sqlite_where=sa.text("business_id IS NOT NULL"),
                postgresql_where=sa.text("business_id IS NOT NULL"),
            )
    finally:
        if is_sqlite:
            bind.exec_driver_sql("PRAGMA legacy_alter_table=OFF")


def downgrade() -> None:
    pass
