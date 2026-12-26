"""Merchant normalization, UK category mapping, and self-learning override rules."""

from __future__ import annotations

import re
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import CategoryRule

_NOISE_WORDS = {
    "ltd",
    "limited",
    "plc",
    "uk",
    "inc",
    "co",
    "corp",
    "store",
    "stores",
    "express",
    "extra",
    "metro",
    "superstore",
    "london",
    "gb",
    "www",
    "com",
    "online",
    "payment",
    "card",
    "pos",
}

# Baseline UK/EU merchant keyword lookup -> (category, bucket)
_KEYWORD_RULES: list[tuple[tuple[str, ...], str, str]] = [
    (("salary", "payroll", "hmrc refund", "employer"), "Income", "save"),
    (("tesco", "sainsbury", "asda", "aldi", "lidl", "waitrose", "morrisons", "co-op"), "Groceries", "need"),
    (("rent", "landlord", "mortgage", "council tax", "thames water", "octopus energy", "british gas", "edf"), "Housing & Utilities", "need"),
    (("tfl", "transport for london", "trainline", "uber rail", "national rail", "shell", "bp"), "Transport", "need"),
    (("boots", "pharmacy", "nhs", "bupa", "dentist"), "Healthcare", "need"),
    (("vanguard", "trading 212", "monzo pot", "savings", "isa", "chip", "nutmeg"), "Savings & Investments", "save"),
    (("netflix", "spotify", "disney", "apple.com", "amazon prime", "sky", "gym", "puregym"), "Subscriptions", "want"),
    (("odeon", "vue", "cinema", "cineworld", "ticketmaster", "eventbrite", "bowling", "arcade", "steam", "playstation", "xbox"), "Entertainment", "want"),
    (("deliveroo", "uber eats", "just eat", "nando", "pret", "costa", "starbucks", "dishoom", "pub", "wagamama"), "Dining & Takeaway", "want"),
    (("amazon", "asos", "zara", "uniqlo", "john lewis", "currys", "argos"), "Shopping", "want"),
    (("snack", "chocolate", "crisps", "sweets", "soda", "cola", "beer", "wine", "biscuit", "ice cream"), "Snacks & Treats", "want"),
    (("bread", "milk", "eggs", "chicken", "pasta", "rice", "vegetable", "fruit", "apple", "banana", "oats", "cheese"), "Groceries", "need"),
]


def normalize_merchant(raw_merchant: str) -> str:
    """Normalize merchant string deterministically for rule lookup and reconciliation."""
    lowered = raw_merchant.lower()
    cleaned = re.sub(r"[^a-z0-9\s]", " ", lowered)
    tokens = [
        tok
        for tok in cleaned.split()
        if tok not in _NOISE_WORDS and not tok.isdigit() and len(tok) > 1
    ]
    return " ".join(tokens) or re.sub(r"\s+", " ", cleaned).strip() or "unknown"


def default_categorize(description_or_merchant: str) -> tuple[str, str]:
    """Return (category, bucket) from built-in UK/EU merchant & item keywords."""
    text = description_or_merchant.lower()
    for keywords, category, bucket in _KEYWORD_RULES:
        if any(kw in text for kw in keywords):
            return category, bucket
    return "General", "want"


async def resolve_category(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    merchant: str,
) -> tuple[str, str, str]:
    """Apply user-defined self-learning override before falling back to keyword map.

    Returns (normalized_merchant, category, bucket).
    """
    norm = normalize_merchant(merchant)
    result = await db.execute(
        select(CategoryRule).where(
            CategoryRule.user_id == user_id,
            CategoryRule.normalized_merchant == norm,
        )
    )
    rule = result.scalar_one_or_none()
    if rule is not None:
        return norm, rule.category, rule.bucket

    category, bucket = default_categorize(merchant)
    return norm, category, bucket


async def upsert_category_rule(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    normalized_merchant: str,
    category: str,
    bucket: str,
) -> CategoryRule:
    result = await db.execute(
        select(CategoryRule).where(
            CategoryRule.user_id == user_id,
            CategoryRule.normalized_merchant == normalized_merchant,
        )
    )
    rule = result.scalar_one_or_none()
    if rule is None:
        rule = CategoryRule(
            user_id=user_id,
            normalized_merchant=normalized_merchant,
            category=category,
            bucket=bucket,
        )
        db.add(rule)
    else:
        rule.category = category
        rule.bucket = bucket
    await db.flush()
    return rule
