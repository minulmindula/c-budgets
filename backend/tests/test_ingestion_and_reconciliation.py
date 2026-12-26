"""Tests for Open Banking sync, pre-signed upload validation, OCR line-item splits, and reconciliation."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import BankConnection, Transaction


@pytest.mark.asyncio
async def test_presign_rejects_bad_mime_and_oversized_file(
    client: AsyncClient, user_a_headers: dict[str, str]
) -> None:
    bad_mime = await client.post(
        "/v1/uploads/presign",
        headers=user_a_headers,
        json={
            "filename": "malware.exe",
            "content_type": "application/x-msdownload",
            "size_bytes": 1024,
            "document_kind": "receipt",
        },
    )
    assert bad_mime.status_code == 415

    too_large = await client.post(
        "/v1/uploads/presign",
        headers=user_a_headers,
        json={
            "filename": "huge.pdf",
            "content_type": "application/pdf",
            "size_bytes": 25 * 1024 * 1024,
            "document_kind": "statement",
        },
    )
    assert too_large.status_code == 413


@pytest.mark.asyncio
async def test_open_banking_receipt_reconciliation_and_self_learning_rule(
    client: AsyncClient,
    user_a_headers: dict[str, str],
    db_session: AsyncSession,
) -> None:
    # 1. Link sandbox UK bank account
    link_resp = await client.post(
        "/v1/banking/link-token", headers=user_a_headers, json={"provider": "truelayer"}
    )
    assert link_resp.status_code == 200
    state = link_resp.json()["state"]

    cb_resp = await client.post(
        "/v1/banking/callback",
        headers=user_a_headers,
        json={"code": "sandbox_code_123", "state": state, "provider": "truelayer"},
    )
    assert cb_resp.status_code == 200
    assert cb_resp.json()["accounts_synced"] == 2
    assert cb_resp.json()["transactions_synced"] >= 10

    # Verify stored Open Banking token is envelope-encrypted (not plaintext)
    conn = (await db_session.execute(select(BankConnection))).scalar_one()
    assert conn.encrypted_tokens.startswith("v1:")
    assert "tl_sandbox_at_" not in conn.encrypted_tokens

    # Count transactions before uploading receipt (reconciliation must NOT double-count)
    txns_before = (await client.get("/v1/transactions", headers=user_a_headers)).json()
    count_before = txns_before["total"]
    tesco_txn = next(t for t in txns_before["items"] if "TESCO" in t["merchant"])
    assert tesco_txn["amount"] == "-60.00"

    # 2. Pre-sign & upload supermarket receipt (£48 Groceries [Need] + £12 Snacks [Want] = £60)
    presign = await client.post(
        "/v1/uploads/presign",
        headers=user_a_headers,
        json={
            "filename": "tesco_receipt.txt",
            "content_type": "text/plain",
            "size_bytes": 240,
            "document_kind": "receipt",
        },
    )
    assert presign.status_code == 200
    upload_id = presign.json()["upload_id"]

    receipt_date = (date.today() - timedelta(days=1)).isoformat()
    receipt_text = (
        f"TESCO EXPRESS UK\n"
        f"{receipt_date}\n"
        f"Chicken breast and rice 28.00\n"
        f"Fresh milk bread eggs 20.00\n"
        f"Chocolate crisps snacks 12.00\n"
        f"TOTAL 60.00\n"
    )
    sink = await client.put(
        f"/v1/uploads/local-sink/{upload_id}",
        content=receipt_text.encode("utf-8"),
        headers={"Content-Type": "text/plain"},
    )
    assert sink.status_code == 200

    proc = await client.post(
        f"/v1/uploads/{upload_id}/process",
        headers=user_a_headers,
        json={"run_sync": True},
    )
    assert proc.status_code == 200
    proc_body = proc.json()
    assert proc_body["status"] == "reconciled"
    assert proc_body["matched_transaction_id"] == tesco_txn["id"]
    assert Decimal(proc_body["match_score"]) >= Decimal("0.72")
    assert len(proc_body["receipt"]["line_items"]) == 3

    # Verify zero double-counting
    txns_after = (await client.get("/v1/transactions", headers=user_a_headers)).json()
    assert txns_after["total"] == count_before

    # 3. Override category & save self-learning rule; verify CSV import applies it
    tfl_txn = next(t for t in txns_after["items"] if "TFL TRAVEL" in t["merchant"])
    patch_resp = await client.patch(
        f"/v1/transactions/{tfl_txn['id']}",
        headers=user_a_headers,
        json={"category": "Commuting", "bucket": "need", "save_rule": True},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["category"] == "Commuting"

    csv_presign = await client.post(
        "/v1/uploads/presign",
        headers=user_a_headers,
        json={
            "filename": "statement.csv",
            "content_type": "text/csv",
            "size_bytes": 128,
            "document_kind": "statement",
        },
    )
    csv_id = csv_presign.json()["upload_id"]
    csv_text = f"date,merchant,amount,currency\n{date.today().isoformat()},TFL TRAVEL CHARGE,-11.20,GBP\n"
    await client.put(
        f"/v1/uploads/local-sink/{csv_id}",
        content=csv_text.encode("utf-8"),
        headers={"Content-Type": "text/csv"},
    )
    csv_proc = await client.post(f"/v1/uploads/{csv_id}/process", headers=user_a_headers, json={})
    assert csv_proc.status_code == 200
    assert csv_proc.json()["transactions_imported"] == 1

    learned = (
        await db_session.execute(
            select(Transaction).where(Transaction.amount == Decimal("-11.20"))
        )
    ).scalar_one()
    assert learned.category == "Commuting"
    assert learned.bucket == "need"
