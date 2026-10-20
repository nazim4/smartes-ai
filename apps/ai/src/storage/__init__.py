"""Snapshot + clip storage: local disk (dev/pilot) or Cloudflare R2 (prod)."""

from __future__ import annotations

from typing import Protocol

from ..config import Settings


class Storage(Protocol):
    """Upload bytes and get back a public URL."""

    def upload(
        self,
        alert_id: str,
        filename: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> str: ...


def make_storage(settings: Settings) -> Storage:
    """Build the storage driver named by settings.storage_driver."""
    driver = settings.storage_driver.lower()

    if driver == "local":
        from .local_disk import LocalDiskDriver

        return LocalDiskDriver(
            root=settings.storage_path,
            public_base=settings.storage_public_base,
        )

    if driver == "r2":
        from .r2 import R2Driver

        return R2Driver(
            account_id=settings.r2_account_id,
            access_key=settings.r2_access_key,
            secret_key=settings.r2_secret_key,
            bucket=settings.r2_bucket,
            public_base=settings.r2_public_base,
        )

    raise ValueError(
        f"unknown STORAGE_DRIVER={driver!r} (expected 'local' or 'r2')"
    )