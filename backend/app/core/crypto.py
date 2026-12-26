"""Envelope encryption service (AES-256-GCM) for Open Banking tokens.

Format stored in PostgreSQL:
    v1:<b64(dek_nonce || wrapped_dek_ct)>:<b64(data_nonce)>:<b64(data_ct)>

In production, replace local KEK wrapping with AWS KMS (`eu-west-2`) or
Azure Key Vault (`uksouth`) `GenerateDataKey` / `Decrypt` API calls.
"""

from __future__ import annotations

import base64
import json
import os
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings

ENVELOPE_VERSION = "v1"
_NONCE_LEN = 12
_DEK_LEN = 32


class DecryptionError(ValueError):
    """Raised when ciphertext is malformed, version-mismatched, or tampered."""


class EnvelopeEncryptionService:
    """Two-tier envelope encryption using a 256-bit KEK to wrap per-record DEKs."""

    def __init__(self, kek_bytes: bytes | None = None) -> None:
        self._kek = kek_bytes if kek_bytes is not None else get_settings().kek_bytes
        if len(self._kek) != 32:
            raise ValueError("KEK must be 32 bytes for AES-256-GCM.")
        self._kek_cipher = AESGCM(self._kek)

    def encrypt_bytes(self, plaintext: bytes, aad: bytes = b"") -> str:
        dek = os.urandom(_DEK_LEN)
        dek_nonce = os.urandom(_NONCE_LEN)
        wrapped_dek = self._kek_cipher.encrypt(dek_nonce, dek, aad or None)

        data_nonce = os.urandom(_NONCE_LEN)
        data_cipher = AESGCM(dek)
        ciphertext = data_cipher.encrypt(data_nonce, plaintext, aad or None)

        parts = [
            ENVELOPE_VERSION,
            base64.urlsafe_b64encode(dek_nonce + wrapped_dek).decode("ascii"),
            base64.urlsafe_b64encode(data_nonce).decode("ascii"),
            base64.urlsafe_b64encode(ciphertext).decode("ascii"),
        ]
        return ":".join(parts)

    def decrypt_bytes(self, envelope: str, aad: bytes = b"") -> bytes:
        try:
            version, wrapped_b64, nonce_b64, ct_b64 = envelope.split(":")
        except ValueError as exc:
            raise DecryptionError("Malformed envelope ciphertext.") from exc

        if version != ENVELOPE_VERSION:
            raise DecryptionError(f"Unsupported envelope version: {version}")

        try:
            wrapped_blob = base64.urlsafe_b64decode(wrapped_b64.encode("ascii"))
            dek_nonce, wrapped_dek = wrapped_blob[:_NONCE_LEN], wrapped_blob[_NONCE_LEN:]
            dek = self._kek_cipher.decrypt(dek_nonce, wrapped_dek, aad or None)

            data_nonce = base64.urlsafe_b64decode(nonce_b64.encode("ascii"))
            ciphertext = base64.urlsafe_b64decode(ct_b64.encode("ascii"))
            data_cipher = AESGCM(dek)
            return data_cipher.decrypt(data_nonce, ciphertext, aad or None)
        except (InvalidTag, ValueError) as exc:
            raise DecryptionError("Failed to authenticate or decrypt envelope.") from exc

    def encrypt_json(self, payload: dict[str, Any], aad: str = "") -> str:
        raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
        return self.encrypt_bytes(raw, aad=aad.encode("utf-8") if aad else b"")

    def decrypt_json(self, envelope: str, aad: str = "") -> dict[str, Any]:
        raw = self.decrypt_bytes(envelope, aad=aad.encode("utf-8") if aad else b"")
        return json.loads(raw.decode("utf-8"))
