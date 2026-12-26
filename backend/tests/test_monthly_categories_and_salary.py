"""Tests for monthly filter, salary-vs-transfer rules, and custom category CRUD."""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_monthly_summary_salary_rules_and_categories(
    client: AsyncClient,
    user_a_headers: dict[str, str],
    user_b_headers: dict[str, str],
) -> None:
    # 1. Link sandbox UK bank account (seeds £3200 payroll + £150 friend transfer + Entertainment)
    link = await client.post(
        "/v1/banking/link-token", headers=user_a_headers, json={"provider": "truelayer"}
    )
    await client.post(
        "/v1/banking/callback",
        headers=user_a_headers,
        json={"code": "sim_month", "state": link.json()["state"], "provider": "truelayer"},
    )

    today = date.today()
    curr_month = f"{today.year:04d}-{today.month:02d}"
    prev_day = today.replace(day=1) - timedelta(days=1)
    prev_month = f"{prev_day.year:04d}-{prev_day.month:02d}"

    # 2. Check current month insights summary separates Income (£3200) vs Transfer In (£150)
    curr_resp = await client.get(
        f"/v1/insights/saving-tips?month={curr_month}", headers=user_a_headers
    )
    assert curr_resp.status_code == 200
    curr_data = curr_resp.json()
    assert curr_data["period_month"] == curr_month
    assert curr_data["monthly_summary"]["total_income"] == "3200.00"
    assert curr_data["monthly_summary"]["total_transfers_in"] == "350.00"
    assert curr_data["credit_health"]["credit_card_count"] == 1
    assert curr_data["credit_health"]["total_credit_limit"] == "2500.00"
    assert curr_data["credit_health"]["utilization_pct"] == "16.8"
    assert 300 <= curr_data["credit_health"]["score"] <= 999
    assert len(curr_data["credit_tips"]) >= 3
    cat_names = {c["category"] for c in curr_data["category_breakdown"]}
    assert "Entertainment" in cat_names
    assert "Groceries" in cat_names

    # Check previous month filter scopes summary cleanly
    prev_resp = await client.get(
        f"/v1/insights/saving-tips?month={prev_month}", headers=user_a_headers
    )
    assert prev_resp.status_code == 200
    assert prev_resp.json()["period_month"] == prev_month
    assert prev_resp.json()["monthly_summary"]["total_income"] == "3200.00"

    # 3. Set explicit salary rule to "FRIEND BANK TRANSFER" -> flips Income & Transfer In!
    rule_resp = await client.post(
        "/v1/salary-rules",
        headers=user_a_headers,
        json={"merchant_name": "FRIEND BANK TRANSFER", "reclassify_existing": True},
    )
    assert rule_resp.status_code == 201
    rule_id = rule_resp.json()["rule"]["id"]
    assert rule_resp.json()["reclassified_to_income"] == 1
    assert rule_resp.json()["reclassified_to_transfer"] >= 1

    flipped = (
        await client.get(f"/v1/insights/saving-tips?month={curr_month}", headers=user_a_headers)
    ).json()
    assert flipped["monthly_summary"]["total_income"] == "150.00"
    assert flipped["monthly_summary"]["total_transfers_in"] == "3400.00"

    # Tenant isolation: User B cannot delete User A's salary rule
    bad_del = await client.delete(f"/v1/salary-rules/{rule_id}", headers=user_b_headers)
    assert bad_del.status_code == 404

    # Deleting rule reverts to default keyword classification
    del_resp = await client.delete(f"/v1/salary-rules/{rule_id}", headers=user_a_headers)
    assert del_resp.status_code == 200

    # 4. Categories CRUD: defaults seeded, add custom, update existing
    cats = (await client.get("/v1/categories", headers=user_a_headers)).json()
    default_names = {c["name"] for c in cats}
    assert {"Groceries", "Entertainment", "Dining & Takeaway", "Subscriptions"} <= default_names

    created = await client.post(
        "/v1/categories",
        headers=user_a_headers,
        json={"name": "Pets", "bucket": "need"},
    )
    assert created.status_code == 201
    pet_id = created.json()["id"]

    updated = await client.patch(
        f"/v1/categories/{pet_id}",
        headers=user_a_headers,
        json={"name": "Pet Care", "bucket": "want"},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Pet Care"
    assert updated.json()["bucket"] == "want"

    # Tenant isolation: User B cannot update User A's category
    bad_patch = await client.patch(
        f"/v1/categories/{pet_id}",
        headers=user_b_headers,
        json={"name": "Hijacked"},
    )
    assert bad_patch.status_code == 404
