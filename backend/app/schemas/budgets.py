"""Budget target and progress schemas."""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.common import BucketLiteral, MoneyStr


class BudgetUpsertRequest(BaseModel):
    category: str = Field(..., min_length=1, max_length=64)
    bucket: BucketLiteral = "want"
    monthly_limit: Decimal = Field(..., gt=Decimal("0.00"))
    period_start: date | None = None


class BudgetProgressRead(BaseModel):
    id: uuid.UUID
    category: str
    bucket: BucketLiteral
    monthly_limit: MoneyStr
    spent: MoneyStr
    remaining: MoneyStr
    period_start: date
    burn_rate_percent: str
