"""Real-time deterministic alerts & PII-redacted citation-backed AI saving tips."""

from __future__ import annotations

import calendar
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.models import User
from app.db.session import get_db
from app.schemas.insights import InsightsBundle
from app.services.ai_coach import AICoachService
from app.services.credit_score import compute_credit_health_and_tips
from app.services.insights import (
    compute_anomalies,
    compute_bucket_split,
    compute_category_breakdown,
    compute_monthly_summary,
    compute_pace_alerts,
    compute_safe_to_save,
    detect_recurring_charges_sql,
    load_user_transactions_with_receipts,
)

router = APIRouter()


def _resolve_period(month: str | None, as_of: date | None) -> tuple[date, date, date, str]:
    """Return (month_start, month_end, effective_as_of, 'YYYY-MM')."""
    now = date.today()
    if month:
        year_s, mon_s = month.split("-")
        year, mon = int(year_s), int(mon_s)
        month_start = date(year, mon, 1)
        last_day = calendar.monthrange(year, mon)[1]
        month_end = date(year, mon, last_day)
        effective_as_of = now if (now.year == year and now.month == mon) else month_end
        return month_start, month_end, effective_as_of, f"{year:04d}-{mon:02d}"

    effective_as_of = as_of or now
    month_start = effective_as_of.replace(day=1)
    last_day = calendar.monthrange(effective_as_of.year, effective_as_of.month)[1]
    month_end = effective_as_of.replace(day=last_day)
    return month_start, month_end, effective_as_of, f"{month_start.year:04d}-{month_start.month:02d}"


@router.get("/insights/saving-tips", response_model=InsightsBundle, tags=["AI Insights"])
async def get_saving_tips(
    month: str | None = Query(default=None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    as_of: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InsightsBundle:
    month_start, month_end, effective_as_of, period_month = _resolve_period(month, as_of)
    lookback_start = month_start - timedelta(days=110)

    recent_txns = await load_user_transactions_with_receipts(
        db,
        user_id=current_user.id,
        start_date=lookback_start,
        end_date=month_end,
    )
    month_txns = [t for t in recent_txns if month_start <= t.txn_date <= month_end]

    monthly_summary = compute_monthly_summary(period_month=period_month, month_txns=month_txns)
    category_breakdown = compute_category_breakdown(month_txns)
    bucket_split = compute_bucket_split(month_txns)
    recurring = await detect_recurring_charges_sql(db, user_id=current_user.id)
    pace_alerts = await compute_pace_alerts(
        db, user_id=current_user.id, as_of=effective_as_of, month_txns=month_txns
    )
    anomalies = compute_anomalies(as_of=effective_as_of, recent_txns=recent_txns)
    safe_to_save = await compute_safe_to_save(
        db, user_id=current_user.id, as_of=effective_as_of, recurring_charges=recurring
    )
    credit_health, credit_tips = await compute_credit_health_and_tips(
        db, user_id=current_user.id, recent_txns=recent_txns
    )

    coach = AICoachService()
    tips = await coach.generate_tips(
        bucket_split=bucket_split,
        pace_alerts=pace_alerts,
        anomalies=anomalies,
        recurring_charges=recurring,
        safe_to_save=safe_to_save,
    )

    return InsightsBundle(
        as_of=effective_as_of,
        period_month=period_month,
        pii_redacted=True,
        monthly_summary=monthly_summary,
        category_breakdown=category_breakdown,
        credit_health=credit_health,
        credit_tips=credit_tips,
        safe_to_save=safe_to_save,
        bucket_split=bucket_split,
        pace_alerts=pace_alerts,
        anomalies=anomalies,
        recurring_charges=recurring,
        saving_tips=tips,
    )
