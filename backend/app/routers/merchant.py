from datetime import datetime, timezone
import os
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Business, BusinessMembership, MerchantApplication
from app.models import User
from app.routers.auth import get_current_user


router = APIRouter(prefix="/api/merchant", tags=["Merchant Workspace"])


class MerchantApplicationCreate(BaseModel):
    business_name: str = Field(min_length=2, max_length=160)
    legal_name: str | None = Field(default=None, max_length=200)
    country_code: str = Field(min_length=2, max_length=2)
    business_type: str = Field(min_length=2, max_length=60)
    registration_number: str | None = Field(default=None, max_length=100)
    website: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None, max_length=1000)

    @field_validator("business_name", "business_type", mode="before")
    @classmethod
    def clean_required_text(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator(
        "legal_name", "registration_number", "website", "description",
        mode="before"
    )
    @classmethod
    def clean_optional_text(cls, value: Any) -> Any:
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None
        return value

    @field_validator("country_code", mode="before")
    @classmethod
    def normalize_country_code(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip().upper()
        return value


def application_payload(application: MerchantApplication) -> dict:
    return {
        "id": application.id,
        "business_name": application.business_name,
        "legal_name": application.legal_name,
        "country_code": application.country_code,
        "business_type": application.business_type,
        "registration_number": application.registration_number,
        "website": application.website,
        "description": application.description,
        "status": application.status,
        "review_notes": application.review_notes,
        "created_at": (
            application.created_at.isoformat()
            if application.created_at else None
        ),
        "reviewed_at": (
            application.reviewed_at.isoformat()
            if application.reviewed_at else None
        ),
    }


@router.post(
    "/applications",
    status_code=status.HTTP_201_CREATED,
)
def submit_merchant_application(
    payload: MerchantApplicationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if len(payload.country_code) != 2 or not payload.country_code.isalpha():
        raise HTTPException(
            status_code=422,
            detail="Country code must contain exactly two letters.",
        )

    existing = (
        db.query(MerchantApplication)
        .filter(
            MerchantApplication.applicant_user_id == current_user.id,
            MerchantApplication.status == "pending",
        )
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="You already have a pending merchant application.",
        )

    application = MerchantApplication(
        applicant_user_id=current_user.id,
        business_name=payload.business_name,
        legal_name=payload.legal_name,
        country_code=payload.country_code,
        business_type=payload.business_type,
        registration_number=payload.registration_number,
        website=payload.website,
        description=payload.description,
        status="pending",
    )

    db.add(application)
    db.commit()
    db.refresh(application)

    return {
        "message": "Merchant application submitted for review.",
        "application": application_payload(application),
    }


@router.get("/applications/me")
def get_my_merchant_applications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    applications = (
        db.query(MerchantApplication)
        .filter(
            MerchantApplication.applicant_user_id == current_user.id
        )
        .order_by(MerchantApplication.created_at.desc())
        .all()
    )

    return {
        "applications": [
            application_payload(item) for item in applications
        ]
    }



class MerchantReviewRequest(BaseModel):
    decision: str = Field(pattern="^(approved|rejected)$")
    review_notes: str | None = Field(default=None, max_length=1000)


def require_merchant_reviewer(current_user: User) -> None:
    allowed_emails = {
        item.strip().lower()
        for item in os.getenv("MERCHANT_REVIEWER_EMAILS", "").split(",")
        if item.strip()
    }

    if not allowed_emails or current_user.email.lower() not in allowed_emails:
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to review merchant applications.",
        )


@router.get("/applications/pending")
def list_pending_merchant_applications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_merchant_reviewer(current_user)

    applications = (
        db.query(MerchantApplication)
        .filter(MerchantApplication.status == "pending")
        .order_by(MerchantApplication.created_at.asc())
        .all()
    )

    return {
        "applications": [
            {
                **application_payload(item),
                "applicant_user_id": item.applicant_user_id,
            }
            for item in applications
        ]
    }


@router.post("/applications/{application_id}/review")
def review_merchant_application(
    application_id: str,
    payload: MerchantReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_merchant_reviewer(current_user)

    application = (
        db.query(MerchantApplication)
        .filter(MerchantApplication.id == application_id)
        .with_for_update()
        .first()
    )

    if application is None:
        raise HTTPException(status_code=404, detail="Application not found.")

    if application.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="Only pending applications can be reviewed.",
        )

    if application.applicant_user_id == current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot review your own merchant application.",
        )

    now = datetime.now(timezone.utc)

    try:
        if payload.decision == "approved":
            existing_business = (
                db.query(Business)
                .filter(
                    Business.owner_user_id == application.applicant_user_id,
                    Business.name == application.business_name,
                    Business.country_code == application.country_code,
                )
                .first()
            )

            if existing_business:
                raise HTTPException(
                    status_code=409,
                    detail="This applicant already owns a matching business.",
                )

            business = Business(
                owner_user_id=application.applicant_user_id,
                name=application.business_name,
                legal_name=application.legal_name,
                country_code=application.country_code,
                business_type=application.business_type,
                verification_status="unverified",
                status="active",
            )
            db.add(business)
            db.flush()

            membership = BusinessMembership(
                business_id=business.id,
                user_id=application.applicant_user_id,
                role="owner",
                status="active",
                invited_by_user_id=current_user.id,
                joined_at=now,
            )
            db.add(membership)

        application.status = payload.decision
        application.reviewed_by_user_id = current_user.id
        application.review_notes = payload.review_notes
        application.reviewed_at = now

        db.commit()
        db.refresh(application)

        return {
            "message": f"Merchant application {payload.decision}.",
            "application": application_payload(application),
        }

    except Exception:
        db.rollback()
        raise


@router.get("/workspaces")
def list_my_workspaces(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    workspaces = [
        {
            "type": "personal",
            "id": None,
            "name": "Personal Workspace",
            "role": "owner",
            "status": "active",
            "verification_status": None,
        }
    ]

    businesses_by_id = {}

    owned_businesses = (
        db.query(Business)
        .filter(
            Business.owner_user_id == current_user.id,
            Business.status == "active",
        )
        .all()
    )

    for business in owned_businesses:
        businesses_by_id[business.id] = {
            "type": "merchant",
            "id": business.id,
            "name": business.name,
            "role": "owner",
            "status": business.status,
            "verification_status": business.verification_status,
        }

    memberships = (
        db.query(BusinessMembership, Business)
        .join(
            Business,
            Business.id == BusinessMembership.business_id,
        )
        .filter(
            BusinessMembership.user_id == current_user.id,
            BusinessMembership.status == "active",
            Business.status == "active",
        )
        .all()
    )

    for membership, business in memberships:
        if business.id not in businesses_by_id:
            businesses_by_id[business.id] = {
                "type": "merchant",
                "id": business.id,
                "name": business.name,
                "role": membership.role,
                "status": business.status,
                "verification_status": business.verification_status,
            }

    workspaces.extend(businesses_by_id.values())

    return {
        "current_workspace": "personal",
        "workspaces": workspaces,
    }
