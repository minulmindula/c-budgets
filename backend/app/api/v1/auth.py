"""Gated local-dev OAuth2 + PKCE issuer and GDPR consent audit trail endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.security import (
    exchange_dev_pkce_code,
    get_current_user,
    issue_dev_pkce_code,
)
from app.db.models import Consent, User
from app.db.session import get_db
from app.schemas.auth import (
    ConsentCreateRequest,
    ConsentRead,
    DevAuthorizeRequest,
    DevAuthorizeResponse,
    DevTokenRequest,
    TokenResponse,
)

router = APIRouter()


@router.post("/auth/dev/pkce/authorize", response_model=DevAuthorizeResponse, tags=["Auth (Dev)"])
async def dev_pkce_authorize(
    body: DevAuthorizeRequest,
    settings: Settings = Depends(get_settings),
) -> DevAuthorizeResponse:
    if not settings.is_dev_or_test:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dev OAuth issuer is disabled outside development/testing.",
        )
    code = issue_dev_pkce_code(
        email=body.email,
        code_challenge=body.code_challenge,
        code_challenge_method=body.code_challenge_method,
    )
    return DevAuthorizeResponse(code=code)


@router.post("/auth/dev/pkce/token", response_model=TokenResponse, tags=["Auth (Dev)"])
async def dev_pkce_token(
    body: DevTokenRequest,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    if not settings.is_dev_or_test:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dev OAuth issuer is disabled outside development/testing.",
        )
    access_token, refresh_token, sub, email = exchange_dev_pkce_code(
        code=body.code,
        code_verifier=body.code_verifier,
        settings=settings,
    )
    result = await db.execute(select(User).where(User.auth_provider_id == sub))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(auth_provider_id=sub, email=email)
        db.add(user)
        await db.commit()
        await db.refresh(user)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_TTL_MINUTES * 60,
        user_id=user.id,
        email=user.email,
    )


@router.get("/consents", response_model=list[ConsentRead], tags=["GDPR & Users"])
async def list_consents(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ConsentRead]:
    rows = (
        await db.execute(
            select(Consent)
            .where(Consent.user_id == current_user.id)
            .order_by(Consent.granted_at.desc())
        )
    ).scalars().all()
    return [ConsentRead.model_validate(r) for r in rows]


@router.post(
    "/consents",
    response_model=ConsentRead,
    status_code=status.HTTP_201_CREATED,
    tags=["GDPR & Users"],
)
async def grant_consent(
    body: ConsentCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ConsentRead:
    consent = Consent(
        user_id=current_user.id,
        consent_type=body.consent_type,
        policy_version=body.policy_version,
        granted_at=datetime.now(timezone.utc),
    )
    db.add(consent)
    await db.commit()
    await db.refresh(consent)
    return ConsentRead.model_validate(consent)
