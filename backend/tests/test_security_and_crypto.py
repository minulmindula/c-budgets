"""Tests for envelope encryption, PII log masking, PKCE auth, and security headers."""

from __future__ import annotations

import os
import secrets

import pytest
from httpx import AsyncClient

from app.core.crypto import DecryptionError, EnvelopeEncryptionService
from app.core.logging import redact_pii_text
from app.core.security import compute_s256_challenge


def test_envelope_encryption_roundtrip_and_tamper_rejection() -> None:
    svc = EnvelopeEncryptionService(os.urandom(32))
    payload = {"access_token": "tl_secret_abc", "refresh_token": "tl_refresh_xyz"}
    aad = "bank_conn:user1:conn1"

    ct = svc.encrypt_json(payload, aad=aad)
    assert ct.startswith("v1:")
    assert "tl_secret_abc" not in ct
    assert svc.decrypt_json(ct, aad=aad) == payload

    # Wrong AAD must fail authentication
    with pytest.raises(DecryptionError):
        svc.decrypt_json(ct, aad="bank_conn:user2:conn1")

    # Tampered ciphertext must fail authentication
    parts = ct.split(":")
    tampered = parts[3][:-2] + ("AA" if not parts[3].endswith("AA") else "BB")
    with pytest.raises(DecryptionError):
        svc.decrypt_json(":".join([parts[0], parts[1], parts[2], tampered]), aad=aad)


def test_pii_log_redaction_masks_uk_financial_identifiers() -> None:
    raw = (
        "User alice@example.co.uk sort_code=20-45-67 acct=12345678 "
        "iban=GB29NWBK60161331926819 Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.abcdefghi.jklmnopqr"
    )
    cleaned = redact_pii_text(raw)
    assert "alice@example.co.uk" not in cleaned
    assert "20-45-67" not in cleaned
    assert "12345678" not in cleaned
    assert "GB29NWBK60161331926819" not in cleaned
    assert "eyJhbGciOiJIUzI1NiJ9" not in cleaned


@pytest.mark.asyncio
async def test_dev_pkce_flow_and_security_headers(client: AsyncClient) -> None:
    verifier = secrets.token_urlsafe(48)
    challenge = compute_s256_challenge(verifier)

    auth_resp = await client.post(
        "/v1/auth/dev/pkce/authorize",
        json={"email": "pkce@example.co.uk", "code_challenge": challenge, "code_challenge_method": "S256"},
    )
    assert auth_resp.status_code == 200
    code = auth_resp.json()["code"]

    # Wrong verifier must fail
    bad_resp = await client.post(
        "/v1/auth/dev/pkce/token",
        json={"code": code, "code_verifier": "x" * 50},
    )
    assert bad_resp.status_code == 401

    # Re-authorize and succeed with matching verifier
    auth_resp2 = await client.post(
        "/v1/auth/dev/pkce/authorize",
        json={"email": "pkce@example.co.uk", "code_challenge": challenge, "code_challenge_method": "S256"},
    )
    tok_resp = await client.post(
        "/v1/auth/dev/pkce/token",
        json={"code": auth_resp2.json()["code"], "code_verifier": verifier},
    )
    assert tok_resp.status_code == 200
    assert tok_resp.headers["Cache-Control"] == "no-store"
    assert tok_resp.headers["X-Content-Type-Options"] == "nosniff"
    assert tok_resp.json()["access_token"]
