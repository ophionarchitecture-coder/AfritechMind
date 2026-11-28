"""AfriTrade integration helper.

AfriTrade is isolated. To mount it on AfriTechMind WITHOUT modifying any
protected file (main.py, entities.py, database.py, auth.py, wallet.py,
migrations/), call this once at startup, e.g. in your own runner:

    from app.main import app                 # existing AfriTechMind app
    from app.afritrade.integrate import integrate_afritrade
    integrate_afritrade(app)

The minimal protected-file change (documented, NOT applied here) would be two
lines in `backend/app/main.py`, but it is intentionally left to a human because
`backend/app/main.py` is on the "do not independently modify" list.
"""

from __future__ import annotations

from fastapi import FastAPI

from app.database import engine
from app.afritrade.models import create_afritrade_tables
from app.afritrade.router import router as afritrade_router


def integrate_afritrade(app: FastAPI, *, create_tables: bool = True) -> FastAPI:
    """Additive only: include AfriTrade router + create AfriTrade-only tables."""
    if create_tables:
        create_afritrade_tables(engine)
    app.include_router(afritrade_router)
    return app
