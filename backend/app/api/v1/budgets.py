"""Budget CRUD & line-item-aware progress endpoints."""

from __future__ import annotations

import calendar
from collections import defaultdict
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.models import Budget, User
from app.db.session import get_db
from app.schemas.budgets import BudgetProgressRead, BudgetUpsertRequest
from app.services.insights import (
    load_user_transactions_with_receipts,
    split_spend_entries,
)

router = APIRouter()


def _month_bounds(period_start: date) -> tuple[date, date]:
    start = period_start.replace(day=1)
    last_day = calendar.monthrange(start.year, start.month)[1]
    return start, start.replace(day=last_day)


@router.get("/budgets", response_model=list[BudgetProgressRead], tags=["Budgets"])
async def list_budgets(
    period_start: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[BudgetProgressRead]:
    start, end = _month_bounds(period_start or date.today())
    budgets = (
        await db.execute(
            select(Budget)
            .where(Budget.user_id == current_user.id, Budget.period_start == start)
            .order_by(Budget.category.asc())
        )
    ).scalars().all()

    month_txns = await load_user_transactions_with_receipts(
        db, user_id=current_user.id, start_date=start, end_date=end
    )
    spent_by_cat: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    for cat, _bucket, amt, _tid, _dt in split_spend_entries(month_txns):
        spent_by_cat[cat] += amt

    out: list[BudgetProgressRead] = []
    for b in budgets:
        spent = spent_by_cat[b.category].quantize(Decimal("0.01"))
        remaining = (b.monthly_limit - spent).quantize(Decimal("0.01"))
        pct = ((spent / b.monthly_limit) * Decimal("100")).quantize(Decimal("0.1"))
        out.append(
            BudgetProgressRead(
                id=b.id,
                category=b.category,
                bucket=b.bucket,  # type: ignore[arg-type]
                monthly_limit=b.monthly_limit,
                spent=spent,
                remaining=remaining,
                period_start=b.period_start,
                burn_rate_percent=f"{pct}",
            )
        )
    return out


@router.post("/budgets", response_model=BudgetProgressRead, tags=["Budgets"])
async def upsert_budget(
    body: BudgetUpsertRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> BudgetProgressRead:
    start, end = _month_bounds(body.period_start or date.today())
    budget = (
        await db.execute(
            select(Budget).where(
                Budget.user_id == current_user.id,
                Budget.category == body.category,
                Budget.period_start == start,
            )
        )
    ).scalar_one_or_none()
    limit = body.monthly_limit.quantize(Decimal("0.01"))
    if budget is None:
        budget = Budget(
            user_id=current_user.id,
            category=body.category,
            bucket=body.bucket,
            monthly_limit=limit,
            period_start=start,
        )
        db.add(budget)
    else:
        budget.monthly_limit = limit
        budget.bucket = body.bucket
    await db.commit()
    await db.refresh(budget)

    month_txns = await load_user_transactions_with_receipts(
        db, user_id=current_user.id, start_date=start, end_date=end
    )
    spent = sum(
        (amt for cat, _b, amt, _tid, _dt in split_spend_entries(month_txns) if cat == budget.category),
        start=Decimal("0.00"),
    ).quantize(Decimal("0.01"))
    remaining = (budget.monthly_limit - spent).quantize(Decimal("0.01"))
    pct = ((spent / budget.monthly_limit) * Decimal("100")).quantize(Decimal("0.1"))
    return BudgetProgressRead(
        id=budget.id,
        category=budget.category,
        bucket=budget.bucket,  # type: ignore[arg-type]
        monthly_limit=budget.monthly_limit,
        spent=spent,
        remaining=remaining,
        period_start=budget.period_start,
        burn_rate_percent=f"{pct}",
    )
