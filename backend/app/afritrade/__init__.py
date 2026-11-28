"""AfriTrade — cross-border trade escrow (isolated AfriTechMind module).

AfriTrade builds on AfriTechMind. It does NOT duplicate authentication,
users, wallets, or ledger. Identity is `app.models.User`; auth is
`app.routers.auth.get_current_user`; persistence reuses `app.database.Base`
with additive AfriTrade-only tables created by `create_afritrade_tables`.

The Soroban escrow contract is the source of truth for escrow state. This
backend is a *verification + read-model* layer: it never holds Stellar secret
keys, never trusts frontend claims, and re-reads transaction results + contract
state on-chain before updating its records.

Public API (mounted, NOT by modifying protected AfriTechMind files):
    from app.afritrade.integrate import integrate_afritrade
    integrate_afritrade(app)   # adds /api/afritrade/* + creates own tables
"""

from app.afritrade.router import router  # noqa: F401
from app.afritrade.integrate import integrate_afritrade  # noqa: F401

__all__ = ["router", "integrate_afritrade"]
