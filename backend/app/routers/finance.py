from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    User,
    SavingsVault,
    LedgerAccount,
)
from app.routers.auth import get_current_user
from app.routers.wallet import get_wallet_and_account
from app.services.ledger import (
    validate_amount,
    get_account_balance,
    get_or_create_system_account,
    create_vault_account,
    post_transaction,
)


router = APIRouter(prefix="/api/finance", tags=["Unified Finance"])

ALLOWED_FIXED_DAYS = {7, 30, 90, 180, 365}


class ExpenseRequest(BaseModel):
    description: str = Field(min_length=1, max_length=255)
    amount: Decimal
    idempotency_key: str = Field(min_length=8, max_length=80)
class SimulatedWithdrawalRequest(BaseModel):
    amount: Decimal
    destination: Literal["demo_bank", "demo_cash"]
    idempotency_key: str = Field(min_length=8, max_length=80)


class SimulatedServicePaymentRequest(BaseModel):
    category: Literal["airtime", "data", "electricity", "tv"]
    amount: Decimal
    customer_reference: str = Field(min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=255)
    idempotency_key: str = Field(min_length=8, max_length=80)


class VaultCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    amount: Decimal
    vault_type: Literal["fixed", "goal"]
    days: int | None = None
    target_amount: Decimal | None = None
    idempotency_key: str = Field(min_length=8, max_length=80)


class VaultDepositRequest(BaseModel):
    amount: Decimal
    idempotency_key: str = Field(min_length=8, max_length=80)


class VaultReleaseRequest(BaseModel):
    idempotency_key: str = Field(min_length=8, max_length=80)


def scoped_key(user_id: str, key: str) -> str:
    return f"{user_id}:{key}"


def reject_duplicate(db: Session, key: str):
    from app.models import LedgerTransaction

    existing = (
        db.query(LedgerTransaction)
        .filter(LedgerTransaction.idempotency_key == key)
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "This request has already been processed.",
                "reference": existing.reference,
            },
        )


def get_user_vault(
    db: Session,
    user_id: str,
    vault_id: str,
):
    vault = (
        db.query(SavingsVault)
        .filter(
            SavingsVault.id == vault_id,
            SavingsVault.owner_user_id == user_id,
        )
        .first()
    )

    if vault is None:
        raise HTTPException(status_code=404, detail="Savings vault not found.")

    account = (
        db.query(LedgerAccount)
        .filter(
            LedgerAccount.account_code == f"VAULT:{vault.id}",
            LedgerAccount.owner_user_id == user_id,
            LedgerAccount.wallet_id == vault.wallet_id,
        )
        .first()
    )

    if account is None:
        raise HTTPException(
            status_code=409,
            detail="Savings vault ledger account is missing.",
        )

    return vault, account


def vault_is_locked(vault: SavingsVault, balance: Decimal) -> bool:
    if vault.status != "active":
        return False

    if vault.maturity_at is None:
        return balance < vault.target_amount

    maturity = vault.maturity_at
    if maturity.tzinfo is None:
        maturity = maturity.replace(tzinfo=timezone.utc)

    return datetime.now(timezone.utc) < maturity


def commit_or_conflict(db: Session):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A duplicate or conflicting financial request was detected.",
        )
    except Exception:
        db.rollback()
        raise


@router.get("/summary")
def finance_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    wallet, wallet_account = get_wallet_and_account(db, current_user.id)

    available = get_account_balance(db, wallet_account)

    vaults = (
        db.query(SavingsVault)
        .filter(
            SavingsVault.owner_user_id == current_user.id,
            SavingsVault.wallet_id == wallet.id,
            SavingsVault.status == "active",
        )
        .all()
    )

    reserved = Decimal("0.00")

    for vault in vaults:
        _, account = get_user_vault(db, current_user.id, vault.id)
        reserved += get_account_balance(db, account)

    return {
        "success": True,
        "currency": wallet.currency,
        "available_balance": str(available),
        "reserved_balance": str(reserved),
        "total_balance": str(available + reserved),
        "wallet_network": wallet.network,
        "funding_status": "internal_demo_wallet",
    }


