
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os

from app.routers.ai import router as ai_router
from app.routers.auth import router as auth_router
from app.routers.wallet import router as wallet_router
from app.routers.merchant import router as merchant_router
from app.routers.finance import router as finance_router
from app.routers.stellar import router as stellar_router


app = FastAPI(
    title="AfriTechMind API",
    description="Offline-first digital companion and wallet backend.",
    version="0.4.0",
)

LOCAL_ORIGINS = [
    "http://127.0.0.1:8080",
    "http://localhost:8080",
    "http://127.0.0.1:5500",
    "http://localhost:5500",
]
RENDER_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv("FRONTEND_ORIGINS", "").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=LOCAL_ORIGINS + RENDER_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "application": "AfriTechMind",
        "status": "online",
        "message": "AfriTechMind backend is running.",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


app.include_router(ai_router)
app.include_router(auth_router)
app.include_router(wallet_router)
app.include_router(merchant_router)
app.include_router(finance_router)
app.include_router(stellar_router)


from app.routers.financial_ai import router as financial_ai_router
app.include_router(financial_ai_router)
from app.routers.tribunal import router as tribunal_router
app.include_router(tribunal_router)
