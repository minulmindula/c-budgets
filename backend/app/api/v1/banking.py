"""Open Banking endpoints (TrueLayer UK/EU link, callback, webhooks, accounts)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.models import Account, User
from app.db.session import get_db
from app.schemas.banking import (
    AccountRead,
    BankingCallbackRequest,
    BankingCallbackResponse,
    LinkTokenRequest,
    LinkTokenResponse,
)
from app.services.banking import TrueLayerService

router = APIRouter()


def get_banking_service() -> TrueLayerService:
    return TrueLayerService()


@router.post("/banking/link-token", response_model=LinkTokenResponse, tags=["Open Banking"])
async def create_link_token(
    body: LinkTokenRequest,
    current_user: User = Depends(get_current_user),
    banking: TrueLayerService = Depends(get_banking_service),
) -> LinkTokenResponse:
    _ = current_user  # Ensures authenticated caller
    link_url, state, sandbox = banking.create_link_token(redirect_uri=body.redirect_uri)
    return LinkTokenResponse(
        provider=body.provider,
        link_url=link_url,
        state=state,
        expires_in=300,
        sandbox_mode=sandbox,
    )


@router.post("/banking/callback", response_model=BankingCallbackResponse, tags=["Open Banking"])
async def banking_callback(
    body: BankingCallbackRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    banking: TrueLayerService = Depends(get_banking_service),
) -> BankingCallbackResponse:
    connection, accounts_synced, txns_synced = await banking.exchange_and_sync(
        db,
        user_id=current_user.id,
        code=body.code,
        provider=body.provider,
    )
    return BankingCallbackResponse(
        connection_id=connection.id,
        provider=connection.provider,
        status=connection.status,
        accounts_synced=accounts_synced,
        transactions_synced=txns_synced,
        expires_at=connection.expires_at,
    )


@router.post("/banking/webhooks/truelayer", tags=["Open Banking"])
async def truelayer_webhook(
    request: Request,
    tl_signature: str | None = Header(default=None, alias="TL-Signature"),
    banking: TrueLayerService = Depends(get_banking_service),
) -> dict[str, str]:
    raw_body = await request.body()
    if not banking.verify_webhook_signature(raw_body, tl_signature):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid TrueLayer webhook signature.",
        )
    return {"status": "accepted"}


@router.get("/accounts", response_model=list[AccountRead], tags=["Open Banking"])
async def list_accounts(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[AccountRead]:
    rows = (
        await db.execute(
            select(Account)
            .where(Account.user_id == current_user.id)
            .order_by(Account.created_at.asc())
        )
    ).scalars().all()
    return [AccountRead.model_validate(a) for a in rows]
