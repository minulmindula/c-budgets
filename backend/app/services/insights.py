"""Deterministic financial analytics engine:
- Line-item-aware category & Need/Want/Save aggregation
- Cross-dialect SQL window 28–32 day recurring charge & price-increase detector
- Pace-based overspend alerts
- 3-month rolling anomaly detection
- Exact Decimal Safe-to-Save / Safe-to-Spend calculation
"""

from __future__ import annotations

import calendar
import uuid
from collections import defaultdict
from datetime import date, timedelta
from decimal import ROUND_DOWN, Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import selectinload
from sqlalchemy.sql.expression import FunctionElement

from app.db.models import Account, Budget, Receipt, Transaction
from app.schemas.insights import (
    AnomalyAlert,
    BucketSplitSummary,
    CategorySpendItem,
    MonthlySummary,
    PaceAlert,
    RecurringCharge,
    SafeToSaveSummary,
)

ZERO = Decimal("0.00")
HUNDRED = Decimal("100")


class DaysBetween(FunctionElement):
    """Cross-dialect SQL date difference in integer days (d1 - d2)."""

    inherit_cache = True


@compiles(DaysBetween, "postgresql")
def _days_between_pg(element, compiler, **kw):
    d1, d2 = list(element.clauses)
    return f"({compiler.process(d1, **kw)} - {compiler.process(d2, **kw)})"


@compiles(DaysBetween, "sqlite")
def _days_between_sqlite(element, compiler, **kw):
    d1, d2 = list(element.clauses)
    return (
        f"CAST(julianday({compiler.process(d1, **kw)}) - "
        f"julianday({compiler.process(d2, **kw)}) AS INTEGER)"
    )


def _month_start(d: date) -> date:
    return d.replace(day=1)


def _shift_month(d: date, delta_months: int) -> date:
    month_idx = (d.year * 12 + (d.month - 1)) + delta_months
    year, month0 = divmod(month_idx, 12)
    return date(year, month0 + 1, 1)


