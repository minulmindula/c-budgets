"""PII-redacted AI Saving Coach with verifiable transaction_id citations.

NEVER sends names, emails, sort codes, account numbers, IBANs, or raw receipt images
to external LLMs. Only pre-computed anonymized category summaries cross the boundary.
"""

from __future__ import annotations

import json
import logging
import re
import uuid
from decimal import Decimal
from typing import Any

import httpx

from app.core.config import Settings, get_settings
from app.schemas.insights import (
    AnomalyAlert,
    BucketSplitSummary,
    PaceAlert,
    RecurringCharge,
    SafeToSaveSummary,
    SavingTip,
)

logger = logging.getLogger("cbudgets.ai_coach")

_PII_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("uk_sort_code", re.compile(r"\b\d{2}-\d{2}-\d{2}\b")),
    ("uk_account_number", re.compile(r"(?<!\d)\d{8}(?!\d)")),
    ("iban", re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b")),
    ("uuid", re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)),
]


class PIILeakError(ValueError):
    """Raised if outbound AI context fails the zero-PII security guardrail."""


def assert_no_pii(payload_text: str) -> None:
    for label, pattern in _PII_PATTERNS:
        if pattern.search(payload_text):
            raise PIILeakError(f"Outbound AI context blocked: detected potential {label}.")


def build_redacted_context(
    *,
    bucket_split: BucketSplitSummary,
    pace_alerts: list[PaceAlert],
    anomalies: list[AnomalyAlert],
    recurring_charges: list[RecurringCharge],
    safe_to_save: SafeToSaveSummary,
) -> tuple[dict[str, Any], dict[str, list[uuid.UUID]]]:
    """Build strictly anonymized summary + server-only citation index."""
    citations: dict[str, list[uuid.UUID]] = {}
    findings: list[dict[str, str]] = []

    for idx, pace in enumerate(pace_alerts):
        key = f"pace_{idx}"
        citations[key] = pace.transaction_ids
        findings.append(
            {
                "key": key,
                "type": "pace_overspend",
                "category": pace.category,
                "budget_used_pct": pace.budget_used_pct,
                "month_elapsed_pct": pace.month_elapsed_pct,
                "spent": str(pace.spent_so_far),
                "limit": str(pace.monthly_limit),
            }
        )

    for idx, anom in enumerate(anomalies):
        key = f"anomaly_{idx}"
        citations[key] = anom.transaction_ids
        findings.append(
            {
                "key": key,
                "type": "spending_anomaly",
                "category": anom.category,
                "current": str(anom.current_month_spend),
                "rolling_3m_avg": str(anom.rolling_3m_avg),
                "delta": str(anom.delta),
            }
        )

    for idx, rec in enumerate(recurring_charges):
        if not rec.price_increased:
            continue
        key = f"price_hike_{idx}"
        citations[key] = rec.transaction_ids
        findings.append(
            {
                "key": key,
                "type": "subscription_price_increase",
                "category": rec.category,
                "previous_amount": str(rec.previous_amount),
                "current_amount": str(rec.current_amount),
                "delta": str(rec.price_delta),
            }
        )

    context: dict[str, Any] = {
        "currency": safe_to_save.currency,
        "bucket_percentages": {
            "need": bucket_split.need_pct,
            "want": bucket_split.want_pct,
            "save": bucket_split.save_pct,
        },
        "safe_pool": str(safe_to_save.safe_pool),
        "suggested_safe_to_save": str(safe_to_save.suggested_safe_to_save),
        "findings": findings,
    }

    serialized = json.dumps(context)
    assert_no_pii(serialized)
    return context, citations


