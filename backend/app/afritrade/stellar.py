"""AfriTrade blockchain service (server-side verification).

Stellar TESTNET ONLY. No secret keys are read, accepted, stored, or logged.
This module is the *only* place that talks to Stellar; it is read-only:

- verify a submitted transaction actually succeeded on-chain (Soroban RPC +
  Horizon), never trusting a frontend claim that funds moved;
- re-read authoritative escrow state from the `afritrade-escrow` contract via
  read-only `get_order` / `get_milestone` / `escrowed` / `status` calls;
- fail CLOSED: if anything cannot be verified, callers must not mark verified.

Mutations on-chain are performed by the *user's own wallet* (Varial/Freighter
or Stellar CLI), which signs transactions. The backend never holds keys.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any, Protocol

from app.afritrade.constants import (
    HORIZON_TESTNET_URL,
    NETWORK_NAME,
    SOROBAN_TESTNET_RPC_URL,
    STELLAR_TESTNET_PASSPHRASE,
)


class VerificationError(Exception):
    """Raised when on-chain verification cannot confirm a claim. Fail closed."""


@dataclass
class TransactionVerification:
    tx_hash: str
    successful: bool
    network: str
    contract_id: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class OnChainMilestone:
    id: int
    description: str
    amount: int
    state: str
    evidence: str | None
    released: bool


@dataclass
class OnChainOrder:
    id: int
    buyer: str
    supplier: str
    arbiter: str
    asset: str
    total_amount: int
    funded_amount: int
    released_amount: int
    refunded_amount: int
    status: str
    milestones: list[OnChainMilestone]
    dispute_reason: str | None

    @property
    def escrowed(self) -> int:
        return self.funded_amount - self.released_amount - self.refunded_amount


class EscrowVerifier(Protocol):
    """Interface the backend depends on; real impl uses Stellar testnet."""

    network: str

    def verify_transaction(self, tx_hash: str) -> TransactionVerification: ...
    def get_order(self, contract_id: str, onchain_order_id: int) -> OnChainOrder: ...
    def get_milestone(self, contract_id: str, onchain_order_id: int, milestone_id: int) -> OnChainMilestone: ...
    def escrowed(self, contract_id: str, onchain_order_id: int) -> int: ...


# ---------------- parsing helpers (defensive; fail closed) ----------------

def _as_int(value: Any, name: str) -> int:
    try:
        if isinstance(value, bool):
            raise ValueError
        if isinstance(value, int):
            return value
        if isinstance(value, str):
            return int(value)
        if isinstance(value, float):
            if not value.is_integer():
                raise ValueError
            return int(value)
    except (ValueError, TypeError) as exc:
        raise VerificationError(f"Could not parse integer '{name}'.") from exc
    raise VerificationError(f"Could not parse integer '{name}'.")


def _as_str(value: Any, name: str) -> str:
    if value is None:
        raise VerificationError(f"Missing string '{name}'.")
    # stellar_sdk.scval.to_native returns stellar_sdk.address.Address for
    # ScvAddress; extract its strkey rather than the object repr.
    addr = getattr(value, "address", None)
    if isinstance(addr, str):
        return addr
    return str(value)


def _enum_name(value: Any) -> str:
    """Soroban unit enums decode as symbol strings; tolerate tagged forms."""
    if isinstance(value, str):
        return value
    if isinstance(value, list) and value:
        # e.g. ['Funded'] or ['Split', {...}] -> first element is the tag
        return str(value[0])
    if isinstance(value, dict):
        # e.g. {'tag': 'Funded'} or {'Funded': ...}
        if "tag" in value:
            return str(value["tag"])
        if len(value) == 1:
            return str(next(iter(value)))
    raise VerificationError("Could not parse on-chain enum.")


def _parse_milestone(raw: Any) -> OnChainMilestone:
    if not isinstance(raw, dict):
        raise VerificationError("Malformed milestone.")
    return OnChainMilestone(
        id=_as_int(raw.get("id"), "milestone.id"),
        description=_as_str(raw.get("description", ""), "milestone.description"),
        amount=_as_int(raw.get("amount"), "milestone.amount"),
        state=_enum_name(raw.get("state")),
        evidence=(None if raw.get("evidence") in (None, "", []) else _as_str(raw.get("evidence"), "milestone.evidence")),
        released=bool(raw.get("released", False)),
    )


def parse_order(raw: Any) -> OnChainOrder:
    """Convert decoded SCVal (via scval.to_native) into OnChainOrder. Fail closed."""
    if not isinstance(raw, dict):
        raise VerificationError("Malformed on-chain order.")
    ms = raw.get("milestones") or []
    if not isinstance(ms, list):
        raise VerificationError("Malformed milestones.")
    order = OnChainOrder(
        id=_as_int(raw.get("id"), "order.id"),
        buyer=_as_str(raw.get("buyer"), "order.buyer"),
        supplier=_as_str(raw.get("supplier"), "order.supplier"),
        arbiter=_as_str(raw.get("arbiter"), "order.arbiter"),
        asset=_as_str(raw.get("asset"), "order.asset"),
        total_amount=_as_int(raw.get("total_amount"), "order.total_amount"),
        funded_amount=_as_int(raw.get("funded_amount"), "order.funded_amount"),
        released_amount=_as_int(raw.get("released_amount"), "order.released_amount"),
        refunded_amount=_as_int(raw.get("refunded_amount"), "order.refunded_amount"),
        status=_enum_name(raw.get("status")),
        milestones=[_parse_milestone(m) for m in ms],
        dispute_reason=(None if raw.get("dispute_reason") in (None, "", []) else _as_str(raw.get("dispute_reason"), "order.dispute_reason")),
    )
    if order.funded_amount - order.released_amount - order.refunded_amount < 0:
        raise VerificationError("On-chain invariant violated: negative escrow.")
    return order


class StellarTestnetVerifier:
    """Read-only Stellar TESTNET verifier. No secrets. Network pinned."""

    network = NETWORK_NAME

    def __init__(
        self,
        rpc_url: str | None = None,
        horizon_url: str | None = None,
        contract_id: str | None = None,
    ):
        self.rpc_url = rpc_url or os.getenv("AFRITRADE_SOROBAN_RPC_URL", SOROBAN_TESTNET_RPC_URL)
        self.horizon_url = horizon_url or os.getenv("AFRITRADE_HORIZON_URL", HORIZON_TESTNET_URL)
        self.default_contract_id = contract_id or os.getenv("AFRITRADE_ESCROW_CONTRACT_ID", "")
        # Hard pin testnet; refuse any mainnet/futurenet configuration.
        if self.rpc_url != SOROBAN_TESTNET_RPC_URL and "testnet" not in self.rpc_url:
            raise VerificationError("AfriTrade is Stellar-testnet only; refusing non-testnet RPC.")
        if "testnet" not in self.horizon_url and self.horizon_url != HORIZON_TESTNET_URL:
            raise VerificationError("AfriTrade is Stellar-testnet only; refusing non-testnet Horizon.")

    # ---- transaction verification ----
    def verify_transaction(self, tx_hash: str) -> TransactionVerification:
        tx_hash = tx_hash.strip()
        if len(tx_hash) != 64 or any(c not in "0123456789abcdefABCDEF" for c in tx_hash):
            raise VerificationError("Invalid transaction hash.")

        try:
            from stellar_sdk.soroban_server import SorobanServer
            from stellar_sdk.soroban_rpc import GetTransactionStatus

            server = SorobanServer(server_url=self.rpc_url)
            resp = server.get_transaction(tx_hash)
        except Exception as exc:  # network / not found / parse
            raise VerificationError(f"Could not verify transaction on-chain: {exc}") from exc

        successful = getattr(resp, "status", None) == GetTransactionStatus.SUCCESS
        if not successful:
            raise VerificationError("Transaction did not succeed on Stellar testnet.")

        return TransactionVerification(
            tx_hash=tx_hash,
            successful=True,
            network=NETWORK_NAME,
            raw=resp.model_dump() if hasattr(resp, "model_dump") else {},
        )

    # ---- read-only contract state ----
    def _client(self, contract_id: str):
        from stellar_sdk.contract import ContractClient

        cid = contract_id or self.default_contract_id
        if not cid:
            raise VerificationError("No escrow contract id configured.")
        return ContractClient(cid, self.rpc_url, STELLAR_TESTNET_PASSPHRASE)

    def _invoke_readonly(self, contract_id: str, fn: str, params: list[Any]) -> Any:
        from stellar_sdk import scval

        try:
            client = self._client(contract_id)
            tx = client.invoke(fn, params, simulate=True)
            result = tx.result()
        except Exception as exc:
            raise VerificationError(f"Read-only contract call '{fn}' failed: {exc}") from exc
        try:
            return scval.to_native(result)
        except Exception as exc:
            raise VerificationError(f"Could not decode contract result for '{fn}'.") from exc

    def get_order(self, contract_id: str, onchain_order_id: int) -> OnChainOrder:
        from stellar_sdk import scval

        raw = self._invoke_readonly(contract_id, "get_order", [scval.to_uint64(int(onchain_order_id))])
        return parse_order(raw)

    def get_milestone(self, contract_id: str, onchain_order_id: int, milestone_id: int) -> OnChainMilestone:
        from stellar_sdk import scval

        raw = self._invoke_readonly(
            contract_id, "get_milestone",
            [scval.to_uint64(int(onchain_order_id)), scval.to_uint32(int(milestone_id))],
        )
        return _parse_milestone(raw)

    def escrowed(self, contract_id: str, onchain_order_id: int) -> int:
        from stellar_sdk import scval

        raw = self._invoke_readonly(contract_id, "escrowed", [scval.to_uint64(int(onchain_order_id))])
        return _as_int(raw, "escrowed")


def get_verifier() -> EscrowVerifier:
    """Construct the real testnet verifier from env. No secrets read."""
    return StellarTestnetVerifier()
