"""UK/EU GDPR compliance services: Article 20 portability export & Article 17 erasure."""

from __future__ import annotations

import csv
import io
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import (
    Account,
    BankConnection,
    Budget,
    Category,
    CategoryRule,
    Consent,
    Receipt,
    SalaryRule,
    Transaction,
    User,
)
from app.services.banking import TrueLayerService
from app.services.storage import S3StorageService


async def export_user_data_json(db: AsyncSession, *, user: User) -> dict[str, Any]:
    """GDPR Article 20: portable JSON bundle (omits encrypted token secrets)."""
    consents = list(
        (await db.execute(select(Consent).where(Consent.user_id == user.id))).scalars().all()
    )
    connections = list(
        (await db.execute(select(BankConnection).where(BankConnection.user_id == user.id)))
        .scalars()
        .all()
    )
    accounts = list(
        (await db.execute(select(Account).where(Account.user_id == user.id))).scalars().all()
    )
    txns = list(
        (await db.execute(select(Transaction).where(Transaction.user_id == user.id)))
        .scalars()
        .all()
    )
    receipts = list(
        (
            await db.execute(
                select(Receipt)
                .options(selectinload(Receipt.line_items))
                .where(Receipt.user_id == user.id)
            )
        )
        .scalars()
        .all()
    )
    budgets = list(
        (await db.execute(select(Budget).where(Budget.user_id == user.id))).scalars().all()
    )
    rules = list(
        (await db.execute(select(CategoryRule).where(CategoryRule.user_id == user.id)))
        .scalars()
        .all()
    )
    categories = list(
        (await db.execute(select(Category).where(Category.user_id == user.id))).scalars().all()
    )
    salary_rules = list(
        (await db.execute(select(SalaryRule).where(SalaryRule.user_id == user.id))).scalars().all()
    )

    return {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "gdpr_article": "Article 20 - Right to Data Portability",
        "user": {
            "id": str(user.id),
            "email": user.email,
            "created_at": user.created_at.isoformat(),
        },
        "consents": [
            {
                "id": str(c.id),
                "consent_type": c.consent_type,
                "policy_version": c.policy_version,
                "granted_at": c.granted_at.isoformat(),
                "revoked_at": c.revoked_at.isoformat() if c.revoked_at else None,
            }
            for c in consents
        ],
        "bank_connections": [
            {
                "id": str(bc.id),
                "provider": bc.provider,
                "status": bc.status,
                "expires_at": bc.expires_at.isoformat() if bc.expires_at else None,
            }
            for bc in connections
        ],
        "accounts": [
            {
                "id": str(a.id),
                "display_name": a.display_name,
                "currency": a.currency,
                "account_type": a.account_type,
                "balance": f"{a.balance:.2f}",
                "credit_limit": f"{a.credit_limit:.2f}" if a.credit_limit is not None else None,
            }
            for a in accounts
        ],
        "transactions": [
            {
                "id": str(t.id),
                "account_id": str(t.account_id),
                "txn_date": t.txn_date.isoformat(),
                "merchant": t.merchant,
                "amount": f"{t.amount:.2f}",
                "currency": t.currency,
                "category": t.category,
                "bucket": t.bucket,
                "receipt_id": str(t.receipt_id) if t.receipt_id else None,
                "source": t.source,
            }
            for t in txns
        ],
        "receipts": [
            {
                "id": str(r.id),
                "filename": r.filename,
                "merchant": r.merchant,
                "receipt_date": r.receipt_date.isoformat() if r.receipt_date else None,
                "total": f"{r.total:.2f}" if r.total is not None else None,
                "status": r.status,
                "image_purged_at": r.image_purged_at.isoformat() if r.image_purged_at else None,
                "line_items": [
                    {
                        "description": li.description,
                        "amount": f"{li.amount:.2f}",
                        "category": li.category,
                        "bucket": li.bucket,
                    }
                    for li in r.line_items
                ],
            }
            for r in receipts
        ],
        "budgets": [
            {
                "category": b.category,
                "bucket": b.bucket,
                "monthly_limit": f"{b.monthly_limit:.2f}",
                "period_start": b.period_start.isoformat(),
            }
            for b in budgets
        ],
        "category_rules": [
            {
                "normalized_merchant": cr.normalized_merchant,
                "category": cr.category,
                "bucket": cr.bucket,
            }
            for cr in rules
        ],
        "categories": [
            {
                "name": cat.name,
                "bucket": cat.bucket,
                "is_default": cat.is_default,
            }
            for cat in categories
        ],
        "salary_rules": [
            {
                "display_name": sr.display_name,
                "merchant_pattern": sr.merchant_pattern,
            }
            for sr in salary_rules
        ],
    }


def export_transactions_csv(bundle: dict[str, Any]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(
        buf,
        fieldnames=["id", "txn_date", "merchant", "amount", "currency", "category", "bucket", "source"],
    )
    writer.writeheader()
    for tx in bundle.get("transactions", []):
        writer.writerow({k: tx[k] for k in writer.fieldnames})
    return buf.getvalue()


async def erase_user_data(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    storage: S3StorageService,
    banking: TrueLayerService,
) -> dict[str, int]:
    """GDPR Article 17: revoke bank tokens, purge S3 files, cascade delete DB rows."""
    revoked_connections = await banking.revoke_user_connections(db, user_id=user_id)

    receipt_rows = list(
        (await db.execute(select(Receipt).where(Receipt.user_id == user_id))).scalars().all()
    )
    purged_files = 0
    for receipt in receipt_rows:
        if receipt.image_purged_at is None:
            storage.delete_object(receipt.s3_key)
            purged_files += 1

    await db.execute(delete(User).where(User.id == user_id))
    await db.commit()
    return {
        "revoked_connections": revoked_connections,
        "purged_storage_objects": purged_files,
        "deleted_user": 1,
    }
