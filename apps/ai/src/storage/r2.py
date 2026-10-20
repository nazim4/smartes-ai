"""Cloudflare R2 storage driver (S3-compatible, via boto3)."""

from __future__ import annotations

import boto3
from botocore.config import Config as BotoConfig


class R2Driver:
    def __init__(
        self,
        account_id: str | None,
        access_key: str | None,
        secret_key: str | None,
        bucket: str,
        public_base: str,
    ):
        if not all([account_id, access_key, secret_key, bucket]):
            raise ValueError(
                "R2 storage requires R2_ACCOUNT_ID, R2_ACCESS_KEY, "
                "R2_SECRET_KEY, R2_BUCKET"
            )
        endpoint = f"https://{account_id}.r2.cloudflarestorage.com"
        self.bucket = bucket
        self.public_base = public_base.rstrip("/")
        self._client = boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            config=BotoConfig(signature_version="s3v4"),
            region_name="auto",
        )

    def upload(
        self,
        alert_id: str,
        filename: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> str:
        key = f"ai/{alert_id}/{filename}"
        self._client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=data,
            ContentType=content_type,
        )
        if self.public_base:
            return f"{self.public_base}/{key}"
        return key