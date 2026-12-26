"""Auth, user profile, and GDPR consent schemas."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class DevAuthorizeRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=320)
    code_challenge: str = Field(..., min_length=32, max_length=128)
    code_challenge_method: Literal["S256"] = "S256"


class DevAuthorizeResponse(BaseModel):
    code: str
    state: str | None = None


class DevTokenRequest(BaseModel):
    code: str
    code_verifier: str = Field(..., min_length=43, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int
    user_id: uuid.UUID
    email: str


class UserProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    created_at: datetime


class ConsentCreateRequest(BaseModel):
    consent_type: Literal["open_banking", "ocr_processing", "ai_insights", "marketing"]
    policy_version: str = Field(default="1.0", max_length=32)


class ConsentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    consent_type: str
    policy_version: str
    granted_at: datetime
    revoked_at: datetime | None
