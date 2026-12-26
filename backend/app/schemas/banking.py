"""Open Banking (TrueLayer UK/EU) API schemas."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import MoneyStr


class LinkTokenRequest(BaseModel):
    provider: str = Field(default="truelayer", max_length=64)
    redirect_uri: str | None = None


class LinkTokenResponse(BaseModel):
    provider: str
    link_url: str
    state: str
    expires_in: int
    sandbox_mode: bool


class BankingCallbackRequest(BaseModel):
    code: str = Field(..., min_length=3, max_length=1024)
    state: str = Field(..., min_length=1, max_length=255)
    provider: str = Field(default="truelayer", max_length=64)


class AccountRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    connection_id: uuid.UUID
    display_name: str
    account_type: str
    currency: str
    balance: MoneyStr
    credit_limit: MoneyStr | None = None


class BankingCallbackResponse(BaseModel):
    connection_id: uuid.UUID
    provider: str
    status: str
    accounts_synced: int
    transactions_synced: int
    expires_at: datetime | None
