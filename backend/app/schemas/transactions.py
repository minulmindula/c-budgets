"""Transaction ledger and self-learning categorization schemas."""

from __future__ import annotations

import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import BucketLiteral, MoneyStr
from app.schemas.uploads import ReceiptLineItemRead


class TransactionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    account_id: uuid.UUID
    merchant: str
    normalized_merchant: str
    amount: MoneyStr
    currency: str
    txn_date: date
    category: str
    bucket: BucketLiteral
    receipt_id: uuid.UUID | None = None
    source: str
    line_items: list[ReceiptLineItemRead] = Field(default_factory=list)


class PaginatedTransactions(BaseModel):
    items: list[TransactionRead]
    total: int
    page: int
    page_size: int


class TransactionPatchRequest(BaseModel):
    category: str = Field(..., min_length=1, max_length=64)
    bucket: BucketLiteral
    save_rule: bool = True
    apply_to_existing: bool = False
