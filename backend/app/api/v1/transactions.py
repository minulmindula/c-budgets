"""Paginated transaction ledger and self-learning categorization override endpoints."""

from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import get_current_user
from app.db.models import Receipt, Transaction, User
from app.db.session import get_db
from app.schemas.transactions import (
    PaginatedTransactions,
    TransactionPatchRequest,
    TransactionRead,
)
from app.schemas.uploads import ReceiptLineItemRead
from app.services.categorization import upsert_category_rule

router = APIRouter()


def _serialize_txn(txn: Transaction) -> TransactionRead:
    line_items = (
        [ReceiptLineItemRead.model_validate(li) for li in txn.receipt.line_items]
        if txn.receipt is not None
        else []
    )
    return TransactionRead(
        id=txn.id,
        account_id=txn.account_id,
        merchant=txn.merchant,
        normalized_merchant=txn.normalized_merchant,
        amount=txn.amount,
        currency=txn.currency,
        txn_date=txn.txn_date,
        category=txn.category,
        bucket=txn.bucket,  # type: ignore[arg-type]
        receipt_id=txn.receipt_id,
        source=txn.source,
        line_items=line_items,
    )


@router.get("/transactions", response_model=PaginatedTransactions, tags=["Transactions"])
async def list_transactions(
    category: str | None = Query(default=None),
    bucket: str | None = Query(default=None, pattern="^(need|want|save)$"),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaginatedTransactions:
    filters = [Transaction.user_id == current_user.id]
    if category:
        filters.append(Transaction.category == category)
    if bucket:
        filters.append(Transaction.bucket == bucket)
    if start_date:
        filters.append(Transaction.txn_date >= start_date)
    if end_date:
        filters.append(Transaction.txn_date <= end_date)

    total = int(
        (await db.execute(select(func.count(Transaction.id)).where(*filters))).scalar_one()
    )
    rows = (
        await db.execute(
            select(Transaction)
            .options(selectinload(Transaction.receipt).selectinload(Receipt.line_items))
            .where(*filters)
            .order_by(Transaction.txn_date.desc(), Transaction.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()

    return PaginatedTransactions(
        items=[_serialize_txn(t) for t in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.patch("/transactions/{transaction_id}", response_model=TransactionRead, tags=["Transactions"])
async def update_transaction_category(
    transaction_id: uuid.UUID,
    body: TransactionPatchRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TransactionRead:
    # Tenant-isolated lookup: User A receives 404 for User B's transaction
    txn = (
        await db.execute(
            select(Transaction)
            .options(selectinload(Transaction.receipt).selectinload(Receipt.line_items))
            .where(Transaction.id == transaction_id, Transaction.user_id == current_user.id)
        )
    ).scalar_one_or_none()
    if txn is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found.")

    txn.category = body.category
    txn.bucket = body.bucket

    if body.save_rule:
        await upsert_category_rule(
            db,
            user_id=current_user.id,
            normalized_merchant=txn.normalized_merchant,
            category=body.category,
            bucket=body.bucket,
        )

    if body.apply_to_existing:
        siblings = (
            await db.execute(
                select(Transaction).where(
                    Transaction.user_id == current_user.id,
                    Transaction.normalized_merchant == txn.normalized_merchant,
                    Transaction.id != txn.id,
                )
            )
        ).scalars().all()
        for sibling in siblings:
            sibling.category = body.category
            sibling.bucket = body.bucket

    await db.commit()
    await db.refresh(txn)
    return _serialize_txn(txn)
