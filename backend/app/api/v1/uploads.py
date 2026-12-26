"""Pre-signed upload URL generation, OCR extraction, CSV import & auto-reconciliation."""

from __future__ import annotations

import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import Settings, get_settings
from app.core.security import get_current_user
from app.db.models import (
    Account,
    BankConnection,
    Receipt,
    ReceiptLineItem,
    Transaction,
    User,
)
from app.db.session import get_db
from app.schemas.uploads import (
    PresignUploadRequest,
    PresignUploadResponse,
    ProcessUploadRequest,
    ProcessUploadResponse,
    ReceiptLineItemRead,
    ReceiptRead,
)
from app.services.categorization import resolve_category
from app.services.ocr_pipeline import OCRPipelineService
from app.services.reconciliation import reconcile_receipt
from app.services.storage import S3StorageService, get_storage_service

router = APIRouter()


def _to_receipt_read(receipt: Receipt) -> ReceiptRead:
    return ReceiptRead(
        id=receipt.id,
        filename=receipt.filename,
        content_type=receipt.content_type,
        document_kind=receipt.document_kind,
        merchant=receipt.merchant,
        receipt_date=receipt.receipt_date,
        total=receipt.total,
        status=receipt.status,
        image_purged_at=receipt.image_purged_at,
        created_at=receipt.created_at,
        line_items=[ReceiptLineItemRead.model_validate(li) for li in receipt.line_items],
    )


@router.post("/uploads/presign", response_model=PresignUploadResponse, tags=["Uploads & OCR"])
async def presign_upload(
    body: PresignUploadRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    storage: S3StorageService = Depends(get_storage_service),
) -> PresignUploadResponse:
    storage.validate_upload_request(
        document_kind=body.document_kind,
        content_type=body.content_type,
        size_bytes=body.size_bytes,
    )
    upload_id = uuid.uuid4()
    s3_key = storage.build_user_key(current_user.id, upload_id, body.filename)
    upload_url, required_headers = storage.generate_presigned_put(
        s3_key=s3_key,
        content_type=body.content_type,
        ttl_seconds=settings.PRESIGN_TTL_SECONDS,
        upload_id=upload_id,
    )

    receipt = Receipt(
        id=upload_id,
        user_id=current_user.id,
        s3_key=s3_key,
        filename=body.filename,
        content_type=body.content_type,
        document_kind=body.document_kind,
        status="pending_upload",
    )
    db.add(receipt)
    await db.commit()

    return PresignUploadResponse(
        upload_id=upload_id,
        s3_key=s3_key,
        upload_url=upload_url,
        method="PUT",
        required_headers=required_headers,
        expires_in=settings.PRESIGN_TTL_SECONDS,
    )


@router.put("/uploads/local-sink/{upload_id}", tags=["Uploads & OCR"])
async def local_dev_upload_sink(
    upload_id: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    storage: S3StorageService = Depends(get_storage_service),
) -> dict[str, str]:
    """Dev/test local PUT target simulating direct S3 upload when MinIO is offline."""
    if not settings.is_dev_or_test:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found.")
    receipt = (
        await db.execute(select(Receipt).where(Receipt.id == upload_id))
    ).scalar_one_or_none()
    if receipt is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Upload not found.")
    data = await request.body()
    if len(data) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail="Too large.")
    storage.put_object_bytes(receipt.s3_key, data, receipt.content_type)
    receipt.status = "uploaded"
    await db.commit()
    return {"status": "uploaded", "upload_id": str(upload_id)}


