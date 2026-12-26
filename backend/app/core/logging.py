"""Structured JSON logging with mandatory PII redaction filter."""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from typing import Any

# Patterns for sensitive UK/EU financial & personal identifiers
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_UK_SORT_CODE_RE = re.compile(r"\b\d{2}-\d{2}-\d{2}\b")
_UK_ACCOUNT_NUM_RE = re.compile(r"(?<!\d)\d{8}(?!\d)")
_IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b")
_BEARER_RE = re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._\-]+")
_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b")
_CARD_RE = re.compile(r"\b(?:\d[ -]*?){13,16}\b")

_SENSITIVE_KEY_NAMES = {
    "authorization",
    "token",
    "access_token",
    "refresh_token",
    "encrypted_tokens",
    "password",
    "secret",
    "sort_code",
    "account_number",
    "iban",
    "email",
    "api_key",
}


def redact_pii_text(text: str) -> str:
    """Mask PII and credentials inside arbitrary strings."""
    redacted = _BEARER_RE.sub(r"\1[REDACTED_TOKEN]", text)
    redacted = _JWT_RE.sub("[REDACTED_JWT]", redacted)
    redacted = _EMAIL_RE.sub("[REDACTED_EMAIL]", redacted)
    redacted = _IBAN_RE.sub("[REDACTED_IBAN]", redacted)
    redacted = _UK_SORT_CODE_RE.sub("[REDACTED_SORT_CODE]", redacted)
    redacted = _CARD_RE.sub("[REDACTED_CARD]", redacted)
    redacted = _UK_ACCOUNT_NUM_RE.sub("[REDACTED_ACCT]", redacted)
    return redacted


def redact_pii_obj(obj: Any) -> Any:
    """Recursively mask PII keys/values in dicts and lists."""
    if isinstance(obj, dict):
        sanitized: dict[str, Any] = {}
        for k, v in obj.items():
            if str(k).lower() in _SENSITIVE_KEY_NAMES:
                sanitized[k] = "[REDACTED]"
            else:
                sanitized[k] = redact_pii_obj(v)
        return sanitized
    if isinstance(obj, list):
        return [redact_pii_obj(item) for item in obj]
    if isinstance(obj, str):
        return redact_pii_text(obj)
    return obj


class PIIRedactionFilter(logging.Filter):
    """Logging filter that guarantees log messages and args contain no raw PII."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_pii_text(record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = redact_pii_obj(record.args)
            elif isinstance(record.args, tuple):
                record.args = tuple(redact_pii_obj(a) for a in record.args)
        return True


class StructuredJSONFormatter(logging.Formatter):
    """Emit structured JSON log entries suitable for CloudWatch / App Insights."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_pii_text(record.getMessage()),
        }
        for attr in ("request_id", "method", "path", "status_code", "duration_ms"):
            if hasattr(record, attr):
                payload[attr] = getattr(record, attr)
        if record.exc_info:
            payload["exception"] = redact_pii_text(self.formatException(record.exc_info))
        return json.dumps(payload, default=str)


def configure_logging(level: str = "INFO") -> None:
    root = logging.getLogger()
    root.setLevel(level)
    handler = logging.StreamHandler()
    handler.setFormatter(StructuredJSONFormatter())
    handler.addFilter(PIIRedactionFilter())
    root.handlers = [handler]
