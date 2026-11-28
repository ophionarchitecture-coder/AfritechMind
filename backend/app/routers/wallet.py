from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from secrets import token_hex
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    User,
    Wallet,
    LedgerAccount,
    LedgerTransaction,
    LedgerPosting,
)
from app.routers.auth import get_current_user
from app.services.ledger import (
    validate_amount,
    get_account_balance,
    get_or_create_system_account,
    post_transaction,
)


router = APIRouter(prefix="/api/wallet", tags=["Wallet"])


class TransferRequest(BaseModel):
    recipient_email: str = Field(min_length=5, max_length=255)
    amount: Decimal
    description: str | None = Field(default=None, max_length=255)
    idempotency_key: str = Field(min_length=8, max_length=80)



class SimulatedDepositRequest(BaseModel):
    amount: Decimal
    source: Literal["demo_bank", "demo_card", "demo_cash"]
    idempotency_key: str = Field(min_length=8, max_length=80)
def get_wallet_and_account(db: Session, user_id: str):
    wallet = (
        db.query(Wallet)
        .filter(
            Wallet.owner_user_id == user_id,
            Wallet.business_id.is_(None),
            Wallet.currency == "NGN",
            Wallet.network == "internal",
            Wallet.is_active.is_(True),
        )
        .first()
    )

    if wallet is None:
        raise HTTPException(
            status_code=404,
            detail="Active NGN wallet not found.",
        )

    account = (
        db.query(LedgerAccount)
        .filter(
            LedgerAccount.wallet_id == wallet.id,
            LedgerAccount.currency == wallet.currency,
            LedgerAccount.account_type == "wallet",
        )
        .first()
    )

    if account is None:
        raise HTTPException(
            status_code=409,
            detail="Wallet ledger account is not configured.",
        )

    return wallet, account


def calculate_balance(db: Session, account_id: str) -> Decimal:
    postings = (
        db.query(LedgerPosting)
        .filter(LedgerPosting.account_id == account_id)
        .all()
    )

    credits = sum(
        (posting.amount for posting in postings if posting.side == "credit"),
        Decimal("0"),
    )

    debits = sum(
        (posting.amount for posting in postings if posting.side == "debit"),
        Decimal("0"),
    )

    return credits - debits


