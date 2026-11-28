from datetime import datetime, timezone
from decimal import Decimal
from secrets import token_hex

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import (
    LedgerAccount,
    LedgerPosting,
    LedgerTransaction,
)


CENT = Decimal("0.01")


def validate_amount(value) -> Decimal:
    try:
        amount = Decimal(str(value))
    except Exception:
        raise HTTPException(
            status_code=422,
            detail="Invalid monetary amount.",
        )

    if not amount.is_finite() or amount <= 0:
        raise HTTPException(
            status_code=422,
            detail="Amount must be greater than zero.",
        )

    if amount != amount.quantize(CENT):
        raise HTTPException(
            status_code=422,
            detail="NGN amounts must have no more than two decimal places.",
        )

    return amount


def get_account_balance(
    db: Session,
    account: LedgerAccount,
) -> Decimal:
    records = (
        db.query(LedgerPosting, LedgerTransaction)
        .join(
            LedgerTransaction,
            LedgerTransaction.id == LedgerPosting.transaction_id,
        )
        .filter(
            LedgerPosting.account_id == account.id,
            LedgerPosting.currency == account.currency,
            LedgerTransaction.status == "posted",
        )
        .all()
    )

    debits = Decimal("0")
    credits = Decimal("0")

    for posting, transaction in records:
        if posting.side == "debit":
            debits += posting.amount
        elif posting.side == "credit":
            credits += posting.amount

    if account.normal_balance == "credit":
        return credits - debits

    if account.normal_balance == "debit":
        return debits - credits

    raise HTTPException(
        status_code=500,
        detail=f"Invalid normal balance for account {account.account_code}.",
    )


def get_or_create_system_account(
    db: Session,
    currency: str,
    account_code: str,
    account_type: str,
    normal_balance: str = "credit",
) -> LedgerAccount:
    account = (
        db.query(LedgerAccount)
        .filter(LedgerAccount.account_code == account_code)
        .first()
    )

    if account:
        if (
            account.currency != currency
            or account.account_type != account_type
            or account.normal_balance != normal_balance
        ):
            raise HTTPException(
                status_code=409,
                detail="System ledger account configuration mismatch.",
            )

        return account

    account = LedgerAccount(
        account_code=account_code,
        currency=currency,
        account_type=account_type,
        normal_balance=normal_balance,
    )

    db.add(account)
    db.flush()

    return account


def create_vault_account(
    db: Session,
    vault_id: str,
    user_id: str,
    wallet_id: str,
    currency: str,
) -> LedgerAccount:
    account = LedgerAccount(
        account_code=f"VAULT:{vault_id}",
        owner_user_id=user_id,
        wallet_id=wallet_id,
        currency=currency,
        account_type="savings_vault",
        normal_balance="credit",
    )

    db.add(account)
    db.flush()

    return account


def post_transaction(
    db: Session,
    transaction_type: str,
    description: str,
    postings: list[tuple[LedgerAccount, str, Decimal]],
    idempotency_key: str | None = None,
) -> LedgerTransaction:
    if len(postings) < 2:
        raise HTTPException(
            status_code=500,
            detail="A ledger transaction requires at least two postings.",
        )

    debit_total = Decimal("0")
    credit_total = Decimal("0")
    currency = None

    for account, side, amount in postings:
        if side not in ("debit", "credit"):
            raise HTTPException(
                status_code=500,
                detail="Invalid ledger posting side.",
            )

        if not amount.is_finite() or amount <= 0:
            raise HTTPException(
                status_code=500,
                detail="Ledger posting amounts must be positive.",
            )

        if currency is None:
            currency = account.currency
        elif currency != account.currency:
            raise HTTPException(
                status_code=400,
                detail="A transaction cannot mix currencies.",
            )

        if side == "debit":
            debit_total += amount
        else:
            credit_total += amount

    if debit_total != credit_total:
        raise HTTPException(
            status_code=500,
            detail="Ledger transaction is not balanced.",
        )

    transaction = LedgerTransaction(
        reference=f"ATM-{token_hex(10).upper()}",
        idempotency_key=idempotency_key,
        transaction_type=transaction_type,
        status="posted",
        description=description[:255] if description else None,
        posted_at=datetime.now(timezone.utc),
    )

    db.add(transaction)
    db.flush()

    for account, side, amount in postings:
        db.add(
            LedgerPosting(
                transaction_id=transaction.id,
                account_id=account.id,
                currency=account.currency,
                side=side,
                amount=amount,
            )
        )

    db.flush()

    return transaction
