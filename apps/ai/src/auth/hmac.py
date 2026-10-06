"""
HMAC-SHA256 signing and verification for outbound alerts.

The AI service signs every alert with the shared HMAC_SECRET so the
estate app can verify the request came from us, not a spoofer.
"""

from __future__ import annotations

import hashlib
import hmac as _hmac

from ..config import settings


def sign(body: bytes) -> str:
    """Hex-encoded HMAC-SHA256 of the raw request body."""
    return _hmac.new(
        settings.hmac_secret.encode("utf-8"),
        body,
        hashlib.sha256,
    ).hexdigest()


def verify_or_raise(body: bytes, signature: str) -> None:
    """Raise ValueError if the signature does not match."""
    expected = sign(body)
    if not _hmac.compare_digest(expected, signature):
        raise ValueError("bad signature")
