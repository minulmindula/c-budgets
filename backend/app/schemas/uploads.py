"""Pre-signed upload, OCR extraction, and receipt line-item schemas."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import BucketLiteral, MoneyStr


class PresignUploadRequest(BaseModel):
    filename: str = Field(..., min_length=1, max_length=255)
    content_type: str = Field(..., min_length=3, max_length=128)
    size_bytes: int = Field(..., ge=1)
    document_kind: Literal["receipt", "statement"] = "receipt"


class PresignUploadResponse(BaseModel):
    upload_id: uuid.UUID
    s3_key: str
    upload_url: str
    method: str = "PUT"
    required_headers: dict[str, str]
    expires_in: int


class ReceiptLineItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    description: str
    amount: MoneyStr
    category: str
    bucket: BucketLiteral


class ReceiptRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    filename: str
    content_type: str
    document_kind: str
    merchant: str | None
    receipt_date: date | None
    total: MoneyStr | None
    status: str
    image_purged_at: datetime | None
    created_at: datetime
    line_items: list[ReceiptLineItemRead] = Field(default_factory=list)


class ProcessUploadRequest(BaseModel):
    # Optional inline text payload strictly for local dev/testing fallback when raw bytes
    # are tested without an OCR engine; ignored when Azure Doc Intelligence parses image bytes.
    inline_text: str | None = None
    run_sync: bool = True


class ProcessUploadResponse(BaseModel):
    upload_id: uuid.UUID
    status: str
    document_kind: str
    matched_transaction_id: uuid.UUID | None = None
    match_score: str | None = None
    transactions_imported: int = 0
    receipt: ReceiptRead | None = None
