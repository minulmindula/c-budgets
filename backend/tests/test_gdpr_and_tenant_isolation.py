"""Tests for GDPR Article 20 export, Article 17 erasure, retention purge & tenant isolation."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Receipt, ReceiptLineItem, Transaction
from app.services.storage import _dev_memory_bucket, get_storage_service
from app.workers.retention import purge_expired_receipt_images


@pytest.mark.asyncio
async def test_tenant_isolation_user_a_cannot_access_user_b_records(
    client: AsyncClient,
    user_a_headers: dict[str, str],
    user_b_headers: dict[str, str],
) -> None:
    # Seed User B bank data & receipt
    link_b = await client.post(
        "/v1/banking/link-token", headers=user_b_headers, json={"provider": "truelayer"}
    )
    await client.post(
        "/v1/banking/callback",
        headers=user_b_headers,
        json={"code": "code_b", "state": link_b.json()["state"], "provider": "truelayer"},
    )
    txns_b = (await client.get("/v1/transactions", headers=user_b_headers)).json()["items"]
    assert len(txns_b) > 0
    target_txn_b = txns_b[0]["id"]

    presign_b = await client.post(
        "/v1/uploads/presign",
        headers=user_b_headers,
        json={
            "filename": "bob_receipt.txt",
            "content_type": "text/plain",
            "size_bytes": 100,
            "document_kind": "receipt",
        },
    )
    upload_b_id = presign_b.json()["upload_id"]

    # User A sees zero transactions & receives 404 when targeting User B's resources
    txns_a = (await client.get("/v1/transactions", headers=user_a_headers)).json()["items"]
    assert txns_a == []

    patch_attempt = await client.patch(
        f"/v1/transactions/{target_txn_b}",
        headers=user_a_headers,
        json={"category": "Hacked", "bucket": "want"},
    )
    assert patch_attempt.status_code == 404

    process_attempt = await client.post(
        f"/v1/uploads/{upload_b_id}/process",
        headers=user_a_headers,
        json={"inline_text": "FAKE\n10.00"},
    )
    assert process_attempt.status_code == 404


@pytest.mark.asyncio
async def test_gdpr_export_cascade_erasure_and_retention_purge(
    client: AsyncClient,
    user_a_headers: dict[str, str],
    db_session: AsyncSession,
) -> None:
    # Seed consents, bank data, and an uploaded receipt
    await client.post(
        "/v1/consents",
        headers=user_a_headers,
        json={"consent_type": "open_banking", "policy_version": "1.0"},
    )
    link = await client.post(
        "/v1/banking/link-token", headers=user_a_headers, json={"provider": "truelayer"}
    )
    await client.post(
        "/v1/banking/callback",
        headers=user_a_headers,
        json={"code": "gdpr_code", "state": link.json()["state"], "provider": "truelayer"},
    )
    presign = await client.post(
        "/v1/uploads/presign",
        headers=user_a_headers,
        json={
            "filename": "old_receipt.txt",
            "content_type": "text/plain",
            "size_bytes": 120,
            "document_kind": "receipt",
        },
    )
    upload_id = uuid.UUID(presign.json()["upload_id"])
    s3_key = presign.json()["s3_key"]
    await client.put(
        f"/v1/uploads/local-sink/{upload_id}",
        content=b"ALDI UK\nMilk 1.50\nTOTAL 1.50\n",
        headers={"Content-Type": "text/plain"},
    )
    await client.post(f"/v1/uploads/{upload_id}/process", headers=user_a_headers, json={})
    assert s3_key in _dev_memory_bucket

    # GDPR Art. 20 export JSON & CSV
    export_json = await client.get("/v1/users/me/export?format=json", headers=user_a_headers)
    assert export_json.status_code == 200
    bundle = export_json.json()
    assert len(bundle["consents"]) == 1
    assert len(bundle["transactions"]) >= 10
    assert "encrypted_tokens" not in str(bundle)

    export_csv = await client.get("/v1/users/me/export?format=csv", headers=user_a_headers)
    assert export_csv.status_code == 200
    assert "txn_date,merchant,amount" in export_csv.text

    # Retention worker purges raw image after 30 days while keeping receipt_line_items
    receipt = (await db_session.execute(select(Receipt).where(Receipt.id == upload_id))).scalar_one()
    receipt.created_at = datetime.now(timezone.utc) - timedelta(days=45)
    await db_session.commit()

    purged = await purge_expired_receipt_images(
        db_session, storage=get_storage_service(), retention_days=30
    )
    assert purged == 1
    assert s3_key not in _dev_memory_bucket
    line_items = (
        await db_session.execute(
            select(ReceiptLineItem).where(ReceiptLineItem.receipt_id == upload_id)
        )
    ).scalars().all()
    assert len(line_items) == 1

    # Re-insert a fresh file and verify full GDPR Art. 17 cascade erasure
    storage = get_storage_service()
    fresh_key = "users/test/fresh.txt"
    storage.put_object_bytes(fresh_key, b"temp", "text/plain")
    receipt.s3_key = fresh_key
    receipt.image_purged_at = None
    await db_session.commit()

    erase = await client.delete("/v1/users/me", headers=user_a_headers)
    assert erase.status_code == 200
    assert erase.json()["status"] == "erased"
    assert fresh_key not in _dev_memory_bucket

    remaining_txns = (await db_session.execute(select(Transaction))).scalars().all()
    assert remaining_txns == []
