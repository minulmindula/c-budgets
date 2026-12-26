"""Real-time insights, alerts, recurring charges, and citation-backed AI tip schemas."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import MoneyStr


class PaceAlert(BaseModel):
    category: str
    monthly_limit: MoneyStr
    spent_so_far: MoneyStr
    month_elapsed_pct: str
    budget_used_pct: str
    message: str
    transaction_ids: list[uuid.UUID] = Field(default_factory=list)


class AnomalyAlert(BaseModel):
    category: str
    current_month_spend: MoneyStr
    rolling_3m_avg: MoneyStr
    delta: MoneyStr
    message: str
    transaction_ids: list[uuid.UUID] = Field(default_factory=list)


class RecurringCharge(BaseModel):
    merchant: str
    category: str
    current_amount: MoneyStr
    previous_amount: MoneyStr
    cadence_days: int
    last_date: date
    next_expected_date: date
    price_increased: bool
    price_delta: MoneyStr
    transaction_ids: list[uuid.UUID] = Field(default_factory=list)


class SafeToSaveSummary(BaseModel):
    currency: str = "GBP"
    current_balance: MoneyStr
    upcoming_recurring_bills: MoneyStr
    safe_pool: MoneyStr
    days_remaining_in_month: int
    daily_safe_to_spend: MoneyStr
    suggested_safe_to_save: MoneyStr


class BucketSplitSummary(BaseModel):
    need_total: MoneyStr
    want_total: MoneyStr
    save_total: MoneyStr
    total_spend: MoneyStr
    need_pct: str
    want_pct: str
    save_pct: str


class SavingTip(BaseModel):
    id: str
    title: str
    recommendation: str
    estimated_monthly_saving: MoneyStr
    severity: Literal["info", "warning", "high"] = "info"
    source: Literal["zero_retention_llm", "deterministic_coach"] = "deterministic_coach"
    transaction_ids: list[uuid.UUID] = Field(default_factory=list)


class MonthlySummary(BaseModel):
    period_month: str
    total_income: MoneyStr
    total_transfers_in: MoneyStr
    total_expenses: MoneyStr
    net_cash_flow: MoneyStr


class CategorySpendItem(BaseModel):
    category: str
    bucket: str
    total: MoneyStr
    pct_of_spend: str
    transaction_count: int
    transaction_ids: list[uuid.UUID] = Field(default_factory=list)


class CreditTip(BaseModel):
    id: str
    title: str
    recommendation: str
    impact: Literal["high", "medium", "low"] = "medium"
    transaction_ids: list[uuid.UUID] = Field(default_factory=list)


class CreditHealthSummary(BaseModel):
    score: int
    max_score: int = 999
    rating: str
    source: str = "estimated_from_open_banking"
    credit_card_count: int
    total_credit_balance: MoneyStr
    total_credit_limit: MoneyStr
    utilization_pct: str
    provider_note: str


class InsightsBundle(BaseModel):
    as_of: date
    period_month: str = ""
    pii_redacted: bool = True
    monthly_summary: MonthlySummary
    category_breakdown: list[CategorySpendItem] = Field(default_factory=list)
    credit_health: CreditHealthSummary | None = None
    credit_tips: list[CreditTip] = Field(default_factory=list)
    safe_to_save: SafeToSaveSummary
    bucket_split: BucketSplitSummary
    pace_alerts: list[PaceAlert]
    anomalies: list[AnomalyAlert]
    recurring_charges: list[RecurringCharge]
    saving_tips: list[SavingTip]
