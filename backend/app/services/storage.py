"""Private encrypted object storage (AWS S3 / Cloudflare R2 / MinIO) with pre-signed URLs."""

from __future__ import annotations

import logging
import re
import uuid
from typing import Protocol

import boto3
from botocore.client import Config as BotoConfig
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import HTTPException, status

from app.core.config import Settings, get_settings

logger = logging.getLogger("cbudgets.storage")

ALLOWED_MIME_TYPES: dict[str, set[str]] = {
    "receipt": {"image/jpeg", "image/png", "image/webp", "application/pdf", "text/plain"},
    "statement": {"application/pdf", "text/csv", "application/vnd.ms-excel"},
}

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


class StorageBackend(Protocol):
    def generate_presigned_put(
        self,
        *,
        s3_key: str,
        content_type: str,
        ttl_seconds: int,
        upload_id: uuid.UUID,
    ) -> tuple[str, dict[str, str]]: ...

    def get_object_bytes(self, s3_key: str) -> bytes: ...

    def put_object_bytes(self, s3_key: str, data: bytes, content_type: str) -> None: ...

    def delete_object(self, s3_key: str) -> None: ...


class S3StorageService:
    """S3/R2/MinIO storage wrapper enforcing private AES-256 SSE and short-lived URLs."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._internal_client = None
        self._public_client = None
        self._bucket_verified = False

    @property
    def _configured(self) -> bool:
        return bool(
            self._settings.S3_ACCESS_KEY_ID
            and self._settings.S3_SECRET_ACCESS_KEY
            and self._settings.S3_BUCKET_NAME
        )

    def _make_client(self, endpoint_url: str | None):
        config = (
            BotoConfig(signature_version="s3v4", s3={"addressing_style": "path"})
            if endpoint_url
            else BotoConfig(signature_version="s3v4")
        )
        kwargs: dict = {
            "region_name": self._settings.AWS_REGION,
            "aws_access_key_id": self._settings.S3_ACCESS_KEY_ID,
            "aws_secret_access_key": self._settings.S3_SECRET_ACCESS_KEY,
            "config": config,
        }
        if endpoint_url:
            kwargs["endpoint_url"] = endpoint_url
        return boto3.client("s3", **kwargs)

    def ensure_bucket_exists(self) -> None:
        if not self._configured or not self._settings.S3_ENDPOINT_URL or self._bucket_verified:
            return
        client = self._get_internal()
        bucket = self._settings.S3_BUCKET_NAME
        try:
            client.head_bucket(Bucket=bucket)
        except ClientError as exc:
            error_code = str(exc.response.get("Error", {}).get("Code", ""))
            if error_code in {"404", "NoSuchBucket", "NotFound"}:
                create_kwargs: dict = {"Bucket": bucket}
                if self._settings.AWS_REGION != "us-east-1":
                    create_kwargs["CreateBucketConfiguration"] = {
                        "LocationConstraint": self._settings.AWS_REGION
                    }
                client.create_bucket(**create_kwargs)
                logger.info("Created private S3 bucket '%s' in %s.", bucket, self._settings.AWS_REGION)
            else:
                raise
        self._bucket_verified = True

    def _get_internal(self):
        if self._internal_client is None:
            self._internal_client = self._make_client(self._settings.S3_ENDPOINT_URL or None)
        return self._internal_client

    def _get_public(self):
        if self._public_client is None:
            public_ep = (
                self._settings.S3_PUBLIC_ENDPOINT_URL
                or self._settings.S3_ENDPOINT_URL
                or None
            )
            self._public_client = self._make_client(public_ep)
        return self._public_client

    def build_user_key(self, user_id: uuid.UUID, upload_id: uuid.UUID, filename: str) -> str:
        safe_name = _SAFE_FILENAME_RE.sub("_", filename).strip("._") or "document"
        return f"users/{user_id}/uploads/{upload_id}/{safe_name}"

    def validate_upload_request(
        self, *, document_kind: str, content_type: str, size_bytes: int
    ) -> None:
        allowed = ALLOWED_MIME_TYPES.get(document_kind, set())
        if content_type.lower() not in allowed:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail=(
                    f"Unsupported MIME type '{content_type}' for {document_kind}. "
                    f"Allowed: {sorted(allowed)}"
                ),
            )
        if size_bytes > self._settings.MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail=f"File exceeds max size of {self._settings.MAX_UPLOAD_BYTES} bytes.",
            )

    def generate_presigned_put(
        self,
        *,
        s3_key: str,
        content_type: str,
        ttl_seconds: int,
        upload_id: uuid.UUID,
    ) -> tuple[str, dict[str, str]]:
        headers = {"Content-Type": content_type}
        if not self._configured:
            if not self._settings.is_dev_or_test:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Object storage credentials are not configured.",
                )
            sink_url = (
                f"{self._settings.PUBLIC_API_BASE_URL}"
                f"{self._settings.API_V1_PREFIX}/uploads/local-sink/{upload_id}"
            )
            return sink_url, headers

        self.ensure_bucket_exists()
        params = {
            "Bucket": self._settings.S3_BUCKET_NAME,
            "Key": s3_key,
            "ContentType": content_type,
        }
        # Only pass SSE header on real AWS S3; local S3 emulators may ignore/skip KMS config.
        if not self._settings.S3_ENDPOINT_URL:
            params["ServerSideEncryption"] = "AES256"
            headers["x-amz-server-side-encryption"] = "AES256"

        url = self._get_public().generate_presigned_url(
            ClientMethod="put_object",
            Params=params,
            ExpiresIn=ttl_seconds,
        )
        return url, headers

    def get_object_bytes(self, s3_key: str) -> bytes:
        if not self._configured:
            return _dev_memory_bucket.get(s3_key, b"")
        try:
            resp = self._get_internal().get_object(
                Bucket=self._settings.S3_BUCKET_NAME, Key=s3_key
            )
            return resp["Body"].read()
        except (BotoCoreError, ClientError) as exc:
            logger.error("Failed reading object from storage: %s", type(exc).__name__)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Uploaded object not found in private storage.",
            ) from exc

    def put_object_bytes(self, s3_key: str, data: bytes, content_type: str) -> None:
        if not self._configured:
            _dev_memory_bucket[s3_key] = data
            return
        self.ensure_bucket_exists()
        self._get_internal().put_object(
            Bucket=self._settings.S3_BUCKET_NAME,
            Key=s3_key,
            Body=data,
            ContentType=content_type,
        )

    def delete_object(self, s3_key: str) -> None:
        if not self._configured:
            _dev_memory_bucket.pop(s3_key, None)
            return
        try:
            self._get_internal().delete_object(Bucket=self._settings.S3_BUCKET_NAME, Key=s3_key)
        except (BotoCoreError, ClientError) as exc:
            logger.warning("Storage delete error (continuing GDPR purge): %s", type(exc).__name__)


# In-memory bucket strictly for local dev/testing when MinIO/S3 isn't configured
_dev_memory_bucket: dict[str, bytes] = {}
_storage_singleton: S3StorageService | None = None


def get_storage_service() -> S3StorageService:
    global _storage_singleton
    if _storage_singleton is None:
        _storage_singleton = S3StorageService()
    return _storage_singleton
