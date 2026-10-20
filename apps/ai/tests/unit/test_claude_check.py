"""Tests for the Claude double-check module."""

import base64
import json
from unittest.mock import AsyncMock, MagicMock, patch

import numpy as np
import pytest

from src.llm.claude_check import double_check, _encode_frame


@pytest.fixture
def fake_snapshots():
    # Create 3 fake black frames
    return [np.zeros((100, 100, 3), dtype=np.uint8) for _ in range(3)]


def test_encode_frame(fake_snapshots):
    b64 = _encode_frame(fake_snapshots[0])
    assert isinstance(b64, str)
    assert len(b64) > 0
    # Decode it to verify it's valid base64
    raw = base64.b64decode(b64)
    assert raw.startswith(b"\xff\xd8")  # JPEG magic bytes


@pytest.mark.asyncio
@patch("src.llm.claude_check.anthropic.AsyncAnthropic")
async def test_double_check_success(mock_anthropic, fake_snapshots, monkeypatch):
    # Force a fake API key so the function proceeds
    from src.config import settings
    monkeypatch.setattr(settings, "anthropic_api_key", "fake-key", raising=False)

    # Mock the Claude response
    mock_client = MagicMock()
    mock_response = MagicMock()

    # Fake Claude returning perfect JSON
    fake_json = {
        "verdict": "confirm",
        "description": "Man climbing the back wall.",
        "confidence": 0.88
    }
    mock_response.content = [
        MagicMock(text=json.dumps(fake_json))
    ]

    mock_client.messages.create = AsyncMock(return_value=mock_response)
    mock_anthropic.return_value = mock_client

    # Run the function
    result = await double_check(
        snapshots=fake_snapshots,
        behaviour="FENCE_CLIMB",
        zone="Back wall",
        time_str="01:16 AM"
    )

    # Assertions
    assert result["verdict"] == "confirm"
    assert result["description"] == "Man climbing the back wall."
    assert result["confidence"] == 0.88

    # Verify Claude was called
    mock_client.messages.create.assert_called_once()


@pytest.mark.asyncio
async def test_double_check_no_api_key(fake_snapshots, monkeypatch):
    # Force API key to be None
    from src.config import settings
    monkeypatch.setattr(settings, "anthropic_api_key", None, raising=False)

    result = await double_check(
        snapshots=fake_snapshots,
        behaviour="FENCE_CLIMB"
    )

    assert result["verdict"] == "unsure"
    assert "skipped" in result["description"]


@pytest.mark.asyncio
@patch("src.llm.claude_check.anthropic.AsyncAnthropic")
async def test_double_check_api_failure(mock_anthropic, fake_snapshots, monkeypatch):
    from src.config import settings
    monkeypatch.setattr(settings, "anthropic_api_key", "fake-key", raising=False)

    # Mock Claude throwing an exception
    mock_client = MagicMock()
    mock_client.messages.create = AsyncMock(side_effect=Exception("API timeout"))
    mock_anthropic.return_value = mock_client

    result = await double_check(
        snapshots=fake_snapshots,
        behaviour="FENCE_CLIMB"
    )

    assert result["verdict"] == "unsure"
    assert "API error" in result["description"]