"""User profile, GDPR Article 20 portability export, and Article 17 erasure endpoints."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.models import User
from app.db.session import get_db
from app.schemas.auth import UserProfileRead
from app.services.banking import TrueLayerService
from app.services.gdpr import (
    erase_user_data,
    export_transactions_csv,
    export_user_data_json,
)
from app.services.storage import S3StorageService, get_storage_service

router = APIRouter()


@router.get("/users/me", response_model=UserProfileRead, tags=["GDPR & Users"])
async def get_me(current_user: User = Depends(get_current_user)) -> UserProfileRead:
    return UserProfileRead.model_validate(current_user)


@router.get("/users/me/export", tags=["GDPR & Users"])
async def export_my_data(
    format: Literal["json", "csv"] = Query(default="json"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    bundle = await export_user_data_json(db, user=current_user)
    if format == "csv":
        csv_body = export_transactions_csv(bundle)
        return Response(
            content=csv_body,
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="cbudgets-transactions.csv"'},
        )
    return JSONResponse(
        content=bundle,
        headers={"Content-Disposition": 'attachment; filename="cbudgets-gdpr-export.json"'},
    )


@router.delete("/users/me", tags=["GDPR & Users"])
async def delete_my_account(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    storage: S3StorageService = Depends(get_storage_service),
) -> dict:
    summary = await erase_user_data(
        db,
        user_id=current_user.id,
        storage=storage,
        banking=TrueLayerService(),
    )
    return {
        "status": "erased",
        "gdpr_article": "Article 17 - Right to Erasure",
        "summary": summary,
    }