class AICoachService:
    """Translates deterministic backend math into verifiable natural-language saving tips."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    @property
    def _llm_configured(self) -> bool:
        return bool(
            self._settings.ZERO_RETENTION_LLM_URL and self._settings.ZERO_RETENTION_LLM_API_KEY
        )

    async def generate_tips(
        self,
        *,
        bucket_split: BucketSplitSummary,
        pace_alerts: list[PaceAlert],
        anomalies: list[AnomalyAlert],
        recurring_charges: list[RecurringCharge],
        safe_to_save: SafeToSaveSummary,
    ) -> list[SavingTip]:
        context, citations = build_redacted_context(
            bucket_split=bucket_split,
            pace_alerts=pace_alerts,
            anomalies=anomalies,
            recurring_charges=recurring_charges,
            safe_to_save=safe_to_save,
        )

        if self._llm_configured:
            try:
                return await self._call_zero_retention_llm(context, citations)
            except Exception as exc:
                logger.warning("Zero-retention LLM unavailable, using deterministic coach: %s", type(exc).__name__)

        return self._deterministic_tips(
            pace_alerts=pace_alerts,
            anomalies=anomalies,
            recurring_charges=recurring_charges,
            safe_to_save=safe_to_save,
            citations=citations,
        )

    async def _call_zero_retention_llm(
        self,
        context: dict[str, Any],
        citations: dict[str, list[uuid.UUID]],
    ) -> list[SavingTip]:
        system_prompt = (
            "You are a concise UK personal budgeting coach. Given anonymized category findings, "
            "return a JSON object {\"tips\": [{\"key\": \"...\", \"title\": \"...\", "
            "\"recommendation\": \"...\", \"estimated_monthly_saving\": \"12.34\", "
            "\"severity\": \"info|warning|high\"}]}. Do not invent numbers."
        )
        payload = {
            "model": self._settings.ZERO_RETENTION_LLM_MODEL,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(context)},
            ],
        }
        # Extra guardrail: verify full outbound payload contains zero PII
        assert_no_pii(json.dumps(context))
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                self._settings.ZERO_RETENTION_LLM_URL,
                headers={"Authorization": f"Bearer {self._settings.ZERO_RETENTION_LLM_API_KEY}"},
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            raw_content = data["choices"][0]["message"]["content"]
            parsed = json.loads(raw_content)

        tips: list[SavingTip] = []
        for idx, item in enumerate(parsed.get("tips", [])):
            key = str(item.get("key", f"llm_{idx}"))
            tips.append(
                SavingTip(
                    id=f"tip-{key}",
                    title=str(item["title"]),
                    recommendation=str(item["recommendation"]),
                    estimated_monthly_saving=Decimal(str(item.get("estimated_monthly_saving", "0.00"))).quantize(
                        Decimal("0.01")
                    ),
                    severity=item.get("severity", "info"),
                    source="zero_retention_llm",
                    transaction_ids=citations.get(key, []),
                )
            )
        return tips

    def _deterministic_tips(
        self,
        *,
        pace_alerts: list[PaceAlert],
        anomalies: list[AnomalyAlert],
        recurring_charges: list[RecurringCharge],
        safe_to_save: SafeToSaveSummary,
        citations: dict[str, list[uuid.UUID]],
    ) -> list[SavingTip]:
        tips: list[SavingTip] = []
        for idx, pace in enumerate(pace_alerts):
            est = (pace.spent_so_far * Decimal("0.20")).quantize(Decimal("0.01"))
            tips.append(
                SavingTip(
                    id=f"tip-pace-{idx}",
                    title=f"Slow down {pace.category} pace",
                    recommendation=(
                        f"{pace.message} Trimming discretionary {pace.category.lower()} spend by 20% "
                        f"puts roughly £{est} back toward your savings goal."
                    ),
                    estimated_monthly_saving=est,
                    severity="high",
                    source="deterministic_coach",
                    transaction_ids=citations.get(f"pace_{idx}", []),
                )
            )

        for idx, anom in enumerate(anomalies):
            tips.append(
                SavingTip(
                    id=f"tip-anomaly-{idx}",
                    title=f"{anom.category} spike vs 3-month average",
                    recommendation=(
                        f"{anom.message} Capping next week's spend back toward your rolling average "
                        f"could save £{anom.delta}."
                    ),
                    estimated_monthly_saving=anom.delta,
                    severity="warning",
                    source="deterministic_coach",
                    transaction_ids=citations.get(f"anomaly_{idx}", []),
                )
            )

        for idx, rec in enumerate(recurring_charges):
            if not rec.price_increased:
                continue
            tips.append(
                SavingTip(
                    id=f"tip-price-hike-{idx}",
                    title=f"Recurring price increase: {rec.merchant}",
                    recommendation=(
                        f"{rec.merchant} rose from £{rec.previous_amount} to £{rec.current_amount} "
                        f"(+£{rec.price_delta} every {rec.cadence_days} days). Review your tier or "
                        f"cancel if unused."
                    ),
                    estimated_monthly_saving=rec.price_delta,
                    severity="warning",
                    source="deterministic_coach",
                    transaction_ids=citations.get(f"price_hike_{idx}", []),
                )
            )

        if not tips or safe_to_save.suggested_safe_to_save > Decimal("0.00"):
            tips.append(
                SavingTip(
                    id="tip-safe-to-save",
                    title="Auto-sweep safe-to-save allowance",
                    recommendation=(
                        f"After reserving £{safe_to_save.upcoming_recurring_bills} for upcoming "
                        f"recurring bills, you have £{safe_to_save.safe_pool} safe (£"
                        f"{safe_to_save.daily_safe_to_spend}/day). Moving £"
                        f"{safe_to_save.suggested_safe_to_save} to savings keeps a comfortable buffer."
                    ),
                    estimated_monthly_saving=safe_to_save.suggested_safe_to_save,
                    severity="info",
                    source="deterministic_coach",
                    transaction_ids=[],
                )
            )
        return tips
