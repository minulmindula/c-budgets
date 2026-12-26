"""SQLAlchemy declarative base and cross-dialect types."""

from __future__ import annotations

from sqlalchemy import JSON
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


# Use PostgreSQL JSONB in production while staying compatible with SQLite in tests
JSONType = JSON().with_variant(JSONB(), "postgresql")
