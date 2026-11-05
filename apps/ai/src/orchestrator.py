"""Orchestrator: config -> cameras -> pipeline -> Claude -> storage -> estate app.

Runs one background thread per camera (blocking FrameReader + YOLO + rules)
and one async consumer that enriches alerts (Claude + uploads) and posts
them to the estate app. The pipeline hands us raw alerts; we stamp an
alertId, ISO detectedAt, Claude verdict/description, snapshot URLs, and
send to POST /api/ai/alerts.

Each config poll also syncs every estate's face gallery (enrolled
residents/staff) so cameras can label people as known or unknown.
"""

from __future__ import annotations

import asyncio
import logging
import os
import tempfile
import threading
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Optional

import cv2
import numpy as np

from .api.client import EstateAppClient, EstateAppError
from .behaviours.base import CameraCtx, EstateCtx
from .config import Settings
from .faces.engine import FaceEngine
from .faces.gallery import FaceGallery
from .faces.identity import TrackIdentities
from .llm.claude_check import double_check
from .pipeline import CameraPipeline
from .storage import Storage, make_storage
from .vision.frame_reader import FrameReader, redact
from .vision.tracker import Tracker

log = logging.getLogger(__name__)


class PipelineManager:
    """Owns all per-camera workers and the async alert consumer."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.client = EstateAppClient(settings=settings)
        self.storage: Storage = make_storage(settings)

        self._cameras: dict[str, _CameraWorker] = {}
        self._galleries: dict[str, FaceGallery] = {}
        self._face_engine: Optional[FaceEngine] = None
        self._face_engine_failed = False
        self._alert_queue: asyncio.Queue[dict] = asyncio.Queue()
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._config_task: Optional[asyncio.Task] = None
        self._consumer_task: Optional[asyncio.Task] = None
        self._stop = asyncio.Event()

    # --- lifecycle -----------------------------------------------------------

    async def start(self) -> None:
        self._loop = asyncio.get_running_loop()
        self._stop.clear()
        self._consumer_task = asyncio.create_task(self._consume_alerts())
        self._config_task = asyncio.create_task(self._config_loop())
        log.info("PipelineManager started")

    async def stop(self) -> None:
        self._stop.set()
        for task in (self._config_task, self._consumer_task):
            if task is not None and not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        for worker in self._cameras.values():
            worker.stop()
        self._cameras.clear()
        self.client.close()
        self._config_task = None
        self._consumer_task = None
        log.info("PipelineManager stopped")

    def camera_count(self) -> int:
        return len(self._cameras)

    def camera_ids(self) -> list[str]:
        return list(self._cameras)

    def live_jpeg(self, camera_id: str) -> Optional[bytes]:
        worker = self._cameras.get(camera_id)
        return worker.pipeline.live_jpeg() if worker is not None else None

    # --- config reload -------------------------------------------------------

    async def _config_loop(self) -> None:
        while not self._stop.is_set():
            try:
                cfg = await asyncio.to_thread(self.client.fetch_config)
                await self._reconcile(cfg)
            except EstateAppError as exc:
                log.error("config fetch failed: %s", exc)
            except Exception as exc:
                log.exception("config loop error: %s", exc)

            try:
                await asyncio.wait_for(
                    self._stop.wait(), timeout=self.settings.config_poll_seconds
                )
            except asyncio.TimeoutError:
                pass

    async def _reconcile(self, cfg: dict) -> None:
        wanted: dict[str, tuple[CameraCtx, EstateCtx, Optional[str]]] = {}
        for estate in cfg.get("estates", []):
            estate_ctx = EstateCtx(
                estate_id=estate["estateId"],
                night_hours=estate.get(
                    "nightHours", {"from": "22:00", "to": "05:30"}
                ),
            )
            await self._sync_gallery(estate["estateId"], estate.get("people", []))
            for cam in estate.get("cameras", []):
                camera_ctx = CameraCtx(
                    camera_id=cam["cameraId"],
                    zones=cam.get("zones", []),
                    face_recognition=bool(cam.get("faceRecognition", True)),
                )
                wanted[cam["cameraId"]] = (
                    camera_ctx,
                    estate_ctx,
                    cam.get("streamUrl"),
                )

        for cam_id in list(self._cameras.keys()):
            if cam_id not in wanted:
                log.info("camera removed: %s", cam_id)
                self._cameras.pop(cam_id).stop()

        for cam_id, (camera, estate, stream_url) in wanted.items():
            if cam_id in self._cameras:
                continue
            if not stream_url:
                log.warning("camera %s has no streamUrl, skipping", cam_id)
                continue
            worker = _CameraWorker(
                camera=camera,
                estate=estate,
                stream_url=stream_url,
                settings=self.settings,
                on_alert=self._push_alert_from_thread,
                identities=self._identities_for(camera, estate),
            )
            worker.start()
            self._cameras[cam_id] = worker
            log.info("camera started: %s (%s)", cam_id, redact(stream_url))

    # --- face recognition ----------------------------------------------------

    def _engine(self) -> Optional[FaceEngine]:
        """Load the face models once. If that fails, run without faces."""
        if self._face_engine is None and not self._face_engine_failed:
            try:
                self._face_engine = FaceEngine(self.settings.models_path)
            except Exception as exc:
                self._face_engine_failed = True
                log.error("face recognition disabled, model load failed: %s", exc)
        return self._face_engine

    async def _sync_gallery(self, estate_id: str, people: list[dict]) -> None:
        if not self.settings.face_recognition:
            return
        gallery = self._galleries.setdefault(estate_id, FaceGallery())
        engine = await asyncio.to_thread(self._engine)
        if engine is None:
            return
        try:
            await asyncio.to_thread(
                gallery.sync, people, self._load_photo, engine.embed_largest
            )
        except Exception as exc:
            log.exception("face gallery sync failed for %s: %s", estate_id, exc)

    def _load_photo(self, url: str) -> Optional[np.ndarray]:
        try:
            data = self.client.fetch_bytes(url)
        except Exception as exc:
            log.warning("photo download failed: %s", exc)
            return None
        arr = np.frombuffer(data, dtype=np.uint8)
        return cv2.imdecode(arr, cv2.IMREAD_COLOR)

    def _identities_for(
        self, camera: CameraCtx, estate: EstateCtx
    ) -> Optional[TrackIdentities]:
        if not (self.settings.face_recognition and camera.face_recognition):
            return None
        engine = self._face_engine
        gallery = self._galleries.get(estate.estate_id)
        if engine is None or gallery is None:
            return None
        return TrackIdentities(gallery, engine.embed_person)

    # --- alert pipeline ------------------------------------------------------

    def _push_alert_from_thread(self, alert: dict) -> None:
        if self._loop is None:
            return
        self._loop.call_soon_threadsafe(self._alert_queue.put_nowait, alert)

    async def _consume_alerts(self) -> None:
        while not self._stop.is_set():
            try:
                alert = await asyncio.wait_for(self._alert_queue.get(), timeout=1.0)
            except asyncio.TimeoutError:
                continue
            try:
                await self._handle_alert(alert)
            except Exception as exc:
                log.exception("alert handling failed: %s", exc)

    async def _handle_alert(self, alert: dict) -> None:
        alert_id = str(uuid.uuid4())
        snapshots: list[np.ndarray] = list(alert.pop("_snapshots", []))
        clip_frames: list[np.ndarray] = list(alert.pop("_clip_frames", []))
        ts: float = float(alert.get("detectedAt", 0.0))

        # 1. Claude double-check (may fail; we still post the alert)
        try:
            ai_check = await double_check(
                snapshots=snapshots,
                behaviour=str(alert.get("behaviour", "")),
                zone=str(alert.get("zone") or ""),
                time_str=datetime.fromtimestamp(ts, tz=timezone.utc).strftime(
                    "%H:%M UTC"
                ),
            )
        except Exception as exc:
            log.warning("Claude check failed: %s", exc)
            ai_check = {
                "verdict": "unsure",
                "description": str(alert.get("behaviour", "alert")),
                "confidence": 0.0,
            }

        # 2. Upload snapshots
        urls: list[str] = []
        for i, frame in enumerate(snapshots[:4]):
            jpeg = _encode_jpeg(frame)
            if jpeg is None:
                continue
            try:
                urls.append(
                    await asyncio.to_thread(
                        self.storage.upload,
                        alert_id,
                        f"{i + 1}.jpg",
                        jpeg,
                        "image/jpeg",
                    )
                )
            except Exception as exc:
                log.warning("snapshot upload %d failed: %s", i, exc)

        # 2b. Upload clip
        clip_url = None
        if clip_frames:
            video_bytes = _encode_video(clip_frames)
            if video_bytes:
                try:
                    clip_url = await asyncio.to_thread(
                        self.storage.upload,
                        alert_id,
                        "clip.webm",
                        video_bytes,
                        "video/webm",
                    )
                except Exception as exc:
                    log.warning("clip upload failed: %s", exc)

        # 3. Build the spec payload (build plan page 8)
        payload: dict[str, Any] = {
            "alertId": alert_id,
            "estateId": alert["estateId"],
            "cameraId": alert["cameraId"],
            "behaviour": alert["behaviour"],
            "severity": alert["severity"],
            "detectedAt": datetime.fromtimestamp(
                ts, tz=timezone.utc
            ).isoformat(),
            "description": ai_check["description"],
            "aiCheck": {
                "verdict": ai_check["verdict"],
                "confidence": ai_check["confidence"],
            },
            "snapshots": urls,
            "clip": clip_url,
        }
        if alert.get("zone"):
            payload["zone"] = alert["zone"]
        if alert.get("person"):
            payload["person"] = alert["person"]

        # 4. Post to the estate app
        try:
            resp = await asyncio.to_thread(self.client.post_alert, payload)
            log.info(
                "posted alert %s (%s / %s) -> %s",
                alert_id,
                payload["behaviour"],
                payload["severity"],
                resp,
            )
        except EstateAppError as exc:
            log.error("alert post failed: %s", exc)


def _encode_jpeg(frame: np.ndarray, quality: int = 70) -> Optional[bytes]:
    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        return None
    return buf.tobytes()


def _encode_video(frames: list[np.ndarray], fps: float = 5.0) -> Optional[bytes]:
    if not frames:
        return None
    h, w = frames[0].shape[:2]
    tmp = tempfile.NamedTemporaryFile(suffix=".webm", delete=False)
    tmp_path = tmp.name
    tmp.close()
    try:
        fourcc = cv2.VideoWriter_fourcc(*"vp80")
        out = cv2.VideoWriter(tmp_path, fourcc, fps, (w, h))
        for f in frames:
            out.write(f)
        out.release()
        with open(tmp_path, "rb") as f:
            return f.read()
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


class _CameraWorker:
    """Runs one CameraPipeline on a background thread."""

    def __init__(
        self,
        camera: CameraCtx,
        estate: EstateCtx,
        stream_url: str,
        settings: Settings,
        on_alert: Callable[[dict], None],
        identities: Optional[TrackIdentities] = None,
    ):
        self.camera = camera
        self.estate = estate
        self.stream_url = stream_url
        self.on_alert = on_alert

        self.reader = FrameReader(
            stream_url,
            target_fps=settings.frame_rate,
            name=camera.camera_id,
        )
        self.tracker = Tracker()
        self.pipeline = CameraPipeline(
            camera=camera,
            estate=estate,
            reader=self.reader,
            tracker=self.tracker,
            identities=identities,
        )
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        self.reader.start()
        self._thread = threading.Thread(
            target=self._run,
            name=f"CamWorker[{self.camera.camera_id}]",
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self.reader.stop()
        if self._thread is not None:
            self._thread.join(timeout=5.0)
            self._thread = None

    def _run(self) -> None:
        log.info("worker running for %s", self.camera.camera_id)
        try:
            while not self._stop.is_set():
                for alert in self.pipeline.process_one():
                    try:
                        self.on_alert(alert)
                    except Exception as exc:
                        log.exception("on_alert failed: %s", exc)
        finally:
            log.info("worker stopping for %s", self.camera.camera_id)