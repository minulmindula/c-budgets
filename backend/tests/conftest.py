"""Shared async pytest fixtures with isolated SQLite (FKs ON) and test users."""

from __future__ import annotations

import os
from collections.abc import AsyncGenerator

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

os.environ["APP_ENV"] = "testing"
os.environ["AUTH_JWKS_URL"] = ""
os.environ["TRUELAYER_CLIENT_ID"] = ""
os.environ["TRUELAYER_CLIENT_SECRET"] = ""
os.environ["S3_ACCESS_KEY_ID"] = ""
os.environ["S3_SECRET_ACCESS_KEY"] = ""
os.environ["AZURE_DOC_INTEL_ENDPOINT"] = ""
os.environ["ZERO_RETENTION_LLM_URL"] = ""

from app.core.config import get_settings
from app.core.security import mint_dev_access_token
from app.db.base import Base
from app.db.models import User
from app.db.session import get_db
from app.main import create_app
from app.services.storage import _dev_memory_bucket

get_settings.cache_clear()


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    _dev_memory_bucket.clear()
    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    settings = get_settings()
    app = create_app(settings)

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def user_a_headers(db_session: AsyncSession) -> dict[str, str]:
    user = User(auth_provider_id="dev|user_a", email="alice@example.co.uk")
    db_session.add(user)
    await db_session.commit()
    token = mint_dev_access_token(sub=user.auth_provider_id, email=user.email)
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def user_b_headers(db_session: AsyncSession) -> dict[str, str]:
    user = User(auth_provider_id="dev|user_b", email="bob@example.co.uk")
    db_session.add(user)
    await db_session.commit()
    token = mint_dev_access_token(sub=user.auth_provider_id, email=user.email)
    return {"Authorization": f"Bearer {token}"}
