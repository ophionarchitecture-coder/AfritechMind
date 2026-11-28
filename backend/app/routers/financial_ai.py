import json
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    User,
    SavingsVault,
    LedgerAccount,
    LedgerPosting,
    LedgerTransaction,
)
from app.routers.auth import get_current_user
from app.routers.wallet import get_wallet_and_account
from app.services.ledger import get_account_balance
from app.services.ollama_service import OllamaError, OllamaService


router = APIRouter(
    prefix="/api/ai",
    tags=["Financial AI"],
)


def money_string(value: Decimal) -> str:
    return str(value.quantize(Decimal("0.01")))


def utc_datetime(value):
    if value is None:
        return None

    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


@router.post("/financial-summary")
def generate_financial_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Read only the authenticated user's existing demo-ledger wallet.
    wallet, wallet_account = get_wallet_and_account(
        db,
        current_user.id,
    )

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

    reserved = Decimal("0")
    vault_details = []

    for vault in vaults:
        vault_account = (
            db.query(LedgerAccount)
            .filter(
                LedgerAccount.account_code == f"VAULT:{vault.id}",
                LedgerAccount.owner_user_id == current_user.id,
                LedgerAccount.wallet_id == wallet.id,
            )
            .first()
        )

        if vault_account is None:
            continue

        vault_balance = get_account_balance(db, vault_account)
        reserved += vault_balance

        target = Decimal(str(vault.target_amount))
        progress = (
            min(100, float(vault_balance / target * 100))
            if target > 0
            else 0
        )

        vault_details.append({
            "name": vault.name,
            "balance": money_string(vault_balance),
            "target": money_string(target),
            "progress_percent": round(progress, 1),
            "currency": vault.currency,
            "status": vault.status,
        })

    now = datetime.now(timezone.utc)
    month_start = now.replace(
        day=1,
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )

    monthly_records = (
        db.query(LedgerTransaction, LedgerPosting)
        .join(
            LedgerPosting,
            LedgerPosting.transaction_id == LedgerTransaction.id,
        )
        .filter(
            LedgerPosting.account_id == wallet_account.id,
            LedgerPosting.currency == wallet.currency,
            LedgerTransaction.status == "posted",
            LedgerTransaction.created_at >= month_start,
        )
        .order_by(LedgerTransaction.created_at.desc())
        .all()
    )

    monthly_inflows = Decimal("0")
    monthly_outflows = Decimal("0")

    for transaction, posting in monthly_records:
        if posting.side == "credit":
            monthly_inflows += posting.amount
        elif posting.side == "debit":
            monthly_outflows += posting.amount

    recent_records = (
        db.query(LedgerTransaction, LedgerPosting)
        .join(
            LedgerPosting,
            LedgerPosting.transaction_id == LedgerTransaction.id,
        )
        .filter(
            LedgerPosting.account_id == wallet_account.id,
            LedgerPosting.currency == wallet.currency,
            LedgerTransaction.status == "posted",
        )
        .order_by(LedgerTransaction.created_at.desc())
        .limit(15)
        .all()
    )

    recent_transactions = []

    for transaction, posting in recent_records:
        recent_transactions.append({
            "type": transaction.transaction_type,
            "description": transaction.description or "No description",
            "direction": posting.side,
            "amount": money_string(posting.amount),
            "currency": posting.currency,
            "date": (
                utc_datetime(transaction.created_at).isoformat()
                if transaction.created_at
                else None
            ),
        })

    financial_data = {
        "wallet_type": "Internal demo ledger",
        "currency": wallet.currency,
        "network": wallet.network,
        "available_balance": money_string(available),
        "reserved_savings": money_string(reserved),
        "total_ledger_balance": money_string(available + reserved),
        "monthly_inflows": money_string(monthly_inflows),
        "monthly_outflows": money_string(monthly_outflows),
        "monthly_net_flow": money_string(
            monthly_inflows - monthly_outflows
        ),
        "vault_count": len(vault_details),
        "savings_vaults": vault_details,
        "recent_transactions": recent_transactions,
        "data_limitations": [
            "Monthly inflows are ledger credits, not necessarily earned income.",
            "Monthly outflows are ledger debits, not necessarily discretionary spending.",
            "Only posted transactions in this internal demo ledger are included.",
            "Stellar XLM and USDC assets are not included in these figures.",
            "No external bank accounts or unrecorded cash activity are included.",
        ],
    }

    system_prompt = """
You are AfriTechMind Financial AI, a careful financial analysis assistant.

Analyse only the financial data supplied by the application.

Rules:
1. Never invent income, expenses, balances, transactions or savings goals.
2. Clearly distinguish ledger inflows from earned income.
3. Clearly distinguish ledger outflows from discretionary spending.
4. Identify useful patterns only when the supplied records support them.
5. Explain financial risks and opportunities in plain, practical language.
6. Give realistic recommendations suitable for an everyday African user.
7. Do not claim to have moved, saved, invested or transferred money.
8. Never instruct the application to execute financial transactions.
9. Do not treat the internal demo ledger as a real Stellar wallet.
10. Mention missing information when it limits your analysis.
11. Do not promise investment returns or guaranteed savings.
12. Keep the response structured and concise.

Use these headings:
## Financial health
## Money overview
## Spending and cash-flow observations
## Savings progress
## Risks to watch
## Recommended next steps

If there is insufficient data for a section, say so honestly.
"""

    prompt = (
        "Prepare a financial summary for the authenticated user "
        "using the following application-generated data.\n\n"
        + json.dumps(financial_data, ensure_ascii=False, indent=2)
    )

    service = OllamaService()

    try:
        answer = service.generate(
            prompt=prompt,
            system=system_prompt,
        )
    except (OllamaError, ValueError) as error:
        raise HTTPException(
            status_code=503,
            detail=(
                "Financial records were retrieved, but the local AI "
                f"could not generate the analysis: {error}"
            ),
        ) from error

    return {
        "success": True,
        "model": service.model,
        "generated_at": now.isoformat(),
        "financial_data": financial_data,
        "ai_summary": answer,
        "read_only": True,
    }
