from fastapi import APIRouter, Depends, HTTPException, Query
from stellar_sdk import Keypair, Server

from app.models import User
from app.routers.auth import get_current_user

router = APIRouter(prefix="/api/stellar", tags=["Stellar"])

HORIZON_TESTNET_URL = "https://horizon-testnet.stellar.org"
NETWORK_NAME = "stellar-testnet"


def get_horizon_server() -> Server:
    return Server(horizon_url=HORIZON_TESTNET_URL)


def validate_public_key(public_key: str) -> None:
    try:
        Keypair.from_public_key(public_key)
    except Exception:
        raise HTTPException(
            status_code=422,
            detail="Invalid Stellar public account address."
        )


def network_error(exc: Exception) -> HTTPException:
    if exc.__class__.__name__ in {"NotFoundError", "AccountNotFoundException"}:
        return HTTPException(
            status_code=404,
            detail="This account was not found on Stellar Testnet."
        )
    return HTTPException(
        status_code=502,
        detail="Stellar Testnet could not be reached. Please try again."
    )


@router.get("/network")
def get_network(current_user: User = Depends(get_current_user)):
    return {
        "success": True,
        "network": NETWORK_NAME,
        "network_name": "Stellar Testnet",
        "horizon_url": HORIZON_TESTNET_URL,
        "read_only": True,
        "authenticated_user": current_user.id
    }


@router.get("/account/{public_key}")
def get_account(
    public_key: str,
    current_user: User = Depends(get_current_user)
):
    validate_public_key(public_key)

    try:
        account = get_horizon_server().load_account(public_key)

        # The installed Stellar SDK stores Horizon account fields in raw_data.
        raw_data = account.raw_data
        balances = []

        for balance in raw_data.get("balances", []):
            item = {
                "asset_type": balance.get("asset_type"),
                "balance": str(balance.get("balance", "0"))
            }

            if balance.get("asset_type") == "native":
                item["asset_code"] = "XLM"
            else:
                item["asset_code"] = balance.get("asset_code")
                item["asset_issuer"] = balance.get("asset_issuer")

            balances.append(item)

        return {
            "success": True,
            "network": NETWORK_NAME,
            "public_key": public_key,
            "sequence": str(raw_data.get("sequence", account.sequence)),
            "balances": balances,
            "ownership_verified": False,
            "message": "Live public account data retrieved from Stellar Testnet."
        }

    except HTTPException:
        raise
    except Exception as exc:
        raise network_error(exc) from exc


@router.get("/transactions/{public_key}")
def get_account_transactions(
    public_key: str,
    limit: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(get_current_user)
):
    validate_public_key(public_key)

    try:
        response = (
            get_horizon_server()
            .transactions()
            .for_account(public_key)
            .order(desc=True)
            .limit(limit)
            .call()
        )

        records = response.get("_embedded", {}).get("records", [])

        transactions = [
            {
                "hash": record.get("hash"),
                "created_at": record.get("created_at"),
                "successful": record.get("successful"),
                "fee_charged": record.get("fee_charged"),
                "memo": record.get("memo"),
                "operation_count": record.get("operation_count"),
                "source_account": record.get("source_account")
            }
            for record in records
        ]

        return {
            "success": True,
            "network": NETWORK_NAME,
            "public_key": public_key,
            "count": len(transactions),
            "transactions": transactions,
            "source": "Stellar Horizon Testnet"
        }

    except HTTPException:
        raise
    except Exception as exc:
        raise network_error(exc) from exc
