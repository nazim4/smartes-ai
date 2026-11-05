"""Integration-ish tests for the PipelineManager alert enrichment."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, patch

import numpy as np
import pytest

from src.config import Settings
from src.orchestrator import PipelineManager


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    return Settings(
        app_env="test",
        estate_app_url="http://127.0.0.1:8765",
        ai_key="dev-key",
        hmac_secret="dev-secret",
        storage_driver="local",
        storage_local_dir=str(tmp_path / "alerts"),
        storage_public_base="http://test/files",
        anthropic_api_key="fake-key",
    )


@pytest.mark.asyncio
async def test_handle_alert_posts_spec_compliant_payload(test_settings: Settings):
    mgr = PipelineManager(test_settings)
    captured: dict = {}

    def fake_post(payload: dict) -> dict:
        captured["payload"] = payload
        return {"ok": True, "received": payload["alertId"]}

    fake_alert = {
        "behaviour": "FENCE_CLIMB",
        "severity": "HIGH",
        "detectedAt": 1728000000.0,  # 2024-10-04T00:00:00Z
        "cameraId": "cam_demo",
        "estateId": "est_demo",
        "zone": "back wall",
        "_snapshots": [
            np.zeros((40, 40, 3), dtype=np.uint8) for _ in range(3)
        ],
    }

    with patch(
        "src.orchestrator.double_check",
        new=AsyncMock(
            return_value={
                "verdict": "confirm",
                "description": "Man climbing the back wall.",
                "confidence": 0.88,
            }
        ),
    ), patch.object(mgr.client, "post_alert", new=fake_post):
        await mgr._handle_alert(fake_alert)

    try:
        p = captured["payload"]
        assert p["behaviour"] == "FENCE_CLIMB"
        assert p["severity"] == "HIGH"
        assert p["estateId"] == "est_demo"
        assert p["cameraId"] == "cam_demo"
        assert p["zone"] == "back wall"
        assert p["aiCheck"] == {"verdict": "confirm", "confidence": 0.88}
        assert p["description"] == "Man climbing the back wall."
        assert p["detectedAt"].startswith("2024-10-04T")
        assert p["clip"] is None
        assert isinstance(p["alertId"], str) and len(p["alertId"]) > 0
        assert len(p["snapshots"]) == 3
        for url in p["snapshots"]:
            assert url.startswith("http://test/files/")
        alert_dir = Path(test_settings.storage_path) / p["alertId"]
        assert alert_dir.is_dir()
        assert (alert_dir / "1.jpg").exists()
        assert "_snapshots" not in p
    finally:
        await mgr.stop()


@pytest.mark.asyncio
async def test_claude_failure_falls_back_to_unsure(test_settings: Settings):
    mgr = PipelineManager(test_settings)
    captured: dict = {}

    def fake_post(payload: dict) -> dict:
        captured["payload"] = payload
        return {"ok": True}

    fake_alert = {
        "behaviour": "LOITERING",
        "severity": "MEDIUM",
        "detectedAt": 1728000000.0,
        "cameraId": "cam_demo",
        "estateId": "est_demo",
        "_snapshots": [],
    }

    with patch(
        "src.orchestrator.double_check",
        new=AsyncMock(side_effect=Exception("boom")),
    ), patch.object(mgr.client, "post_alert", new=fake_post):
        await mgr._handle_alert(fake_alert)

    try:
        p = captured["payload"]
        assert p["aiCheck"]["verdict"] == "unsure"
        assert p["aiCheck"]["confidence"] == 0.0
        assert p["snapshots"] == []
    finally:
        await mgr.stop()


@pytest.mark.asyncio
async def test_camera_count_is_zero_before_start(test_settings: Settings):
    mgr = PipelineManager(test_settings)
    assert mgr.camera_count() == 0
    await mgr.stop()


@pytest.mark.asyncio
async def test_stop_is_idempotent(test_settings: Settings):
    mgr = PipelineManager(test_settings)
    await mgr.stop()
    await mgr.stop()  # must not raise


def test_encode_video_creates_webm():
    from src.orchestrator import _encode_video
    
    # 5 fake 1080p frames
    frames = [np.zeros((1080, 1920, 3), dtype=np.uint8) for _ in range(5)]
    video_bytes = _encode_video(frames, fps=5.0)
    
    # Assert it returned bytes
    assert video_bytes is not None
    assert isinstance(video_bytes, bytes)
    assert len(video_bytes) > 0
    # WebM magic bytes start with EBML header
    assert video_bytes[:4] == b'\x1aE\xdf\xa3'


def test_encode_video_handles_empty():
    from src.orchestrator import _encode_video
    assert _encode_video([]) is None