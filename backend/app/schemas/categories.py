"""Schemas for user-managed categories and salary transaction rules."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import BucketLiteral


class CategoryCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=64)
    bucket: BucketLiteral = "want"


class CategoryUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=64)
    bucket: BucketLiteral | None = None
    update_transactions: bool = True


class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    bucket: BucketLiteral
    is_default: bool
    created_at: datetime
    updated_at: datetime


class SalaryRuleCreateRequest(BaseModel):
    merchant_name: str = Field(..., min_length=2, max_length=255)
    reclassify_existing: bool = True


class SalaryRuleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    merchant_pattern: str
    display_name: str
    created_at: datetime


class SalaryRuleApplyResponse(BaseModel):
    rule: SalaryRuleRead
    reclassified_to_income: int
    reclassified_to_transfer: int
