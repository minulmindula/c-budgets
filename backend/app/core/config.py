"""Application configuration loaded strictly from environment variables."""

from __future__ import annotations

import base64
from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_ENV: Literal["development", "testing", "staging", "production"] = "development"
    APP_NAME: str = "Secure AI Budgeting API"
    API_V1_PREFIX: str = "/v1"
    ALLOWED_ORIGINS: str = "http://localhost:8080,http://localhost:3000,http://127.0.0.1:8080"

    # UK / EU Data Residency Defaults
    AWS_REGION: str = "eu-west-2"
    AZURE_DOC_INTEL_REGION: str = "uksouth"

    # Database
    DATABASE_URL: str = (
        "postgresql+asyncpg://cbudgets:cbudgets_dev_password@localhost:5433/cbudgets"
    )

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Envelope encryption KEK (32 raw bytes, base64 encoded).
    # In production, prefer AWS KMS / Azure Key Vault wrapping keys directly.
    KEK_MASTER_KEY_B64: str = "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY="

    # OIDC / JWKS Auth (Auth0 / Clerk / AWS Cognito compatible)
    AUTH_ISSUER: str = "https://dev.cbudgets.local"
    AUTH_AUDIENCE: str = "https://api.cbudgets.uk"
    AUTH_JWKS_URL: str = ""
    DEV_JWT_SECRET: str = "dev-only-change-me-in-production-min-32-chars"
    ACCESS_TOKEN_TTL_MINUTES: int = 30

    # Object Storage (AWS S3 / Cloudflare R2 / MinIO)
    S3_ENDPOINT_URL: str = ""
    S3_PUBLIC_ENDPOINT_URL: str = ""
    S3_BUCKET_NAME: str = "cbudgets-private-uk"
    S3_ACCESS_KEY_ID: str = ""
    S3_SECRET_ACCESS_KEY: str = ""
    PRESIGN_TTL_SECONDS: int = Field(default=300, ge=60, le=900)
    MAX_UPLOAD_BYTES: int = Field(default=10 * 1024 * 1024, ge=1024, le=25 * 1024 * 1024)

    # Open Banking (TrueLayer UK/EU)
    TRUELAYER_ENV: Literal["sandbox", "live"] = "sandbox"
    TRUELAYER_CLIENT_ID: str = ""
    TRUELAYER_CLIENT_SECRET: str = ""
    TRUELAYER_REDIRECT_URI: str = "cbudgets://oauth/truelayer/callback"
    TRUELAYER_WEBHOOK_SECRET: str = ""

    # Azure Document Intelligence (UK South) & Zero-Retention LLM
    AZURE_DOC_INTEL_ENDPOINT: str = ""
    AZURE_DOC_INTEL_KEY: str = ""
    ZERO_RETENTION_LLM_URL: str = ""
    ZERO_RETENTION_LLM_API_KEY: str = ""
    ZERO_RETENTION_LLM_MODEL: str = "gpt-4o-mini"

    # GDPR Retention & Rate Limiting
    RECEIPT_RETENTION_DAYS: int = Field(default=30, ge=1, le=365)
    RATE_LIMIT_PER_MINUTE: int = Field(default=120, ge=10, le=5000)

    # Public base URL for dev local-sink upload fallback
    PUBLIC_API_BASE_URL: str = "http://localhost:8000"

    @field_validator("KEK_MASTER_KEY_B64")
    @classmethod
    def validate_kek_length(cls, value: str) -> str:
        raw = base64.b64decode(value)
        if len(raw) != 32:
            raise ValueError("KEK_MASTER_KEY_B64 must decode to exactly 32 bytes (AES-256).")
        return value

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    @property
    def is_dev_or_test(self) -> bool:
        return self.APP_ENV in {"development", "testing"}

    @property
    def kek_bytes(self) -> bytes:
        return base64.b64decode(self.KEK_MASTER_KEY_B64)


@lru_cache
def get_settings() -> Settings:
    return Settings()
