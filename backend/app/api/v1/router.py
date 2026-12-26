"""Aggregated v1 API router."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import (
    auth,
    banking,
    budgets,
    categories,
    insights,
    salary_rules,
    transactions,
    uploads,
    users,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(banking.router)
api_router.include_router(uploads.router)
api_router.include_router(transactions.router)
api_router.include_router(categories.router)
api_router.include_router(salary_rules.router)
api_router.include_router(budgets.router)
api_router.include_router(insights.router)
