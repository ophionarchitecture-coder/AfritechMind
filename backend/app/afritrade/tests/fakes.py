"""In-memory fakes for testing AfriTrade WITHOUT network or secret keys.

`FakeVerifier` implements the `EscrowVerifier` protocol. `honest()` produces a
verifier whose on-chain state matches a created order; `lying()` produces one
that would report funds moved when they did not — tests prove backend fails
closed against such a verifier (it must re-read + cross-check, not trust claims).
"""

from __future__ import annotations

from app.afritrade.stellar import (
    OnChainMilestone,
    OnChainOrder,
    TransactionVerification,
    VerificationError,
)

FAKE_TX = "a" * 64
BUYER_PK = "GBJGNJYHWUCQAENHMQJCXYFIJ265GN5C7JLJMPZWDXJZDMST2MJJCFZD"
SUPPLIER_PK = "GD3HPTKNTGAZYYPH4VNTPOHWQKIKXGPDHJWSPHZFUFLWCIFN4HDFEPUB"
ARBITER_PK = "GD3HUWWRTDFEGYSULDV7QHIKZZ26BCCABLS4NQG7GHCGGDJU2Y56KZBS"
CONTRACT_ID = "C" + "A" * 55
ASSET = "C" + "B" * 55


def make_order(**over) -> OnChainOrder:
    base = dict(
        id=0,
        buyer=BUYER_PK,
        supplier=SUPPLIER_PK,
        arbiter=ARBITER_PK,
        asset=ASSET,
        total_amount=1000,
        funded_amount=0,
        released_amount=0,
        refunded_amount=0,
        status="Created",
        milestones=[
            OnChainMilestone(0, "Ship goods", 400, "Pending", None, False),
            OnChainMilestone(1, "Deliver to buyer", 600, "Pending", None, False),
        ],
        dispute_reason=None,
    )
    base.update(over)
    return OnChainOrder(**base)


class FakeVerifier:
    network = "stellar-testnet"

    def __init__(self, order: OnChainOrder | None = None, *, good_tx: bool = True):
        self.order = order or make_order()
        self.good_tx = good_tx
        self.verified_txs: list[str] = []

    def verify_transaction(self, tx_hash: str) -> TransactionVerification:
        if not self.good_tx:
            raise VerificationError("simulated failed transaction")
        self.verified_txs.append(tx_hash)
        return TransactionVerification(tx_hash=tx_hash, successful=True, network="stellar-testnet")

    def get_order(self, contract_id: str, onchain_order_id: int) -> OnChainOrder:
        if contract_id != CONTRACT_ID:
            raise VerificationError("unknown contract")
        return self.order

    def get_milestone(self, contract_id: str, onchain_order_id: int, milestone_id: int) -> OnChainMilestone:
        for m in self.order.milestones:
            if m.id == milestone_id:
                return m
        raise VerificationError("milestone not found")

    def escrowed(self, contract_id: str, onchain_order_id: int) -> int:
        return self.order.escrowed
