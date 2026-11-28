"""AfriTrade constants. Stellar TESTNET ONLY. No real-money custody."""

NETWORK_NAME = "stellar-testnet"
STELLAR_TESTNET_PASSPHRASE = "Test SDF Network ; September 2015"
SOROBAN_TESTNET_RPC_URL = "https://soroban-testnet.stellar.org"
HORIZON_TESTNET_URL = "https://horizon-testnet.stellar.org"

# Native XLM asset contract on testnet (SAC). Overridable via env for demos.
DEFAULT_ASSET_CODE = "XLM"

# States mirrored from the on-chain contract (authoritative copy lives on-chain).
ORDER_STATUS_CREATED = "Created"
ORDER_STATUS_ACCEPTED = "Accepted"
ORDER_STATUS_FUNDED = "Funded"
ORDER_STATUS_DISPUTED = "Disputed"
ORDER_STATUS_RELEASED = "Released"
ORDER_STATUS_REFUNDED = "Refunded"
ORDER_STATUS_CANCELLED = "Cancelled"

MILESTONE_PENDING = "Pending"
MILESTONE_EVIDENCE_SUBMITTED = "EvidenceSubmitted"
MILESTONE_CONFIRMED = "Confirmed"
MILESTONE_RELEASED = "Released"
MILESTONE_DISPUTED = "Disputed"

# Off-chain read-model status for the AfriTradeOrder row (chain is source of truth).
APP_STATUS_CREATED = "created"            # draft; not yet linked on-chain
APP_STATUS_ONCHAIN_PENDING = "onchain_pending"
APP_STATUS_ACTIVE = "active"
APP_STATUS_DISPUTED = "disputed"
APP_STATUS_RELEASED = "released"
APP_STATUS_REFUNDED = "refunded"
APP_STATUS_CANCELLED = "cancelled"

MAX_MILESTONES = 25
MAX_STRING_LEN = 512

DISPUTE_OUTCOMES = ("RefundBuyer", "ReleaseSupplier", "Split")
