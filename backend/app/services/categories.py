"""Default UK category seeding and salary-vs-transfer classification helpers."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Category, SalaryRule, Transaction
from app.services.categorization import normalize_merchant

DEFAULT_CATEGORIES: list[tuple[str, str]] = [
    ("Groceries", "need"),
    ("Housing & Utilities", "need"),
    ("Transport", "need"),
    ("Healthcare", "need"),
    ("Dining & Takeaway", "want"),
    ("Entertainment", "want"),
    ("Subscriptions", "want"),
    ("Shopping", "want"),
    ("Snacks & Treats", "want"),
    ("General", "want"),
    ("Savings & Investments", "save"),
]


async def ensure_default_categories(db: AsyncSession, *, user_id: uuid.UUID) -> list[Category]:
    existing = list(
        (
            await db.execute(
                select(Category)
                .where(Category.user_id == user_id)
                .order_by(Category.bucket.asc(), Category.name.asc())
            )
        )
        .scalars()
        .all()
    )
    if existing:
        return existing

    created: list[Category] = []
    for name, bucket in DEFAULT_CATEGORIES:
        cat = Category(user_id=user_id, name=name, bucket=bucket, is_default=True)
        db.add(cat)
        created.append(cat)
    await db.commit()
    for cat in created:
        await db.refresh(cat)
    return sorted(created, key=lambda c: (c.bucket, c.name))


def matches_salary_rules(normalized_merchant: str, rules: list[SalaryRule]) -> bool:
    for rule in rules:
        pattern = rule.merchant_pattern
        if pattern and (pattern in normalized_merchant or normalized_merchant in pattern):
            return True
    return False


async def classify_incoming_transaction(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    merchant: str,
) -> tuple[str, str, str]:
    """Classify positive money-in as Salary Income if it matches a salary rule, else Transfer In."""
    norm = normalize_merchant(merchant)
    rules = list(
        (await db.execute(select(SalaryRule).where(SalaryRule.user_id == user_id)))
        .scalars()
        .all()
    )
    if rules:
        if matches_salary_rules(norm, rules):
            return norm, "Income", "save"
        return norm, "Transfer In", "save"

    # Before the user configures custom salary rules, treat payroll/salary keywords as Income
    # and all other credits as normal Transfer In.
    lower = merchant.lower()
    if any(kw in lower for kw in ("salary", "payroll", "wages")):
        return norm, "Income", "save"
    return norm, "Transfer In", "save"


async def reclassify_positive_transactions(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
) -> tuple[int, int]:
    """Re-evaluate all positive credits against the user's current salary rules."""
    rules = list(
        (await db.execute(select(SalaryRule).where(SalaryRule.user_id == user_id)))
        .scalars()
        .all()
    )
    credits = list(
        (
            await db.execute(
                select(Transaction).where(
                    Transaction.user_id == user_id,
                    Transaction.amount > 0,
                )
            )
        )
        .scalars()
        .all()
    )
    to_income = 0
    to_transfer = 0
    for tx in credits:
        is_salary = (
            matches_salary_rules(tx.normalized_merchant, rules)
            if rules
            else any(kw in tx.merchant.lower() for kw in ("salary", "payroll", "wages"))
        )
        target_category = "Income" if is_salary else "Transfer In"
        if tx.category != target_category:
            tx.category = target_category
            tx.bucket = "save"
            if is_salary:
                to_income += 1
            else:
                to_transfer += 1
    return to_income, to_transfer
