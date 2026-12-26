"""Salary transaction name rules (separates Salary Income from normal Transfers In)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.models import SalaryRule, User
from app.db.session import get_db
from app.schemas.categories import (
    SalaryRuleApplyResponse,
    SalaryRuleCreateRequest,
    SalaryRuleRead,
)
from app.services.categories import reclassify_positive_transactions
from app.services.categorization import normalize_merchant

router = APIRouter()


@router.get("/salary-rules", response_model=list[SalaryRuleRead], tags=["Income & Salary Rules"])
async def list_salary_rules(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[SalaryRuleRead]:
    rows = (
        await db.execute(
            select(SalaryRule)
            .where(SalaryRule.user_id == current_user.id)
            .order_by(SalaryRule.created_at.desc())
        )
    ).scalars().all()
    return [SalaryRuleRead.model_validate(r) for r in rows]


@router.post(
    "/salary-rules",
    response_model=SalaryRuleApplyResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Income & Salary Rules"],
)
async def upsert_salary_rule(
    body: SalaryRuleCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SalaryRuleApplyResponse:
    pattern = normalize_merchant(body.merchant_name)
    rule = (
        await db.execute(
            select(SalaryRule).where(
                SalaryRule.user_id == current_user.id,
                SalaryRule.merchant_pattern == pattern,
            )
        )
    ).scalar_one_or_none()
    if rule is None:
        rule = SalaryRule(
            user_id=current_user.id,
            merchant_pattern=pattern,
            display_name=body.merchant_name.strip(),
        )
        db.add(rule)
        await db.flush()
    else:
        rule.display_name = body.merchant_name.strip()

    to_income = 0
    to_transfer = 0
    if body.reclassify_existing:
        to_income, to_transfer = await reclassify_positive_transactions(
            db, user_id=current_user.id
        )

    await db.commit()
    await db.refresh(rule)
    return SalaryRuleApplyResponse(
        rule=SalaryRuleRead.model_validate(rule),
        reclassified_to_income=to_income,
        reclassified_to_transfer=to_transfer,
    )


@router.delete("/salary-rules/{rule_id}", tags=["Income & Salary Rules"])
async def delete_salary_rule(
    rule_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str | int]:
    rule = (
        await db.execute(
            select(SalaryRule).where(
                SalaryRule.id == rule_id,
                SalaryRule.user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if rule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Salary rule not found.")
    await db.delete(rule)
    await db.flush()
    to_income, to_transfer = await reclassify_positive_transactions(db, user_id=current_user.id)
    await db.commit()
    return {
        "status": "deleted",
        "reclassified_to_income": to_income,
        "reclassified_to_transfer": to_transfer,
    }