@router.get("/vaults")
def list_vaults(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    wallet, _ = get_wallet_and_account(db, current_user.id)

    vaults = (
        db.query(SavingsVault)
        .filter(
            SavingsVault.owner_user_id == current_user.id,
            SavingsVault.wallet_id == wallet.id,
        )
        .order_by(SavingsVault.created_at.desc())
        .all()
    )

    results = []

    for vault in vaults:
        _, account = get_user_vault(db, current_user.id, vault.id)
        balance = get_account_balance(db, account)

        is_locked = (
            vault.status == "active"
            and vault_is_locked(vault, balance)
        )

        results.append({
            "id": vault.id,
            "name": vault.name,
            "type": "fixed" if vault.maturity_at else "goal",
            "balance": str(balance),
            "target_amount": str(vault.target_amount),
            "maturity_at": (
                vault.maturity_at.isoformat()
                if vault.maturity_at else None
            ),
            "status": vault.status,
            "locked": is_locked,
            "eligible_for_release": (
                vault.status == "active"
                and balance > 0
                and not is_locked
            ),
            "created_at": vault.created_at.isoformat(),
        })

    return {"success": True, "vaults": results}


@router.post("/expenses")
def create_expense(
    payload: ExpenseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    amount = validate_amount(payload.amount)
    key = scoped_key(current_user.id, payload.idempotency_key)
    reject_duplicate(db, key)

    wallet, wallet_account = get_wallet_and_account(db, current_user.id)
    balance = get_account_balance(db, wallet_account)

    if balance < amount:
        raise HTTPException(status_code=400, detail="Insufficient available balance.")

    try:
        clearing_account = get_or_create_system_account(
            db,
            currency=wallet.currency,
            account_code=f"SYSTEM-EXPENSE-CLEARING-{wallet.currency}",
            account_type="expense_clearing",
            normal_balance="credit",
        )

        transaction = post_transaction(
            db,
            transaction_type="expense",
            description=payload.description.strip(),
            postings=[
                (wallet_account, "debit", amount),
                (clearing_account, "credit", amount),
            ],
            idempotency_key=key,
        )

        commit_or_conflict(db)

    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise HTTPException(status_code=409, detail="Expense could not be recorded.")

    return {
        "success": True,
        "message": "Expense recorded.",
        "reference": transaction.reference,
        "amount": str(amount),
        "new_available_balance": str(get_account_balance(db, wallet_account)),
    }


@router.post("/simulate-withdrawal")
def simulate_withdrawal(
    payload: SimulatedWithdrawalRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    amount = validate_amount(payload.amount)
    if amount > Decimal("100000.00"):
        raise HTTPException(
            status_code=422,
            detail="The maximum simulated withdrawal is NGN 100,000 per transaction.",
        )

    key = scoped_key(current_user.id, payload.idempotency_key)
    reject_duplicate(db, key)

    wallet, wallet_account = get_wallet_and_account(db, current_user.id)
    if get_account_balance(db, wallet_account) < amount:
        raise HTTPException(status_code=400, detail="Insufficient available balance.")

    try:
        payout_account = get_or_create_system_account(
            db,
            currency=wallet.currency,
            account_code=f"SYSTEM-DEMO-PAYOUT-{wallet.currency}",
            account_type="demo_payout",
            normal_balance="credit",
        )

        transaction = post_transaction(
            db,
            transaction_type="simulated_withdrawal",
            description=(
                "Simulated demo bank withdrawal"
                if payload.destination == "demo_bank"
                else "Simulated demo cash withdrawal"
            ),
            postings=[
                (wallet_account, "debit", amount),
                (payout_account, "credit", amount),
            ],
            idempotency_key=key,
        )
        commit_or_conflict(db)

    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Simulated withdrawal could not be recorded.",
        )

    return {
        "success": True,
        "simulated": True,
        "message": "Simulated withdrawal recorded. No real funds were paid out.",
        "reference": transaction.reference,
        "amount": str(amount),
        "currency": wallet.currency,
        "destination": payload.destination,
        "new_balance": str(get_account_balance(db, wallet_account)),
    }


@router.post("/simulate-service-payment")
def simulate_service_payment(
    payload: SimulatedServicePaymentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    amount = validate_amount(payload.amount)
    if amount > Decimal("100000.00"):
        raise HTTPException(
            status_code=422,
            detail="The maximum simulated service payment is NGN 100,000 per transaction.",
        )

    key = scoped_key(current_user.id, payload.idempotency_key)
    reject_duplicate(db, key)

    wallet, wallet_account = get_wallet_and_account(db, current_user.id)
    if get_account_balance(db, wallet_account) < amount:
        raise HTTPException(status_code=400, detail="Insufficient available balance.")

    labels = {
        "airtime": "Simulated airtime purchase",
        "data": "Simulated data purchase",
        "electricity": "Simulated electricity payment",
        "tv": "Simulated TV subscription payment",
    }
    description = (
        payload.description.strip()
        if payload.description and payload.description.strip()
        else f"{labels[payload.category]} for {payload.customer_reference}"
    )
    if len(description) > 255:
        raise HTTPException(status_code=422, detail="Payment description is too long.")

    try:
        clearing_account = get_or_create_system_account(
            db,
            currency=wallet.currency,
            account_code=f"SYSTEM-DEMO-SERVICE-{payload.category.upper()}-{wallet.currency}",
            account_type="demo_service_clearing",
            normal_balance="credit",
        )

        transaction = post_transaction(
            db,
            transaction_type=f"simulated_{payload.category}",
            description=description,
            postings=[
                (wallet_account, "debit", amount),
                (clearing_account, "credit", amount),
            ],
            idempotency_key=key,
        )
        commit_or_conflict(db)

    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Simulated service payment could not be recorded.",
        )

    return {
        "success": True,
        "simulated": True,
        "message": "Simulated service payment recorded. No provider was paid.",
        "reference": transaction.reference,
        "category": payload.category,
        "customer_reference": payload.customer_reference,
        "amount": str(amount),
        "currency": wallet.currency,
        "new_balance": str(get_account_balance(db, wallet_account)),
    }

@router.post("/vaults")
def create_vault(
    payload: VaultCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    amount = validate_amount(payload.amount)
    key = scoped_key(current_user.id, payload.idempotency_key)
    reject_duplicate(db, key)

    if payload.vault_type == "fixed":
        if payload.days not in ALLOWED_FIXED_DAYS:
            raise HTTPException(
                status_code=422,
                detail="Choose one of the supported fixed periods: 7, 30, 90, 180 or 365 days.",
            )
        if payload.target_amount is not None:
            raise HTTPException(
                status_code=422,
                detail="A fixed-period vault does not accept a goal target.",
            )
        target = amount
        maturity = datetime.now(timezone.utc) + timedelta(days=payload.days)

    else:
        if payload.days is not None:
            raise HTTPException(
                status_code=422,
                detail="A goal-based vault does not accept a fixed period.",
            )
        if payload.target_amount is None:
            raise HTTPException(
                status_code=422,
                detail="Enter a savings target.",
            )
        target = validate_amount(payload.target_amount)
        if target < amount:
            raise HTTPException(
                status_code=422,
                detail="Savings target cannot be lower than the initial deposit.",
            )
        maturity = None

    wallet, wallet_account = get_wallet_and_account(db, current_user.id)

    if get_account_balance(db, wallet_account) < amount:
        raise HTTPException(status_code=400, detail="Insufficient available balance.")

    try:
        vault = SavingsVault(
            owner_user_id=current_user.id,
            wallet_id=wallet.id,
            name=payload.name.strip(),
            currency=wallet.currency,
            target_amount=target,
            maturity_at=maturity,
            requires_dual_authorization=False,
            status="active",
        )

        db.add(vault)
        db.flush()

        vault_account = create_vault_account(
            db,
            vault_id=vault.id,
            user_id=current_user.id,
            wallet_id=wallet.id,
            currency=wallet.currency,
        )

        transaction = post_transaction(
            db,
            transaction_type="savings_deposit",
            description=f"Initial deposit into {vault.name}",
            postings=[
                (wallet_account, "debit", amount),
                (vault_account, "credit", amount),
            ],
            idempotency_key=key,
        )

        commit_or_conflict(db)

    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise HTTPException(status_code=409, detail="Savings vault could not be created.")

    return {
        "success": True,
        "message": "Savings vault created.",
        "vault_id": vault.id,
        "reference": transaction.reference,
        "initial_balance": str(amount),
        "available_balance": str(get_account_balance(db, wallet_account)),
    }


@router.post("/vaults/{vault_id}/deposit")
def deposit_to_vault(
    vault_id: str,
    payload: VaultDepositRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    amount = validate_amount(payload.amount)
    key = scoped_key(current_user.id, payload.idempotency_key)
    reject_duplicate(db, key)

    wallet, wallet_account = get_wallet_and_account(db, current_user.id)
    vault, vault_account = get_user_vault(db, current_user.id, vault_id)

    if vault.status != "active":
        raise HTTPException(status_code=409, detail="This vault is not active.")

    current_vault_balance = get_account_balance(db, vault_account)

    if not vault_is_locked(vault, current_vault_balance):
        raise HTTPException(
            status_code=409,
            detail="This vault is already eligible for release.",
        )

    if vault.maturity_at is None:
        if current_vault_balance + amount > vault.target_amount:
            raise HTTPException(
                status_code=400,
                detail="This deposit would exceed the savings target.",
            )

    if get_account_balance(db, wallet_account) < amount:
        raise HTTPException(status_code=400, detail="Insufficient available balance.")

    try:
        transaction = post_transaction(
            db,
            transaction_type="savings_deposit",
            description=f"Additional deposit into {vault.name}",
            postings=[
                (wallet_account, "debit", amount),
                (vault_account, "credit", amount),
            ],
            idempotency_key=key,
        )

        commit_or_conflict(db)

    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise HTTPException(status_code=409, detail="Savings deposit could not be completed.")

    return {
        "success": True,
        "reference": transaction.reference,
        "vault_balance": str(get_account_balance(db, vault_account)),
        "available_balance": str(get_account_balance(db, wallet_account)),
    }


@router.post("/vaults/{vault_id}/release")
def release_vault(
    vault_id: str,
    payload: VaultReleaseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    key = scoped_key(current_user.id, payload.idempotency_key)
    reject_duplicate(db, key)

    wallet, wallet_account = get_wallet_and_account(db, current_user.id)
    vault, vault_account = get_user_vault(db, current_user.id, vault_id)

    if vault.status != "active":
        raise HTTPException(status_code=409, detail="This vault has already been released or closed.")

    balance = get_account_balance(db, vault_account)

    if balance <= 0:
        raise HTTPException(status_code=400, detail="This vault has no funds to release.")

    if vault_is_locked(vault, balance):
        raise HTTPException(status_code=409, detail="This savings vault is still locked.")

    try:
        transaction = post_transaction(
            db,
            transaction_type="savings_release",
            description=f"Release from {vault.name}",
            postings=[
                (vault_account, "debit", balance),
                (wallet_account, "credit", balance),
            ],
            idempotency_key=key,
        )

        vault.status = "released"
        commit_or_conflict(db)

    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise HTTPException(status_code=409, detail="Savings release could not be completed.")

    return {
        "success": True,
        "message": "Savings released to your available wallet balance.",
        "reference": transaction.reference,
        "released_amount": str(balance),
        "available_balance": str(get_account_balance(db, wallet_account)),
    }
