"""OIDC/JWKS authentication verifier + gated local-dev OAuth2/PKCE support."""

from __future__ import annotations

import base64
import hashlib
import secrets
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.db.models import User
from app.db.session import get_db

_bearer_scheme = HTTPBearer(auto_error=False)
_jwk_client_cache: dict[str, PyJWKClient] = {}


@dataclass
class _PKCEAuthCode:
    email: str
    sub: str
    code_challenge: str
    code_challenge_method: str
    expires_at: float


# Ephemeral in-memory store strictly for local dev/testing PKCE flows
_dev_auth_codes: dict[str, _PKCEAuthCode] = {}


def _get_jwk_client(jwks_url: str) -> PyJWKClient:
    if jwks_url not in _jwk_client_cache:
        _jwk_client_cache[jwks_url] = PyJWKClient(jwks_url, cache_keys=True, lifespan=3600)
    return _jwk_client_cache[jwks_url]


def compute_s256_challenge(code_verifier: str) -> str:
    digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def issue_dev_pkce_code(
    *,
    email: str,
    code_challenge: str,
    code_challenge_method: str = "S256",
    sub: str | None = None,
) -> str:
    if code_challenge_method != "S256":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PKCE code_challenge_method=S256 is permitted.",
        )
    code = secrets.token_urlsafe(32)
    subject = sub or f"dev|{hashlib.sha256(email.lower().encode()).hexdigest()[:24]}"
    _dev_auth_codes[code] = _PKCEAuthCode(
        email=email.lower().strip(),
        sub=subject,
        code_challenge=code_challenge,
        code_challenge_method=code_challenge_method,
        expires_at=time.time() + 180,
    )
    return code


def exchange_dev_pkce_code(
    *,
    code: str,
    code_verifier: str,
    settings: Settings,
) -> tuple[str, str, str, str]:
    """Validate PKCE verifier and issue short-lived HS256 dev access/refresh JWTs.

    Returns (access_token, refresh_token, sub, email).
    """
    entry = _dev_auth_codes.pop(code, None)
    if entry is None or entry.expires_at < time.time():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authorization code.",
        )
    expected = compute_s256_challenge(code_verifier)
    if not secrets.compare_digest(expected, entry.code_challenge):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="PKCE code_verifier mismatch.",
        )
    access_token = mint_dev_access_token(sub=entry.sub, email=entry.email, settings=settings)
    refresh_token = mint_dev_refresh_token(sub=entry.sub, email=entry.email, settings=settings)
    return access_token, refresh_token, entry.sub, entry.email


def mint_dev_access_token(*, sub: str, email: str, settings: Settings | None = None) -> str:
    cfg = settings or get_settings()
    if not cfg.is_dev_or_test:
        raise RuntimeError("Dev token minting is strictly disabled outside development/testing.")
    now = datetime.now(timezone.utc)
    payload = {
        "sub": sub,
        "email": email.lower().strip(),
        "iss": cfg.AUTH_ISSUER,
        "aud": cfg.AUTH_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=cfg.ACCESS_TOKEN_TTL_MINUTES)).timestamp()),
        "jti": str(uuid.uuid4()),
        "typ": "access",
    }
    return jwt.encode(payload, cfg.DEV_JWT_SECRET, algorithm="HS256")


def mint_dev_refresh_token(*, sub: str, email: str, settings: Settings | None = None) -> str:
    cfg = settings or get_settings()
    if not cfg.is_dev_or_test:
        raise RuntimeError("Dev token minting is strictly disabled outside development/testing.")
    now = datetime.now(timezone.utc)
    payload = {
        "sub": sub,
        "email": email.lower().strip(),
        "iss": cfg.AUTH_ISSUER,
        "aud": cfg.AUTH_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(days=7)).timestamp()),
        "jti": str(uuid.uuid4()),
        "typ": "refresh",
    }
    return jwt.encode(payload, cfg.DEV_JWT_SECRET, algorithm="HS256")


def decode_and_verify_jwt(token: str, settings: Settings) -> dict[str, Any]:
    """Verify JWT using OIDC JWKS (RS256) in production, or local secret in dev/test."""
    try:
        if settings.AUTH_JWKS_URL:
            jwk_client = _get_jwk_client(settings.AUTH_JWKS_URL)
            signing_key = jwk_client.get_signing_key_from_jwt(token)
            return jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                audience=settings.AUTH_AUDIENCE,
                issuer=settings.AUTH_ISSUER,
                options={"require": ["exp", "sub", "iss", "aud"]},
            )
        if not settings.is_dev_or_test:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="OIDC AUTH_JWKS_URL must be configured in staging/production.",
            )
        return jwt.decode(
            token,
            settings.DEV_JWT_SECRET,
            algorithms=["HS256"],
            audience=settings.AUTH_AUDIENCE,
            issuer=settings.AUTH_ISSUER,
            options={"require": ["exp", "sub", "iss", "aud"]},
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired bearer token.",
        ) from exc


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token.",
        )
    claims = decode_and_verify_jwt(credentials.credentials, settings)
    if claims.get("typ") == "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh tokens cannot be used to access API resources.",
        )
    auth_provider_id = str(claims["sub"])
    email = str(claims.get("email") or f"{auth_provider_id}@users.cbudgets.local").lower()

    result = await db.execute(select(User).where(User.auth_provider_id == auth_provider_id))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(auth_provider_id=auth_provider_id, email=email)
        db.add(user)
        await db.commit()
        await db.refresh(user)
    return user