def _quant(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"))


def _pct(part: Decimal, whole: Decimal) -> str:
    if whole <= ZERO:
        return "0.0"
    return f"{((part / whole) * HUNDRED).quantize(Decimal('0.1'))}"


async def load_user_transactions_with_receipts(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[Transaction]:
    stmt = (
        select(Transaction)
        .options(selectinload(Transaction.receipt).selectinload(Receipt.line_items))
        .where(Transaction.user_id == user_id)
        .order_by(Transaction.txn_date.desc())
    )
    if start_date is not None:
        stmt = stmt.where(Transaction.txn_date >= start_date)
    if end_date is not None:
        stmt = stmt.where(Transaction.txn_date <= end_date)
    result = await db.execute(stmt)
    return list(result.scalars().all())


def split_spend_entries(
    transactions: list[Transaction],
) -> list[tuple[str, str, Decimal, uuid.UUID, date]]:
    """Expand reconciled receipts into line-item (category, bucket, positive_amt, txn_id, date).

    Ensures a £60 Tesco transaction split into £48 Groceries [need] + £12 Snacks [want]
    is accurately counted across both categories/buckets without double-counting.
    """
    entries: list[tuple[str, str, Decimal, uuid.UUID, date]] = []
    for txn in transactions:
        if txn.amount >= ZERO:
            continue
        if txn.receipt is not None and txn.receipt.line_items:
            for item in txn.receipt.line_items:
                entries.append(
                    (item.category, item.bucket, abs(item.amount), txn.id, txn.txn_date)
                )
        else:
            entries.append(
                (txn.category, txn.bucket, abs(txn.amount), txn.id, txn.txn_date)
            )
    return entries


def compute_bucket_split(transactions: list[Transaction]) -> BucketSplitSummary:
    totals = {"need": ZERO, "want": ZERO, "save": ZERO}
    for _cat, bucket, amt, _tid, _dt in split_spend_entries(transactions):
        key = bucket if bucket in totals else "want"
        totals[key] += amt
    total_spend = totals["need"] + totals["want"] + totals["save"]
    return BucketSplitSummary(
        need_total=_quant(totals["need"]),
        want_total=_quant(totals["want"]),
        save_total=_quant(totals["save"]),
        total_spend=_quant(total_spend),
        need_pct=_pct(totals["need"], total_spend),
        want_pct=_pct(totals["want"], total_spend),
        save_pct=_pct(totals["save"], total_spend),
    )


def compute_monthly_summary(
    *, period_month: str, month_txns: list[Transaction]
) -> MonthlySummary:
    """Separate Salary Income from normal Transfers In and sum exact Decimal expenses."""
    income = ZERO
    transfers_in = ZERO
    expenses = ZERO
    for txn in month_txns:
        if txn.amount > ZERO:
            if txn.category == "Income":
                income += txn.amount
            else:
                transfers_in += txn.amount
        elif txn.amount < ZERO:
            expenses += abs(txn.amount)
    net = income - expenses
    return MonthlySummary(
        period_month=period_month,
        total_income=_quant(income),
        total_transfers_in=_quant(transfers_in),
        total_expenses=_quant(expenses),
        net_cash_flow=_quant(net),
    )


def compute_category_breakdown(transactions: list[Transaction]) -> list[CategorySpendItem]:
    """Aggregate spend by category (line-item split aware), ordered highest spend first."""
    totals: dict[str, Decimal] = defaultdict(lambda: ZERO)
    buckets: dict[str, str] = {}
    txn_ids: dict[str, list[uuid.UUID]] = defaultdict(list)

    for cat, bucket, amt, tid, _dt in split_spend_entries(transactions):
        totals[cat] += amt
        buckets[cat] = bucket
        if tid not in txn_ids[cat]:
            txn_ids[cat].append(tid)

    grand_total = sum(totals.values(), start=ZERO)
    items = [
        CategorySpendItem(
            category=cat,
            bucket=buckets.get(cat, "want"),
            total=_quant(total),
            pct_of_spend=_pct(total, grand_total),
            transaction_count=len(txn_ids[cat]),
            transaction_ids=txn_ids[cat],
        )
        for cat, total in totals.items()
    ]
    items.sort(key=lambda x: x.total, reverse=True)
    return items


async def detect_recurring_charges_sql(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
) -> list[RecurringCharge]:
    """Identify 28–32 day recurring charges & price increases using SQL window functions."""
    prev_date = func.lag(Transaction.txn_date).over(
        partition_by=[Transaction.user_id, Transaction.normalized_merchant],
        order_by=Transaction.txn_date,
    )
    prev_amount = func.lag(Transaction.amount).over(
        partition_by=[Transaction.user_id, Transaction.normalized_merchant],
        order_by=Transaction.txn_date,
    )
    prev_id = func.lag(Transaction.id).over(
        partition_by=[Transaction.user_id, Transaction.normalized_merchant],
        order_by=Transaction.txn_date,
    )

    window_subq = (
        select(
            Transaction.id.label("txn_id"),
            Transaction.merchant.label("merchant"),
            Transaction.normalized_merchant.label("norm_merchant"),
            Transaction.category.label("category"),
            Transaction.amount.label("amount"),
            Transaction.txn_date.label("txn_date"),
            prev_date.label("prev_date"),
            prev_amount.label("prev_amount"),
            prev_id.label("prev_id"),
            DaysBetween(Transaction.txn_date, prev_date).label("cadence_days"),
        )
        .where(Transaction.user_id == user_id, Transaction.amount < ZERO)
        .subquery()
    )

    stmt = (
        select(window_subq)
        .where(
            window_subq.c.prev_date.is_not(None),
            window_subq.c.cadence_days >= 28,
            window_subq.c.cadence_days <= 32,
        )
        .order_by(window_subq.c.norm_merchant, window_subq.c.txn_date.desc())
    )
    rows = (await db.execute(stmt)).all()

    seen_merchants: set[str] = set()
    charges: list[RecurringCharge] = []
    for row in rows:
        if row.norm_merchant in seen_merchants:
            continue
        seen_merchants.add(row.norm_merchant)
        curr_amt = abs(Decimal(str(row.amount)))
        prev_amt = abs(Decimal(str(row.prev_amount)))
        delta = _quant(curr_amt - prev_amt)
        cadence = int(row.cadence_days)
        cited = [row.txn_id]
        if row.prev_id is not None:
            cited.append(row.prev_id)
        charges.append(
            RecurringCharge(
                merchant=row.merchant,
                category=row.category,
                current_amount=_quant(curr_amt),
                previous_amount=_quant(prev_amt),
                cadence_days=cadence,
                last_date=row.txn_date,
                next_expected_date=row.txn_date + timedelta(days=cadence),
                price_increased=delta > ZERO,
                price_delta=delta,
                transaction_ids=cited,
            )
        )
    return charges


async def compute_pace_alerts(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    as_of: date,
    month_txns: list[Transaction],
) -> list[PaceAlert]:
    period = _month_start(as_of)
    budget_rows = list(
        (
            await db.execute(
                select(Budget).where(Budget.user_id == user_id, Budget.period_start == period)
            )
        )
        .scalars()
        .all()
    )
    if not budget_rows:
        return []

    spent_by_cat: dict[str, Decimal] = defaultdict(lambda: ZERO)
    txn_ids_by_cat: dict[str, list[uuid.UUID]] = defaultdict(list)
    for cat, _bucket, amt, tid, _dt in split_spend_entries(month_txns):
        spent_by_cat[cat] += amt
        if tid not in txn_ids_by_cat[cat]:
            txn_ids_by_cat[cat].append(tid)

    days_in_month = calendar.monthrange(as_of.year, as_of.month)[1]
    elapsed_ratio = Decimal(as_of.day) / Decimal(days_in_month)

    alerts: list[PaceAlert] = []
    for budget in budget_rows:
        spent = spent_by_cat[budget.category]
        if budget.monthly_limit <= ZERO:
            continue
        used_ratio = spent / budget.monthly_limit
        if used_ratio - elapsed_ratio >= Decimal("0.20") and spent > ZERO:
            elapsed_pct = f"{(elapsed_ratio * HUNDRED).quantize(Decimal('0.1'))}"
            used_pct = f"{(used_ratio * HUNDRED).quantize(Decimal('0.1'))}"
            alerts.append(
                PaceAlert(
                    category=budget.category,
                    monthly_limit=_quant(budget.monthly_limit),
                    spent_so_far=_quant(spent),
                    month_elapsed_pct=elapsed_pct,
                    budget_used_pct=used_pct,
                    message=(
                        f"You are {elapsed_pct}% through the month, but have used {used_pct}% "
                        f"of your {budget.category} budget (£{_quant(spent)} / £{_quant(budget.monthly_limit)})."
                    ),
                    transaction_ids=txn_ids_by_cat[budget.category],
                )
            )
    return alerts


def compute_anomalies(
    *,
    as_of: date,
    recent_txns: list[Transaction],
) -> list[AnomalyAlert]:
    current_month = _month_start(as_of)
    prev_months = {_shift_month(current_month, -1), _shift_month(current_month, -2), _shift_month(current_month, -3)}

    curr_spend: dict[str, Decimal] = defaultdict(lambda: ZERO)
    curr_ids: dict[str, list[uuid.UUID]] = defaultdict(list)
    hist_spend: dict[str, Decimal] = defaultdict(lambda: ZERO)
    hist_months_seen: dict[str, set[date]] = defaultdict(set)

    for cat, _bucket, amt, tid, dt in split_spend_entries(recent_txns):
        if cat in {"Income", "Housing & Utilities", "Savings & Investments"}:
            continue
        m_start = _month_start(dt)
        if m_start == current_month:
            curr_spend[cat] += amt
            if tid not in curr_ids[cat]:
                curr_ids[cat].append(tid)
        elif m_start in prev_months:
            hist_spend[cat] += amt
            hist_months_seen[cat].add(m_start)

    alerts: list[AnomalyAlert] = []
    for cat, curr_amt in curr_spend.items():
        months_count = len(hist_months_seen[cat])
        if months_count == 0:
            continue
        avg_3m = _quant(hist_spend[cat] / Decimal(months_count))
        delta = _quant(curr_amt - avg_3m)
        if curr_amt >= (avg_3m * Decimal("1.35")) and delta >= Decimal("25.00"):
            alerts.append(
                AnomalyAlert(
                    category=cat,
                    current_month_spend=_quant(curr_amt),
                    rolling_3m_avg=avg_3m,
                    delta=delta,
                    message=(
                        f"{cat} spend (£{_quant(curr_amt)}) is £{delta} above your "
                        f"{months_count}-month rolling average (£{avg_3m})."
                    ),
                    transaction_ids=curr_ids[cat],
                )
            )
    return alerts


async def compute_safe_to_save(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    as_of: date,
    recurring_charges: list[RecurringCharge],
) -> SafeToSaveSummary:
    result = await db.execute(select(Account).where(Account.user_id == user_id))
    accounts = list(result.scalars().all())
    balance = sum((a.balance for a in accounts), start=ZERO)
    currency = accounts[0].currency if accounts else "GBP"

    days_in_month = calendar.monthrange(as_of.year, as_of.month)[1]
    month_end = as_of.replace(day=days_in_month)
    days_remaining = max(1, (month_end - as_of).days + 1)

    upcoming = sum(
        (
            r.current_amount
            for r in recurring_charges
            if as_of < r.next_expected_date <= month_end
        ),
        start=ZERO,
    )
    safe_pool = _quant(balance - upcoming)
    daily_safe = (
        (safe_pool / Decimal(days_remaining)).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
        if safe_pool > ZERO
        else ZERO
    )
    suggested_save = (
        (safe_pool * Decimal("0.20")).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
        if safe_pool > ZERO
        else ZERO
    )

    return SafeToSaveSummary(
        currency=currency,
        current_balance=_quant(balance),
        upcoming_recurring_bills=_quant(upcoming),
        safe_pool=safe_pool,
        days_remaining_in_month=days_remaining,
        daily_safe_to_spend=daily_safe,
        suggested_safe_to_save=suggested_save,
    )
