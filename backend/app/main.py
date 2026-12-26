"""FastAPI application entrypoint for the Secure AI Budgeting App."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.core.middleware import SecurityHeadersMiddleware, SlidingWindowRateLimiter


@asynccontextmanager
async def lifespan(_app: FastAPI):
    configure_logging()
    yield


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    app = FastAPI(
        title=cfg.APP_NAME,
        version="0.1.0",
        description=(
            "UK/EU GDPR-compliant personal budgeting API with Open Banking (TrueLayer), "
            "pre-signed encrypted receipt/statement uploads, deterministic reconciliation, "
            "and PII-redacted citation-backed AI saving tips."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_origin_regex=(
            r"^http://(localhost|127\.0\.0\.1)(:\d+)?$" if cfg.is_dev_or_test else None
        ),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID", "TL-Signature"],
    )
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(SlidingWindowRateLimiter, max_requests_per_minute=cfg.RATE_LIMIT_PER_MINUTE)

    @app.get("/healthz", tags=["Health"])
    async def healthz() -> dict[str, str]:
        return {
            "status": "ok",
            "environment": cfg.APP_ENV,
            "aws_region": cfg.AWS_REGION,
            "azure_ocr_region": cfg.AZURE_DOC_INTEL_REGION,
        }

    app.include_router(api_router, prefix=cfg.API_V1_PREFIX)
    return app


app = create_app()
