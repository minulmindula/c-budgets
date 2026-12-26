"""User-customizable categories CRUD (add & update existing categories)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.models import Category, Transaction, User
from app.db.session import get_db
from app.schemas.categories import (
    CategoryCreateRequest,
    CategoryRead,
    CategoryUpdateRequest,
)
from app.services.categories import ensure_default_categories

router = APIRouter()


@router.get("/categories", response_model=list[CategoryRead], tags=["Categories"])
async def list_categories(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[CategoryRead]:
    cats = await ensure_default_categories(db, user_id=current_user.id)
    return [CategoryRead.model_validate(c) for c in cats]


@router.post(
    "/categories",
    response_model=CategoryRead,
    status_code=status.HTTP_201_CREATED,
    tags=["Categories"],
)
async def create_category(
    body: CategoryCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CategoryRead:
    await ensure_default_categories(db, user_id=current_user.id)
    clean_name = body.name.strip()
    existing = (
        await db.execute(
            select(Category).where(
                Category.user_id == current_user.id,
                Category.name == clean_name,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Category '{clean_name}' already exists.",
        )
    cat = Category(
        user_id=current_user.id,
        name=clean_name,
        bucket=body.bucket,
        is_default=False,
    )
    db.add(cat)
    await db.commit()
    await db.refresh(cat)
    return CategoryRead.model_validate(cat)


@router.patch("/categories/{category_id}", response_model=CategoryRead, tags=["Categories"])
async def update_category(
    category_id: uuid.UUID,
    body: CategoryUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CategoryRead:
    cat = (
        await db.execute(
            select(Category).where(
                Category.id == category_id,
                Category.user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if cat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")

    old_name = cat.name
    if body.name is not None:
        new_name = body.name.strip()
        if new_name != old_name:
            dup = (
                await db.execute(
                    select(Category).where(
                        Category.user_id == current_user.id,
                        Category.name == new_name,
                    )
                )
            ).scalar_one_or_none()
            if dup is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Category '{new_name}' already exists.",
                )
            cat.name = new_name

    if body.bucket is not None:
        cat.bucket = body.bucket

    if body.update_transactions:
        txns = (
            await db.execute(
                select(Transaction).where(
                    Transaction.user_id == current_user.id,
                    Transaction.category == old_name,
                )
            )
        ).scalars().all()
        for txn in txns:
            txn.category = cat.name
            txn.bucket = cat.bucket

    await db.commit()
    await db.refresh(cat)
    return CategoryRead.model_validate(cat)
