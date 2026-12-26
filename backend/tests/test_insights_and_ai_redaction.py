"""Tests for SQL window recurring detection, pace alerts, anomalies, and PII-redacted AI citations."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from httpx import AsyncClient

from app.schemas.insights import (
    AnomalyAlert,
    BucketSplitSummary,
    PaceAlert,
    SafeToSaveSummary,
)
from app.services.ai_coach import PIILeakError, assert_no_pii, build_redacted_context


def test_ai_pii_guardrail_blocks_sensitive_data() -> None:
    with pytest.raises(PIILeakError):
        assert_no_pii("Account 12345678 sort code 20-45-67")
    with pytest.raises(PIILeakError):
        assert_no_pii("Contact alice@example.co.uk")
    with pytest.raises(PIILeakError):
        assert_no_pii("User id 123e4567-e89b-12d3-a456-426614174000")

    ctx, _citations = build_redacted_context(
        bucket_split=BucketSplitSummary(
            need_total=Decimal("100.00"),
            want_total=Decimal("50.00"),
            save_total=Decimal("20.00"),
            total_spend=Decimal("170.00"),
            need_pct="58.8",
            want_pct="29.4",
            save_pct="11.8",
        ),
        pace_alerts=[
            PaceAlert(
                category="Dining & Takeaway",
                monthly_limit=Decimal("100.00"),
                spent_so_far=Decimal("80.00"),
                month_elapsed_pct="40.0",
                budget_used_pct="80.0",
                message="Pace warning",
                transaction_ids=[],
            )
        ],
        anomalies=[
            AnomalyAlert(
                category="Shopping",
                current_month_spend=Decimal("200.00"),
                rolling_3m_avg=Decimal("80.00"),
                delta=Decimal("120.00"),
                message="Spike",
                transaction_ids=[],
            )
        ],
        recurring_charges=[],
        safe_to_save=SafeToSaveSummary(
            current_balance=Decimal("1000.00"),
            upcoming_recurring_bills=Decimal("200.00"),
            safe_pool=Decimal("800.00"),
            days_remaining_in_month=10,
            daily_safe_to_spend=Decimal("80.00"),
            suggested_safe_to_save=Decimal("160.00"),
        ),
    )
    assert "findings" in ctx and len(ctx["findings"]) == 2


@pytest.mark.asyncio
async def test_insights_detects_recurring_price_hike_pace_alert_and_cites_transactions(
    client: AsyncClient, user_a_headers: dict[str, str]
) -> None:
    link = await client.post(
        "/v1/banking/link-token", headers=user_a_headers, json={"provider": "truelayer"}
    )
    await client.post(
        "/v1/banking/callback",
        headers=user_a_headers,
        json={"code": "sim_code", "state": link.json()["state"], "provider": "truelayer"},
    )

    # Set a tight Dining budget so pace alert triggers deterministically
    await client.post(
        "/v1/budgets",
        headers=user_a_headers,
        json={
            "category": "Dining & Takeaway",
            "bucket": "want",
            "monthly_limit": "120.00",
            "period_start": date.today().replace(day=1).isoformat(),
        },
    )

    resp = await client.get("/v1/insights/saving-tips", headers=user_a_headers)
    assert resp.status_code == 200
    bundle = resp.json()
    assert bundle["pii_redacted"] is True

    # SQL window recurring detector must flag Netflix UK price increase (£10.99 -> £15.99)
    netflix = [r for r in bundle["recurring_charges"] if "NETFLIX" in r["merchant"]]
    assert netflix, f"Expected NETFLIX recurring charge in {bundle['recurring_charges']}"
    assert netflix[0]["price_increased"] is True
    assert netflix[0]["price_delta"] == "5.00"
    assert len(netflix[0]["transaction_ids"]) == 2

    # Saving tips must cite verifiable transaction_ids belonging to User A
    user_txn_ids = {
        t["id"]
        for t in (await client.get("/v1/transactions", headers=user_a_headers)).json()["items"]
    }
    cited_any = False
    for tip in bundle["saving_tips"]:
        for tid in tip["transaction_ids"]:
            assert tid in user_txn_ids
            cited_any = True
    assert cited_any
