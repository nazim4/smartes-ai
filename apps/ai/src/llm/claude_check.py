"""
Claude double-check on flagged alerts.

Takes 3-4 snapshots (numpy arrays) and asks Claude Haiku to verify if the
behaviour is real and write a short plain-English description for security.
"""

from __future__ import annotations

import base64
import json
import logging
from typing import Any

import anthropic
import cv2
import numpy as np

from ..config import settings

log = logging.getLogger(__name__)

MODEL = "claude-haiku-4-5-20251001"

PROMPT = """You are checking a security alert from an estate camera.
Behaviour flagged: {behaviour}. Zone: {zone}. Time: {time}.
Look only at what the person is DOING. Never judge by looks, clothing, age, gender or skin colour.
Reply ONLY with JSON:
{{"verdict": "confirm" | "dismiss" | "unsure",
  "description": "one short sentence for the security guard",
  "confidence": 0.0-1.0}}"""


def _encode_frame(frame: np.ndarray, quality: int = 70) -> str | None:
    """Convert a numpy frame to a base64 JPEG string."""
    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        return None
    return base64.b64encode(buf.tobytes()).decode("ascii")


async def double_check(
    snapshots: list[np.ndarray],
    behaviour: str,
    zone: str = "",
    time_str: str = "",
) -> dict[str, Any]:
    """
    Ask Claude to verify the alert and write a description.

    Returns a dict matching the spec:
        {"verdict": "confirm"|"dismiss"|"unsure",
         "description": "...",
         "confidence": 0.0-1.0}
    """
    if not settings.anthropic_api_key:
        log.warning("No ANTHROPIC_API_KEY set. Skipping Claude double-check.")
        return {
            "verdict": "unsure",
            "description": f"{behaviour} detected (LLM check skipped: no API key)",
            "confidence": 0.0,
        }

    client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)

    # Prepare images
    content = []
    for i, frame in enumerate(snapshots[:4]):   # max 4 snapshots
        b64 = _encode_frame(frame)
        if b64:
            content.append({
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/jpeg",
                    "data": b64,
                },
            })

    if not content:
        log.warning("No valid snapshots to send to Claude.")
        return {
            "verdict": "unsure",
            "description": f"{behaviour} detected (no valid snapshots)",
            "confidence": 0.0,
        }

    # Add the text prompt
    content.append({
        "type": "text",
        "text": PROMPT.format(behaviour=behaviour, zone=zone, time=time_str),
    })

    try:
        response = await client.messages.create(
            model=MODEL,
            max_tokens=150,
            messages=[{"role": "user", "content": content}],
        )

        # Parse JSON reply
        reply_text = response.content[0].text.strip()

        # Sometimes Claude wraps in markdown code blocks despite instructions
        if reply_text.startswith("```json"):
            reply_text = reply_text[7:-3].strip()
        elif reply_text.startswith("```"):
            reply_text = reply_text[3:-3].strip()

        data = json.loads(reply_text)

        # Validate structure
        return {
            "verdict": data.get("verdict", "unsure"),
            "description": data.get("description", f"{behaviour} detected"),
            "confidence": float(data.get("confidence", 0.0)),
        }

    except json.JSONDecodeError:
        log.error("Claude did not return valid JSON: %s", reply_text)
        return {
            "verdict": "unsure",
            "description": f"{behaviour} detected (parse error)",
            "confidence": 0.0,
        }
    except Exception as e:
        log.error("Claude API error: %s", e)
        return {
            "verdict": "unsure",
            "description": f"{behaviour} detected (API error)",
            "confidence": 0.0,
        }