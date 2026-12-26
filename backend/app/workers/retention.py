"""GDPR raw receipt image retention job.

Purges raw receipt images from private S3/R2 after RECEIPT_RETENTION_DAYS while
preserving structured receipt_line_items for budget history and auditability.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import Receipt
from app.services.storage import S3StorageService

logger = logging.getLogger("cbudgets.retention")


async def purge_expired_receipt_images(
    db: AsyncSession,
    *,
    storage: S3StorageService,
    retention_days: int | None = None,
) -> int:
    days = retention_days if retention_days is not None else get_settings().RECEIPT_RETENTION_DAYS
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    result = await db.execute(
        select(Receipt).where(
            Receipt.image_purged_at.is_(None),
            Receipt.created_at < cutoff,
            Receipt.status.in_(["processed", "reconciled"]),
        )
    )
    expired = list(result.scalars().all())
    purged = 0
    for receipt in expired:
        storage.delete_object(receipt.s3_key)
        receipt.image_purged_at = datetime.now(timezone.utc)
        purged += 1

    if purged:
        await db.commit()
        logger.info("Purged %d expired raw receipt images (retention=%d days).", purged, days)
    return purged
