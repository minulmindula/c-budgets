"""Async background worker loop processing queued OCR jobs & retention purges."""

from __future__ import annotations

import asyncio
import json
import logging
import uuid

import redis.asyncio as aioredis
from sqlalchemy import select

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.models import Receipt, ReceiptLineItem
from app.db.session import AsyncSessionLocal
from app.services.ocr_pipeline import OCRPipelineService
from app.services.reconciliation import reconcile_receipt
from app.services.storage import get_storage_service
from app.workers.retention import purge_expired_receipt_images

logger = logging.getLogger("cbudgets.worker")
OCR_QUEUE_KEY = "cbudgets:queue:ocr"


async def process_ocr_job(receipt_id: uuid.UUID) -> None:
    storage = get_storage_service()
    ocr = OCRPipelineService()
    async with AsyncSessionLocal() as db:
        receipt = (
            await db.execute(select(Receipt).where(Receipt.id == receipt_id))
        ).scalar_one_or_none()
        if receipt is None:
            logger.warning("OCR job skipped: receipt %s not found.", receipt_id)
            return
        try:
            raw_bytes = storage.get_object_bytes(receipt.s3_key)
            parsed = await ocr.extract_receipt(
                raw_bytes=raw_bytes,
                content_type=receipt.content_type,
            )
            receipt.merchant = parsed.merchant
            receipt.receipt_date = parsed.receipt_date
            receipt.total = parsed.total
            receipt.status = "processed"
            for li in parsed.line_items:
                db.add(
                    ReceiptLineItem(
                        receipt_id=receipt.id,
                        description=li.description,
                        amount=li.amount,
                        category=li.category,
                        bucket=li.bucket,
                    )
                )
            await db.flush()
            await reconcile_receipt(db, receipt=receipt)
            await db.commit()
            logger.info("OCR job completed for receipt status=%s", receipt.status)
        except Exception as exc:
            receipt.status = "failed"
            await db.commit()
            logger.error("OCR job failed: %s", type(exc).__name__)


async def run_worker() -> None:
    settings = get_settings()
    configure_logging()
    storage = get_storage_service()
    logger.info("Starting C-Budgets async worker (region=%s).", settings.AWS_REGION)

    redis_client = aioredis.from_url(
        settings.REDIS_URL,
        decode_responses=True,
        socket_timeout=15,
        socket_connect_timeout=5,
    )
    last_retention_check = 0.0
    try:
        while True:
            item = await redis_client.blpop(OCR_QUEUE_KEY, timeout=5)
            if item is not None:
                _queue, raw_payload = item
                payload = json.loads(raw_payload)
                await process_ocr_job(uuid.UUID(payload["receipt_id"]))

            loop_time = asyncio.get_running_loop().time()
            if loop_time - last_retention_check >= 3600:
                last_retention_check = loop_time
                async with AsyncSessionLocal() as db:
                    await purge_expired_receipt_images(db, storage=storage)
    finally:
        await redis_client.aclose()


if __name__ == "__main__":
    asyncio.run(run_worker())
