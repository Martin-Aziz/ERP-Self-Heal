from __future__ import annotations

import io
import os
import uuid

from app.core.config import settings

try:
    import boto3
    from botocore.client import Config
except Exception:  # pragma: no cover
    boto3 = None
    Config = None


class S3DocStore:
    """S3-style document store.

    MVP uses MinIO (S3 compatible) via docker-compose.
    """

    def __init__(self) -> None:
        self._bucket = settings.s3_bucket
        self._local_root = os.environ.get("DOCSTORE_LOCAL_ROOT", "/tmp/erp-self-heal-docstore")

        self._client = None
        if settings.s3_endpoint_url and boto3 is not None:
            self._client = boto3.client(
                "s3",
                endpoint_url=settings.s3_endpoint_url,
                aws_access_key_id=settings.s3_access_key_id,
                aws_secret_access_key=settings.s3_secret_access_key,
                config=Config(signature_version="s3v4"),
                region_name="us-east-1",
            )

    def ensure_bucket(self) -> None:
        if self._client is None:
            os.makedirs(self._local_root, exist_ok=True)
            return
        try:
            self._client.head_bucket(Bucket=self._bucket)
        except Exception:
            self._client.create_bucket(Bucket=self._bucket)

    def put_bytes(self, *, content: bytes, filename: str, content_type: str | None = None) -> str:
        self.ensure_bucket()
        key = f"uploads/{uuid.uuid4().hex}/{filename}"
        if self._client is None:
            path = os.path.join(self._local_root, key)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(content)
            return key

        extra = {}
        if content_type:
            extra["ContentType"] = content_type
        self._client.put_object(Bucket=self._bucket, Key=key, Body=io.BytesIO(content), **extra)
        return key

    def get_bytes(self, key: str) -> bytes:
        if self._client is None:
            path = os.path.join(self._local_root, key)
            with open(path, "rb") as f:
                return f.read()
        obj = self._client.get_object(Bucket=self._bucket, Key=key)
        return obj["Body"].read()

