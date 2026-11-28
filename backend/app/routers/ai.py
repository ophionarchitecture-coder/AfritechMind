from datetime import datetime, timezone
from decimal import Decimal
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.entities import (
    LedgerAccount,
    LedgerPosting,
    LedgerTransaction,
    SavingsVault,
)
from app.routers.auth import get_current_user
from app.routers.stellar import get_horizon_server, validate_public_key
from app.routers.wallet import get_wallet_and_account
from app.services.ledger import get_account_balance
from app.services.ollama_service import OllamaError, OllamaService


router = APIRouter(prefix="/api/ai", tags=["AI"])


class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=12000)
    model: str | None = Field(default=None, max_length=100)


class ChatResponse(BaseModel):
    success: bool
    model: str
    answer: str


@router.post("/chat", response_model=ChatResponse)
def chat_with_ai(request: ChatRequest):
    service = OllamaService()

    try:
        answer = service.generate(
            prompt=request.prompt,
            model=request.model,
        )

        return ChatResponse(
            success=True,
            model=request.model or service.model,
            answer=answer,
        )

    except OllamaError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("/financial-summary")
def financial_ai_summary(
    public_key: str = Query(..., min_length=56, max_length=56),
    current_user=Depends(get_current_user),
):
    """
    Read-only AI analysis of a connected public Stellar Testnet account.
    The supplied public key is not proof of account ownership.
    """
    validate_public_key(public_key)

    try:
        server = get_horizon_server()
        account = server.load_account(public_key)
        raw_data = account.raw_data

        balances = []
        for item in raw_data.get("balances", []):
            balance = {
                "asset_type": item.get("asset_type"),
                "asset_code": "XLM" if item.get("asset_type") == "native"
                else item.get("asset_code", "Unknown"),
                "balance": str(item.get("balance", "0")),
            }
            if item.get("asset_type") != "native":
                balance["asset_issuer"] = item.get("asset_issuer")
            balances.append(balance)

        response = (
            server.transactions()
            .for_account(public_key)
            .order(desc=True)
            .limit(10)
            .call()
        )
        records = response.get("_embedded", {}).get("records", [])
        recent_activity = [
            {
                "hash": record.get("hash"),
                "created_at": record.get("created_at"),
                "successful": record.get("successful"),
                "fee_charged_stroops": record.get("fee_charged"),
                "memo": record.get("memo"),
                "operation_count": record.get("operation_count"),
                "source_account": record.get("source_account"),
            }
            for record in records
        ]

        financial_data = {
            "network": "Stellar Testnet",
            "network_id": "stellar-testnet",
            "public_key": public_key,
            "ownership_verified": False,
            "balances": balances,
            "recent_activity": recent_activity,
            "activity_records_analysed": len(recent_activity),
            "savings_vaults_available": False,
            "fiat_conversion_available": False,
            "analysis_generated_at": datetime.now(timezone.utc).isoformat(),
        }

        system_prompt = """
You are AfriTechMind Financial Copilot.
Analyse only the supplied Stellar Testnet account data.

Rules:
1. Identify this as Stellar TESTNET, not mainnet or a bank account.
2. Testnet assets have no real-world monetary value.
3. List each asset separately. Never add XLM, USDC, or other assets together.
4. For non-native assets, include the asset code and issuer when discussing them.
5. Do not convert any balance to NGN or another fiat currency; no exchange rate was supplied.
6. Do not claim these balances are owned or controlled by the signed-in user.
   The public address was supplied by the client and ownership is not verified.
7. Do not invent income, expenses, savings vaults, transfers, or financial history.
8. Recent network transactions are not automatically salary, income, or household spending.
9. Explain transaction data cautiously and note that only the latest records are shown.
10. Never request passwords, private keys, or recovery phrases.
11. Never claim to have transferred, saved, invested, or moved money.
12. Be clear, concise, and useful.

Use these headings:
## Stellar Testnet snapshot
## What I noticed
## Savings and progress
## Recommendations
## Information still needed

State that savings vaults and fiat conversion are not integrated if relevant.
Do not invent financial scores or percentages.
"""

        user_prompt = (
            "Prepare a read-only summary of this public Stellar Testnet account data. "
            "Treat all values as test assets, not real money.\n\n"
            + json.dumps(financial_data, indent=2)
        )

        service = OllamaService()
        answer = service.generate(
            prompt=user_prompt,
            system=system_prompt,
        )

        return {
            "success": True,
            "model": service.model,
            "summary": answer,
            "financial_data": financial_data,
            "read_only": True,
        }

    except HTTPException:
        raise
    except OllamaError as error:
        raise HTTPException(
            status_code=503,
            detail=f"Stellar data was collected, but local AI is unavailable: {error}",
        ) from error
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail="Could not retrieve Stellar Testnet data. Check the network and try again.",
        ) from error
