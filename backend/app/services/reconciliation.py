"""Deterministic auto-reconciliation engine (no double-counting).

Matches processed receipts to existing bank transactions using:
  1. Tenant isolation (same user_id)
  2. Date window: +/- 3 calendar days
  3. Exact Decimal(14,2) amount equality (receipt.total == abs(txn.amount))
  4. Fuzzy normalized merchant similarity >= 0.72
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal
from difflib import SequenceMatcher

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Receipt, Transaction
from app.services.categorization import normalize_merchant

RECONCILIATION_WINDOW_DAYS = 3
MIN_SIMILARITY_SCORE = 0.72


@dataclass
class MatchResult:
    transaction_id: uuid.UUID
    score: Decimal


def merchant_similarity(left: str, right: str) -> Decimal:
    """Compute deterministic similarity in [0.00, 1.00] combining sequence & token overlap."""
    a = normalize_merchant(left)
    b = normalize_merchant(right)
    if a == b:
        return Decimal("1.00")
    if not a or not b:
        return Decimal("0.00")

    seq_ratio = SequenceMatcher(None, a, b).ratio()
    tokens_a = set(a.split())
    tokens_b = set(b.split())
    overlap = len(tokens_a & tokens_b) / max(len(tokens_a | tokens_b), 1)
    # Also boost when core brand token is shared (e.g., "tesco" in "tesco stores")
    if tokens_a and tokens_b and (tokens_a <= tokens_b or tokens_b <= tokens_a):
        overlap = max(overlap, 0.85)
    combined = (0.5 * seq_ratio) + (0.5 * overlap)
    return Decimal(str(round(combined, 2)))


async def reconcile_receipt(
    db: AsyncSession,
    *,
    receipt: Receipt,
) -> MatchResult | None:
    """Attach receipt to best matching Open Banking transaction without double-counting."""
    if receipt.total is None or receipt.receipt_date is None or not receipt.merchant:
        return None

    low_date = receipt.receipt_date - timedelta(days=RECONCILIATION_WINDOW_DAYS)
    high_date = receipt.receipt_date + timedelta(days=RECONCILIATION_WINDOW_DAYS)
    target_negative = -abs(receipt.total.quantize(Decimal("0.01")))

    result = await db.execute(
        select(Transaction).where(
            and_(
                Transaction.user_id == receipt.user_id,
                Transaction.receipt_id.is_(None),
                Transaction.txn_date >= low_date,
                Transaction.txn_date <= high_date,
                Transaction.amount == target_negative,
            )
        )
    )
    candidates = list(result.scalars().all())
    if not candidates:
        return None

    best_txn: Transaction | None = None
    best_score = Decimal("0.00")
    best_day_delta = RECONS_MAX = RECONCILIATION_WINDOW_DAYS + 1

    for txn in candidates:
        score = merchant_similarity(receipt.merchant, txn.merchant)
        day_delta = abs((txn.txn_date - receipt.receipt_date).days)
        if score >= Decimal(str(MIN_SIMILARITY_SCORE)):
            if score > best_score or (score == best_score and day_delta < best_day_delta):
                best_score = score
                best_day_delta = day_delta if day_delta < RECONS_MAX else best_day_delta
                best_txn = txn

    if best_txn is None:
        return None

    best_txn.receipt_id = receipt.id
    receipt.status = "reconciled"
    await db.flush()
    return MatchResult(transaction_id=best_txn.id, score=best_score)
