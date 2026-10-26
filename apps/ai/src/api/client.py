"""HTTPS client to the Smartes estate app."""
from __future__ import annotations
import json
import logging
from typing import Any
import httpx
from ..auth.hmac import sign
from ..config import Settings, settings as default_settings

log = logging.getLogger(__name__)

class EstateAppError(RuntimeError):
    """Raised when the estate app returns a non-2xx response."""

class EstateAppClient:
    def __init__(self, settings: Settings | None = None, timeout: float = 10.0, client: httpx.Client | None = None):
        self.settings = settings or default_settings
        self.base_url = self.settings.estate_app_url.rstrip("/")
        self._client = client or httpx.Client(timeout=timeout)
        self._owns_client = client is None

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()

    def fetch_config(self) -> dict[str, Any]:
        url = f"{self.base_url}/api/ai/config"
        r = self._client.get(url, headers=self._auth_headers())
        if r.status_code >= 300:
            raise EstateAppError(f"config fetch failed: HTTP {r.status_code}: {r.text[:200]}")
        return r.json()

    def post_alert(self, alert: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.base_url}/api/ai/alerts"
        body = self._encode(alert)
        headers = {
            **self._auth_headers(),
            "x-ai-signature": sign(body),
            "content-type": "application/json",
        }
        r = self._client.post(url, content=body, headers=headers)
        if r.status_code >= 300:
            raise EstateAppError(f"alert post failed: HTTP {r.status_code}: {r.text[:200]}")
        return r.json()

    def fetch_bytes(self, url: str) -> bytes:
        """Download a file (e.g. an enrolled person's photo). Relative URLs use the estate app base."""
        if url.startswith("/"):
            url = f"{self.base_url}{url}"
        r = self._client.get(url, headers=self._auth_headers())
        if r.status_code >= 300:
            raise EstateAppError(f"download failed: HTTP {r.status_code}: {url}")
        return r.content

    def _auth_headers(self) -> dict[str, str]:
        return {"x-ai-key": self.settings.ai_key}

    @staticmethod
    def _encode(payload: dict[str, Any]) -> bytes:
        return json.dumps(payload, separators=(",", ":")).encode("utf-8")