@router.get("")
def get_wallet(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    wallet, account = get_wallet_and_account(db, current_user.id)
    balance = calculate_balance(db, account.id)

    return {
        "success": True,
        "wallet": {
            "id": wallet.id,
            "currency": wallet.currency,
            "network": wallet.network,
            "balance": str(balance),
        },
    }


@router.get("/transactions")
def get_transactions(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=422,
            detail="Limit must be between 1 and 100.",
        )

    _, account = get_wallet_and_account(db, current_user.id)

    records = (
        db.query(LedgerTransaction, LedgerPosting)
        .join(
            LedgerPosting,
            LedgerPosting.transaction_id == LedgerTransaction.id,
        )
        .filter(LedgerPosting.account_id == account.id)
        .order_by(LedgerTransaction.created_at.desc())
        .limit(limit)
        .all()
    )

    transactions = []

    for transaction, posting in records:
        transactions.append({
            "reference": transaction.reference,
            "type": transaction.transaction_type,
            "status": transaction.status,
            "description": transaction.description,
            "direction": (
                "debit" if posting.side == "debit" else "credit"
            ),
            "amount": str(posting.amount),
            "currency": posting.currency,
            "created_at": transaction.created_at.isoformat(),
        })

    return {
        "success": True,
        "transactions": transactions,
    }


@router.post("/transfer")
def transfer(
    payload: TransferRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Validate the amount using decimal arithmetic.
    try:
        amount = Decimal(str(payload.amount))
    except (InvalidOperation, ValueError):
        raise HTTPException(
            status_code=422,
            detail="Invalid transfer amount.",
        )

    if not amount.is_finite() or amount <= 0:
        raise HTTPException(
            status_code=422,
            detail="Transfer amount must be greater than zero.",
        )

    if amount != amount.quantize(Decimal("0.01")):
        raise HTTPException(
            status_code=422,
            detail="NGN transfers must have no more than two decimal places.",
        )

    if len(payload.recipient_email.strip()) < 5 or "@" not in payload.recipient_email:
        raise HTTPException(
            status_code=422,
            detail="Enter a valid recipient email address.",
        )

    # Scope the idempotency key to the sending user.
    scoped_key = f"{current_user.id}:{payload.idempotency_key}"

    # Never execute the same request twice.
    existing = (
        db.query(LedgerTransaction)
        .filter(LedgerTransaction.idempotency_key == scoped_key)
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "This transfer request has already been processed.",
                "reference": existing.reference,
            },
        )

    sender_wallet, sender_account = get_wallet_and_account(
        db, current_user.id
    )

    recipient = (
        db.query(User)
        .filter(
            User.email == payload.recipient_email.strip().lower(),
            User.is_active.is_(True),
        )
        .first()
    )

    if recipient is None:
        raise HTTPException(
            status_code=404,
            detail="Recipient account was not found.",
        )

    if recipient.id == current_user.id:
        raise HTTPException(
            status_code=400,
            detail="You cannot transfer money to yourself.",
        )

    recipient_wallet, recipient_account = get_wallet_and_account(
        db, recipient.id
    )

    if sender_wallet.currency != recipient_wallet.currency:
        raise HTTPException(
            status_code=400,
            detail="Wallet currencies do not match.",
        )

    current_balance = calculate_balance(db, sender_account.id)

    if current_balance < amount:
        raise HTTPException(
            status_code=400,
            detail="Insufficient wallet balance.",
        )

    # Both ledger postings and the transaction are committed together.
    reference = f"ATM-{token_hex(10).upper()}"

    transaction = LedgerTransaction(
        reference=reference,
        idempotency_key=scoped_key,
        transaction_type="internal_transfer",
        status="posted",
        description=(
            payload.description.strip()
            if payload.description
            else f"Transfer to {recipient.email}"
        ),
        posted_at=datetime.now(timezone.utc),
    )

    try:
        db.add(transaction)
        db.flush()

        # Sender: debit reduces the sender's credit-normal wallet balance.
        db.add(
            LedgerPosting(
                transaction_id=transaction.id,
                account_id=sender_account.id,
                currency=sender_wallet.currency,
                side="debit",
                amount=amount,
            )
        )

        # Recipient: credit increases the recipient's wallet balance.
        db.add(
            LedgerPosting(
                transaction_id=transaction.id,
                account_id=recipient_account.id,
                currency=recipient_wallet.currency,
                side="credit",
                amount=amount,
            )
        )

        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Transfer could not be completed. Please check the balance and try again.",
        )

    return {
        "success": True,
        "message": "Internal transfer completed.",
        "reference": reference,
        "amount": str(amount),
        "currency": sender_wallet.currency,
        "recipient": recipient.email,
        "new_balance": str(
            calculate_balance(db, sender_account.id)
        ),
    }

@router.post("/simulate-deposit")
def simulate_deposit(
    payload: SimulatedDepositRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    amount = validate_amount(payload.amount)

    if amount > Decimal("100000.00"):
        raise HTTPException(
            status_code=422,
            detail="The maximum simulated deposit is NGN 100,000 per transaction.",
        )

    scoped_key = f"{current_user.id}:{payload.idempotency_key}"

    existing = (
        db.query(LedgerTransaction)
        .filter(LedgerTransaction.idempotency_key == scoped_key)
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "This simulated deposit was already processed.",
                "reference": existing.reference,
            },
        )

    source_labels = {
        "demo_bank": "Simulated demo bank funding",
        "demo_card": "Simulated demo card funding",
        "demo_cash": "Simulated demo cash funding",
    }

    wallet, wallet_account = get_wallet_and_account(db, current_user.id)

    if wallet.currency != "NGN" or wallet.network != "internal":
        raise HTTPException(
            status_code=409,
            detail="Simulated deposits are only available for the internal NGN demo wallet.",
        )

    try:
        funding_account = get_or_create_system_account(
            db,
            currency="NGN",
            account_code="SYSTEM-DEMO-FUNDING-NGN",
            account_type="demo_funding_source",
            normal_balance="debit",
        )

        transaction = post_transaction(
            db,
            transaction_type="simulated_deposit",
            description=source_labels[payload.source],
            postings=[
                (funding_account, "debit", amount),
                (wallet_account, "credit", amount),
            ],
            idempotency_key=scoped_key,
        )

        db.commit()

    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Simulated deposit could not be recorded.",
        )

    return {
        "success": True,
        "simulated": True,
        "message": "Simulated deposit recorded. No real funds were moved.",
        "reference": transaction.reference,
        "amount": str(amount),
        "currency": "NGN",
        "source": source_labels[payload.source],
        "new_balance": str(get_account_balance(db, wallet_account)),
    }
