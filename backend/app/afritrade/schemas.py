"""AfriTrade input/output validation (strong, explicit; no trusting frontend)."""

from __future__ import annotations

import re

from pydantic import BaseModel, Field, field_validator

from app.afritrade.constants import MAX_MILESTONES, MAX_STRING_LEN, NETWORK_NAME

STELLAR_PUBLIC_KEY_RE = re.compile(r"^G[A-Z2-7]{55}$")     # ed25519 public key
STELLAR_CONTRACT_ID_RE = re.compile(r"^C[A-Z2-7]{55}$")    # contract id (strkey)
TX_HASH_RE = re.compile(r"^[0-9a-fA-F]{64}$")              # tx hash (hex)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# Smallest unit integer, no floats, no scientific notation, no negatives.
AMOUNT_RE = re.compile(r"^[1-9][0-9]{0,37}$")


def _validate_public_key(v: str | None) -> str | None:
    if v is None:
        return v
    v = v.strip()
    if not STELLAR_PUBLIC_KEY_RE.match(v):
        raise ValueError("Invalid Stellar public address (expected G... strkey).")
    return v


def _validate_contract_id(v: str | None) -> str | None:
    if v is None:
        return v
    v = v.strip()
    if not STELLAR_CONTRACT_ID_RE.match(v):
        raise ValueError("Invalid Stellar contract id (expected C... strkey).")
    return v


def _validate_amount(v: str) -> str:
    if not isinstance(v, str) or not AMOUNT_RE.match(v):
        raise ValueError("Amount must be a positive integer in base units (no decimals).")
    return v


class MilestoneIn(BaseModel):
    description: str = Field(min_length=1, max_length=MAX_STRING_LEN)
    amount: str = Field(min_length=1)  # integer base units

    @field_validator("description")
    @classmethod
    def _strip_desc(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Milestone description cannot be empty.")
        return v

    @field_validator("amount")
    @classmethod
    def _amount(cls, v: str) -> str:
        return _validate_amount(v.strip())


class CreateOrderRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)

    supplier_email: str | None = Field(default=None, max_length=255)
    supplier_user_id: str | None = Field(default=None, max_length=36)
    arbiter_email: str | None = Field(default=None, max_length=255)
    arbiter_user_id: str | None = Field(default=None, max_length=36)

    buyer_stellar_address: str | None = None
    supplier_stellar_address: str | None = None
    arbiter_stellar_address: str | None = None

    asset_code: str = Field(default="XLM", min_length=1, max_length=20)
    asset_contract_id: str = Field(min_length=1, max_length=120)
    total_amount: str = Field(min_length=1)
    milestones: list[MilestoneIn] = Field(min_length=1, max_length=MAX_MILESTONES)
    network: str = Field(default=NETWORK_NAME, max_length=30)

    @field_validator("network")
    @classmethod
    def _network(cls, v: str) -> str:
        if v != NETWORK_NAME:
            raise ValueError("AfriTrade supports stellar-testnet only.")
        return v

    @field_validator("total_amount")
    @classmethod
    def _total(cls, v: str) -> str:
        return _validate_amount(v.strip())

    @field_validator("buyer_stellar_address", "supplier_stellar_address", "arbiter_stellar_address")
    @classmethod
    def _addr(cls, v: str | None) -> str | None:
        return _validate_public_key(v)

    @field_validator("asset_contract_id")
    @classmethod
    def _asset_cid(cls, v: str) -> str:
        v = v.strip()
        # Asset contract ids are C... strkeys; native testnet SAC is still C....
        if not STELLAR_CONTRACT_ID_RE.match(v):
            raise ValueError("asset_contract_id must be a valid C... contract id.")
        return v

    @field_validator("milestones")
    @classmethod
    def _milestones_sum(cls, ms: list[MilestoneIn]) -> list[MilestoneIn]:
        return ms


class LinkOnChainRequest(BaseModel):
    contract_id: str = Field(min_length=1, max_length=120)
    onchain_order_id: int = Field(ge=0)
    tx_hash: str = Field(min_length=1, max_length=120)

    @field_validator("contract_id")
    @classmethod
    def _cid(cls, v: str) -> str:
        return _validate_contract_id(v.strip())  # type: ignore[return-value]

    @field_validator("tx_hash")
    @classmethod
    def _tx(cls, v: str) -> str:
        v = v.strip()
        if not TX_HASH_RE.match(v):
            raise ValueError("tx_hash must be a 64-char hex Stellar transaction hash.")
        return v


class TxHashRequest(BaseModel):
    tx_hash: str = Field(min_length=1, max_length=120)

    @field_validator("tx_hash")
    @classmethod
    def _tx(cls, v: str) -> str:
        v = v.strip()
        if not TX_HASH_RE.match(v):
            raise ValueError("tx_hash must be a 64-char hex Stellar transaction hash.")
        return v


class FundRequest(TxHashRequest):
    pass


class EvidenceRequest(BaseModel):
    evidence: str = Field(min_length=1, max_length=MAX_STRING_LEN)
    tx_hash: str = Field(min_length=1, max_length=120)

    @field_validator("evidence")
    @classmethod
    def _ev(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Evidence cannot be empty.")
        return v

    @field_validator("tx_hash")
    @classmethod
    def _tx(cls, v: str) -> str:
        v = v.strip()
        if not TX_HASH_RE.match(v):
            raise ValueError("tx_hash must be a 64-char hex Stellar transaction hash.")
        return v


class ConfirmRequest(TxHashRequest):
    pass


class DisputeRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=MAX_STRING_LEN)
    tx_hash: str = Field(min_length=1, max_length=120)

    @field_validator("reason")
    @classmethod
    def _reason(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Dispute reason cannot be empty.")
        return v

    @field_validator("tx_hash")
    @classmethod
    def _tx(cls, v: str) -> str:
        v = v.strip()
        if not TX_HASH_RE.match(v):
            raise ValueError("tx_hash must be a 64-char hex Stellar transaction hash.")
        return v


class ResolveDisputeRequest(BaseModel):
    outcome: str = Field(min_length=1, max_length=30)  # RefundBuyer | ReleaseSupplier | Split
    buyer_amount: str | None = None
    supplier_amount: str | None = None
    tx_hash: str = Field(min_length=1, max_length=120)

    @field_validator("outcome")
    @classmethod
    def _outcome(cls, v: str) -> str:
        if v not in ("RefundBuyer", "ReleaseSupplier", "Split"):
            raise ValueError("outcome must be RefundBuyer, ReleaseSupplier, or Split.")
        return v

    @field_validator("tx_hash")
    @classmethod
    def _tx(cls, v: str) -> str:
        v = v.strip()
        if not TX_HASH_RE.match(v):
            raise ValueError("tx_hash must be a 64-char hex Stellar transaction hash.")
        return v


class SyncRequest(BaseModel):
    tx_hash: str | None = Field(default=None, max_length=120)