@router.post("/uploads/{upload_id}/process", response_model=ProcessUploadResponse, tags=["Uploads & OCR"])
async def process_upload(
    upload_id: uuid.UUID,
    body: ProcessUploadRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    storage: S3StorageService = Depends(get_storage_service),
) -> ProcessUploadResponse:
    req = body or ProcessUploadRequest()
    receipt = (
        await db.execute(
            select(Receipt)
            .options(selectinload(Receipt.line_items))
            .where(Receipt.id == upload_id, Receipt.user_id == current_user.id)
        )
    ).scalar_one_or_none()
    if receipt is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Upload not found.")

    raw_bytes = b""
    if not req.inline_text:
        raw_bytes = storage.get_object_bytes(receipt.s3_key)

    ocr = OCRPipelineService()
    if receipt.document_kind == "statement":
        imported = await _import_statement_rows(
            db,
            user_id=current_user.id,
            rows=ocr.parse_statement_csv(raw_bytes, inline_text=req.inline_text),
        )
        receipt.status = "processed"
        await db.commit()
        return ProcessUploadResponse(
            upload_id=receipt.id,
            status=receipt.status,
            document_kind=receipt.document_kind,
            transactions_imported=imported,
            receipt=_to_receipt_read(receipt),
        )

    parsed = await ocr.extract_receipt(
        raw_bytes=raw_bytes,
        content_type=receipt.content_type,
        inline_text=req.inline_text,
    )
    receipt.merchant = parsed.merchant
    receipt.receipt_date = parsed.receipt_date
    receipt.total = parsed.total
    receipt.status = "processed"

    # Replace line items idempotently if re-processed
    for existing in list(receipt.line_items):
        await db.delete(existing)
    await db.flush()

    new_items: list[ReceiptLineItem] = []
    for li in parsed.line_items:
        item = ReceiptLineItem(
            receipt_id=receipt.id,
            description=li.description,
            amount=li.amount,
            category=li.category,
            bucket=li.bucket,
        )
        db.add(item)
        new_items.append(item)
    await db.flush()

    match = await reconcile_receipt(db, receipt=receipt)
    await db.commit()

    refreshed = (
        await db.execute(
            select(Receipt)
            .options(selectinload(Receipt.line_items))
            .where(Receipt.id == receipt.id, Receipt.user_id == current_user.id)
            .execution_options(populate_existing=True)
        )
    ).scalar_one()

    return ProcessUploadResponse(
        upload_id=refreshed.id,
        status=refreshed.status,
        document_kind=refreshed.document_kind,
        matched_transaction_id=match.transaction_id if match else None,
        match_score=f"{match.score:.2f}" if match else None,
        receipt=_to_receipt_read(refreshed),
    )


async def _import_statement_rows(db: AsyncSession, *, user_id: uuid.UUID, rows) -> int:
    if not rows:
        return 0
    account = (
        await db.execute(select(Account).where(Account.user_id == user_id).limit(1))
    ).scalar_one_or_none()
    if account is None:
        conn = BankConnection(
            user_id=user_id,
            provider="statement_import",
            encrypted_tokens="v1:manual:import:none",
            status="active",
        )
        db.add(conn)
        await db.flush()
        account = Account(
            connection_id=conn.id,
            user_id=user_id,
            display_name="Imported Statement Account",
            account_type="TRANSACTION",
            currency=rows[0].currency,
            balance=Decimal("0.00"),
        )
        db.add(account)
        await db.flush()

    count = 0
    for row in rows:
        norm, cat, bucket = await resolve_category(db, user_id=user_id, merchant=row.merchant)
        # Skip exact duplicate statement row already imported for same user/date/amount/merchant
        dup = (
            await db.execute(
                select(Transaction.id).where(
                    Transaction.user_id == user_id,
                    Transaction.txn_date == row.txn_date,
                    Transaction.amount == row.amount,
                    Transaction.normalized_merchant == norm,
                )
            )
        ).first()
        if dup is not None:
            continue
        db.add(
            Transaction(
                account_id=account.id,
                user_id=user_id,
                merchant=row.merchant,
                normalized_merchant=norm,
                amount=row.amount,
                currency=row.currency,
                txn_date=row.txn_date,
                category=cat,
                bucket=bucket,
                source="statement_csv",
                raw_metadata={"imported": True},
            )
        )
        count += 1
    return count


@router.get("/uploads", response_model=list[ReceiptRead], tags=["Uploads & OCR"])
async def list_uploads(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ReceiptRead]:
    rows = (
        await db.execute(
            select(Receipt)
            .options(selectinload(Receipt.line_items))
            .where(Receipt.user_id == current_user.id)
            .order_by(Receipt.created_at.desc())
        )
    ).scalars().all()
    return [_to_receipt_read(r) for r in rows]
