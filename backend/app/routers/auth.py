from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import jwt

from app.database import get_db
from app.models import User, Wallet, LedgerAccount
from app.services.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)


router = APIRouter(prefix="/api/auth", tags=["Authentication"])
bearer_scheme = HTTPBearer(auto_error=False)


def validate_strong_password(value: str) -> str:
    if len(value) < 12:
        raise ValueError("Password must contain at least 12 characters.")

    if len(value) > 128:
        raise ValueError("Password must not exceed 128 characters.")

    if not any(char.isupper() for char in value):
        raise ValueError("Password must contain at least one uppercase letter.")

    if not any(char.islower() for char in value):
        raise ValueError("Password must contain at least one lowercase letter.")

    if not any(char.isdigit() for char in value):
        raise ValueError("Password must contain at least one number.")

    if not any(not char.isalnum() for char in value):
        raise ValueError("Password must contain at least one symbol.")

    return value


class RegisterRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    display_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=12, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()

        if "@" not in value or "." not in value.rsplit("@", 1)[-1]:
            raise ValueError("Enter a valid email address.")

        return value

    @field_validator("display_name")
    @classmethod
    def normalize_display_name(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Display name cannot be empty.")

        return value

    @field_validator("password")
    @classmethod
    def enforce_password_policy(cls, value: str) -> str:
        return validate_strong_password(value)


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    id: str
    email: str
    display_name: str


class AuthResponse(BaseModel):
    success: bool
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired access token.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized

    try:
        claims = decode_access_token(credentials.credentials)
        user_id = claims.get("sub")

        if not user_id:
            raise unauthorized

    except (jwt.InvalidTokenError, ValueError, RuntimeError):
        raise unauthorized

    user = db.get(User, user_id)

    if user is None or not user.is_active:
        raise unauthorized

    return user


@router.post("/register", response_model=AuthResponse, status_code=201)
def register_user(request: RegisterRequest, db: Session = Depends(get_db)):
    existing_user = db.scalar(
        select(User).where(User.email == request.email)
    )

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists.",
        )

    user = User(
        email=request.email,
        display_name=request.display_name,
        password_hash=hash_password(request.password),
        is_active=True,
    )

    try:
        db.add(user)
        db.flush()

        # Automatically create the user's simulated NGN wallet.
        # The wallet starts at zero and is not connected to a bank.
        naira_wallet = Wallet(
            owner_user_id=user.id,
            currency="NGN",
            network="internal",
            is_active=True,
        )
        db.add(naira_wallet)
        db.flush()

        naira_account = LedgerAccount(
            account_code=f"WALLET:{user.id}:NGN",
            owner_user_id=user.id,
            wallet_id=naira_wallet.id,
            currency="NGN",
            account_type="wallet",
            normal_balance="credit",
        )
        db.add(naira_account)

        # User, wallet and ledger account are saved atomically.
        db.commit()
        db.refresh(user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The account could not be created. The email may already be registered.",
        )

    token = create_access_token(user.id)

    return AuthResponse(
        success=True,
        access_token=token,
        user=UserResponse(
            id=user.id,
            email=user.email,
            display_name=user.display_name,
        ),
    )


@router.post("/login", response_model=AuthResponse)
def login_user(request: LoginRequest, db: Session = Depends(get_db)):
    email = request.email.strip().lower()

    user = db.scalar(
        select(User).where(User.email == email)
    )

    if (
        user is None
        or not user.is_active
        or not verify_password(request.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(user.id)

    return AuthResponse(
        success=True,
        access_token=token,
        user=UserResponse(
            id=user.id,
            email=user.email,
            display_name=user.display_name,
        ),
    )


@router.get("/me", response_model=UserResponse)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        display_name=current_user.display_name,
    )
