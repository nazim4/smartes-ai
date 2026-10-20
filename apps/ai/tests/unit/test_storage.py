"""Tests for the storage drivers."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.config import Settings
from src.storage import make_storage
from src.storage.local_disk import LocalDiskDriver


def test_local_disk_driver_writes_and_returns_url(tmp_path: Path):
    driver = LocalDiskDriver(root=tmp_path, public_base="http://test/files")
    url = driver.upload("abc", "1.jpg", b"hello", "image/jpeg")
    assert url == "http://test/files/abc/1.jpg"
    assert (tmp_path / "abc" / "1.jpg").read_bytes() == b"hello"


def test_make_storage_local(tmp_path: Path):
    settings = Settings(
        storage_driver="local",
        storage_local_dir=str(tmp_path / "alerts"),
    )
    driver = make_storage(settings)
    assert isinstance(driver, LocalDiskDriver)
    assert (tmp_path / "alerts").exists()


def test_make_storage_unknown_driver_raises():
    settings = Settings(storage_driver="bogus")
    with pytest.raises(ValueError, match="STORAGE_DRIVER"):
        make_storage(settings)