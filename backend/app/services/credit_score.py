"""Deterministic credit card utilization & credit score estimation engine.

Note: Official UK bureau scores (Experian 0-999, Equifax 0-1000, TransUnion 0-710)
require direct CRA commercial contracts or an authorized reseller adapter. Until a
bureau provider key is configured server-side, this service computes a transparent,
zero-cost internal estimate strictly from linked Open Banking credit card accounts
and repayment/utilization signals — never mislabeled as an official bureau score.
"""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Account, Transaction
from app.schemas.insights import CreditHealthSummary, CreditTip

ZERO = Decimal("0.00")
HUNDRED = Decimal("100")


def _rating_for_score(score: int) -> str:
    if score >= 881:
        return "Excellent"
    if score >= 741:
        return "Good"
    if score >= 621:
        return "Fair"
    return "Needs Work"


async def compute_credit_health_and_tips(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    recent_txns: list[Transaction],
) -> tuple[CreditHealthSummary, list[CreditTip]]:
    accounts = list(
        (await db.execute(select(Account).where(Account.user_id == user_id))).scalars().all()
    )
    cards = [a for a in accounts if a.account_type.upper() == "CREDIT_CARD"]
    card_ids = {c.id for c in cards}

    total_balance = sum((abs(c.balance) for c in cards), start=ZERO).quantize(Decimal("0.01"))
    total_limit = sum(
        (c.credit_limit for c in cards if c.credit_limit is not None and c.credit_limit > ZERO),
        start=ZERO,
    ).quantize(Decimal("0.01"))

    if total_limit > ZERO:
        util_decimal = (total_balance / total_limit) * HUNDRED
        util_pct = f"{util_decimal.quantize(Decimal('0.1'))}"
    else:
        util_decimal = ZERO
        util_pct = "0.0"

    card_txns = [t for t in recent_txns if t.account_id in card_ids and t.amount < ZERO]
    card_txn_ids = [t.id for t in card_txns[:5]]
    repayments = [t for t in recent_txns if t.account_id in card_ids and t.amount > ZERO]

    # Base UK-scale estimate (300–999) adjusted deterministically by real factors
    score = 760
    if cards:
        score += 40  # Active credit account history signal
    if total_limit > ZERO:
        if util_decimal <= Decimal("10"):
            score += 95
        elif util_decimal <= Decimal("30"):
            score += 55
        elif util_decimal <= Decimal("50"):
            score -= 15
        elif util_decimal <= Decimal("75"):
            score -= 65
        else:
            score -= 115
    if repayments:
        score += 35

    # Also reward positive checking account buffer
    cash_balance = sum(
        (a.balance for a in accounts if a.account_type.upper() != "CREDIT_CARD"),
        start=ZERO,
    )
    if cash_balance >= Decimal("1000.00"):
        score += 20

    score = max(300, min(999, score))
    rating = _rating_for_score(score)

    summary = CreditHealthSummary(
        score=score,
        max_score=999,
        rating=rating,
        source="estimated_from_open_banking",
        credit_card_count=len(cards),
        total_credit_balance=total_balance,
        total_credit_limit=total_limit,
        utilization_pct=util_pct,
        provider_note=(
            "Estimated from linked Open Banking accounts & credit card utilization. "
            "Connect Experian, Equifax, or TransUnion API keys server-side for an official bureau score."
        ),
    )

    tips: list[CreditTip] = []
    if not cards:
        tips.append(
            CreditTip(
                id="credit-link-card",
                title="Link a credit card to track utilization",
                recommendation=(
                    "Open Banking imports UK credit cards via TrueLayer /data/v1/cards. "
                    "Adding your card lets us calculate exact utilization and repayment health."
                ),
                impact="high",
            )
        )
    elif total_limit > ZERO and util_decimal > Decimal("30"):
        target = (total_limit * Decimal("0.30")).quantize(Decimal("0.01"))
        paydown = (total_balance - target).quantize(Decimal("0.01"))
        tips.append(
            CreditTip(
                id="credit-util-high",
                title=f"Lower credit utilization from {util_pct}% below 30%",
                recommendation=(
                    f"Paying down £{paydown} brings your card balance to £{target} "
                    f"(30% of your £{total_limit} limit), one of the fastest ways to lift a UK credit score."
                ),
                impact="high",
                transaction_ids=card_txn_ids,
            )
        )
    elif total_limit > ZERO and util_decimal > Decimal("10"):
        target = (total_limit * Decimal("0.10")).quantize(Decimal("0.01"))
        tips.append(
            CreditTip(
                id="credit-util-opt",
                title=f"Keep utilization under 10% (currently {util_pct}%)",
                recommendation=(
                    f"You are already in a healthy range. Keeping balances near £{target} "
                    "before statement closing date can push your score into the highest band."
                ),
                impact="medium",
                transaction_ids=card_txn_ids,
            )
        )
    else:
        tips.append(
            CreditTip(
                id="credit-util-great",
                title="Maintain low credit card utilization",
                recommendation=(
                    f"Your utilization is {util_pct}% — ideal for lenders. "
                    "Keep paying balances in full each month by Direct Debit."
                ),
                impact="low",
                transaction_ids=card_txn_ids,
            )
        )

    tips.append(
        CreditTip(
            id="credit-direct-debit",
            title="Set up a full-balance Direct Debit",
            recommendation=(
                "Even one missed minimum payment can stay on your UK credit report for 6 years. "
                "Automating at least the minimum payment (ideally the full balance) protects payment history."
            ),
            impact="high",
        )
    )
    tips.append(
        CreditTip(
            id="credit-electoral-roll",
            title="Check the electoral roll & address consistency",
            recommendation=(
                "Being registered on the UK electoral roll and matching your exact address format "
                "across bank and credit card accounts improves bureau identity confidence."
            ),
            impact="medium",
        )
    )
    tips.append(
        CreditTip(
            id="credit-hard-searches",
            title="Space out new credit applications",
            recommendation=(
                "Multiple hard searches within 3–6 months signal financial stress. "
                "Use soft-search eligibility checkers before applying for new cards or loans."
            ),
            impact="medium",
        )
    )

    return summary, tips
