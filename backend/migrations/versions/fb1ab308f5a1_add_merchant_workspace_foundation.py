"""add merchant workspace foundation"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "fb1ab308f5a1"
down_revision: Union[str, Sequence[str], None] = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()

    if bind.dialect.name != "sqlite":
        raise RuntimeError("This migration is designed for SQLite.")

    bind.exec_driver_sql("PRAGMA legacy_alter_table=ON")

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
    op.create_index(
        "ix_merchant_applications_applicant_user_id",
        "merchant_applications",
        ["applicant_user_id"],
    )

    with op.batch_alter_table("ledger_accounts", recreate="always") as batch:
        batch.add_column(sa.Column("business_id", sa.String(36), nullable=True))
        batch.create_foreign_key(
            "fk_ledger_accounts_business_id_businesses",
            "businesses",
            ["business_id"],
            ["id"],
        )

    with op.batch_alter_table("wallets", recreate="always") as batch:
        batch.add_column(sa.Column("business_id", sa.String(36), nullable=True))
        batch.drop_constraint(
            "uq_wallet_owner_currency_network", type_="unique"
        )
        batch.create_foreign_key(
            "fk_wallets_business_id_businesses",
            "businesses",
            ["business_id"],
            ["id"],
        )

    op.create_index("ix_ledger_accounts_business_id", "ledger_accounts", ["business_id"])
    op.create_index("ix_wallets_business_id", "wallets", ["business_id"])

    op.create_index(
        "uq_personal_wallet_owner_currency_network",
        "wallets",
        ["owner_user_id", "currency", "network"],
        unique=True,
        sqlite_where=sa.text("business_id IS NULL"),
    )
    op.create_index(
        "uq_business_wallet_business_currency_network",
        "wallets",
        ["business_id", "currency", "network"],
        unique=True,
        sqlite_where=sa.text("business_id IS NOT NULL"),
    )

    bind.exec_driver_sql("PRAGMA legacy_alter_table=OFF")


def downgrade() -> None:
    bind = op.get_bind()

    for table in ("business_memberships", "merchant_applications", "businesses"):
        count = bind.execute(
            sa.text(f"SELECT COUNT(*) FROM {table}")
        ).scalar_one()
        if count:
            raise RuntimeError(
                f"Cannot downgrade: {table} contains {count} records."
            )

    business_wallets = bind.execute(
        sa.text("SELECT COUNT(*) FROM wallets WHERE business_id IS NOT NULL")
    ).scalar_one()

    business_accounts = bind.execute(
        sa.text("SELECT COUNT(*) FROM ledger_accounts WHERE business_id IS NOT NULL")
    ).scalar_one()

    if business_wallets or business_accounts:
        raise RuntimeError(
            "Cannot downgrade: business-owned financial records exist."
        )

    op.drop_index("uq_personal_wallet_owner_currency_network", table_name="wallets")
    op.drop_index("uq_business_wallet_business_currency_network", table_name="wallets")
    op.drop_index("ix_wallets_business_id", table_name="wallets")

    with op.batch_alter_table("wallets", recreate="always") as batch:
        batch.drop_column("business_id")
        batch.create_unique_constraint(
            "uq_wallet_owner_currency_network",
            ["owner_user_id", "currency", "network"],
        )

    op.drop_index("ix_ledger_accounts_business_id", table_name="ledger_accounts")

    with op.batch_alter_table("ledger_accounts", recreate="always") as batch:
        batch.drop_column("business_id")

    op.drop_index(
        "ix_merchant_applications_applicant_user_id",
        table_name="merchant_applications",
    )
    op.drop_index("ix_business_memberships_user_id", table_name="business_memberships")
    op.drop_index("ix_business_memberships_business_id", table_name="business_memberships")
    op.drop_index("ix_businesses_owner_user_id", table_name="businesses")

    op.drop_table("merchant_applications")
    op.drop_table("business_memberships")
    op.drop_table("businesses")
