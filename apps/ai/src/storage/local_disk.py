"""Local-disk storage driver for dev / pilot (no R2 account needed).

Writes alert artefacts under <root>/<alert_id>/<filename> and returns
<public_base>/<alert_id>/<filename>. The FastAPI app mounts public_base
at <root> in main.py, so the URLs work in dev and in the pilot.
"""

from __future__ import annotations

from pathlib import Path


class LocalDiskDriver:
    def __init__(self, root: str | Path, public_base: str):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.public_base = public_base.rstrip("/")

    def upload(
        self,
        alert_id: str,
        filename: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> str:
        folder = self.root / alert_id
        folder.mkdir(parents=True, exist_ok=True)
        (folder / filename).write_bytes(data)
        return f"{self.public_base}/{alert_id}/{filename}"