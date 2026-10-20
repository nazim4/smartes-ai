"""
Camera pipeline.

Wires the pieces together:
    FrameReader  ->  Tracker  ->  behaviours

Per camera, holds a rolling history of TrackPoints (last 5 minutes) and
runs the four behaviours against that history on every frame. When a
behaviour fires, an alert dict is returned to the caller.

Coordinate system: TrackPoints store everything as fractions of the
frame (0.0 to 1.0). The behaviours and zones both use fractions, so
resolution changes and zone definitions stay portable.

The pipeline does NOT post alerts anywhere. It hands them to the caller
(the service layer, or the demo tool), which decides what to do.
"""

from __future__ import annotations

import logging
from collections import defaultdict, deque
from typing import Callable, Optional

import numpy as np

from .behaviours import car_door, fence_climb, loitering, restricted_night
from .behaviours.base import (
    COOLDOWN_SECONDS,
    CameraCtx,
    EstateCtx,
    TrackPoint,
)
from .vision.frame_reader import FrameReader
from .vision.tracker import Tracker

log = logging.getLogger(__name__)

RULES = [fence_climb, loitering, car_door, restricted_night]

HISTORY_WINDOW_SEC = 300.0     # keep 5 minutes of track history


class CameraPipeline:
    """Per-camera processing: frames in, alerts out."""

    def __init__(
        self,
        camera: CameraCtx,
        estate: EstateCtx,
        reader: FrameReader,
        tracker: Tracker,
        cooldown_sec: float = COOLDOWN_SECONDS,
    ):
        self.camera = camera
        self.estate = estate
        self.reader = reader
        self.tracker = tracker
        self.cooldown_sec = cooldown_sec

        self.history: dict[int, list[TrackPoint]] = defaultdict(list)
        self.last_alert: dict[str, float] = {}

        self.frames_seen = 0
        self.detections_seen = 0
        self.alerts_emitted = 0

        self._frame_buffer: deque[np.ndarray] = deque(maxlen=50)

    # --- processing ----------------------------------------------------------

    def process_one(self) -> list[dict]:
        """
        Read one frame, run detection/tracking, run the rules.

        Returns a list of alert dicts (empty if nothing fired). Call this
        in a loop; each call blocks up to ~2s waiting for the next frame.
        """
        result = self.reader.read(timeout=2.0)
        if result is None:
            return []

        ts, frame = result
        return self.process_frame(ts, frame)

    def process_frame(self, ts: float, frame: np.ndarray) -> list[dict]:
        """Process one already-read frame. Useful for tests."""
        h, w = frame.shape[:2]
        self._frame_buffer.append(frame.copy())
        tracked, poses = self.tracker.process(frame)
        self.frames_seen += 1
        self._update_history(tracked, poses, ts, w, h)

        hits = []
        for rule_module in RULES:
            hit = rule_module.check(self.history, self.camera, self.estate)
            if hit is None:
                continue
            key = hit["behaviour"]
            if ts - self.last_alert.get(key, 0.0) < self.cooldown_sec:
                continue
            self.last_alert[key] = ts
            hit["detectedAt"] = ts
            hit["cameraId"] = self.camera.camera_id
            hit["estateId"] = self.estate.estate_id
            hit["_snapshots"] = self._snapshot_frames()
            hit["_clip_frames"] = list(self._frame_buffer)
            hits.append(hit)
            self.alerts_emitted += 1
        return hits

    def stop(self) -> None:
        self.reader.stop()

    # --- internal ------------------------------------------------------------

    def _update_history(
        self,
        tracked,
        poses,
        ts: float,
        frame_w: int,
        frame_h: int,
    ) -> None:
        if tracked.tracker_id is None or len(tracked) == 0:
            self._prune(ts)
            return

        fw = max(1, frame_w)
        fh = max(1, frame_h)

        for i, tid in enumerate(tracked.tracker_id):
            tid = int(tid)
            x1, y1, x2, y2 = [float(v) for v in tracked.xyxy[i]]

            # Normalise pixel coords to fractions of the frame
            nx1 = x1 / fw
            ny1 = y1 / fh
            nx2 = x2 / fw
            ny2 = y2 / fh
            cx = (nx1 + nx2) / 2.0
            cy = ny2                         # foot point

            cls = int(tracked.class_id[i])

            kps = poses.get(tid)
            kps_norm = None
            if kps is not None:
                arr = np.asarray(kps, dtype=float).copy()
                arr[:, 0] = arr[:, 0] / fw
                arr[:, 1] = arr[:, 1] / fh
                kps_norm = arr.tolist()

            self.history[tid].append(
                TrackPoint(
                    t=ts,
                    cx=cx,
                    cy=cy,
                    bbox=(nx1, ny1, nx2, ny2),
                    kps=kps_norm,
                    cls=cls,
                )
            )
            self.detections_seen += 1

        self._prune(ts)

    def _snapshot_frames(self) -> list[np.ndarray]:
        """Return up to 4 recent frames for the alert snapshot payload."""
        buf = list(self._frame_buffer)
        n = len(buf)
        if n == 0:
            return []
        idxs = [n - 1, n - 5, n - 10, n - 20]
        return [buf[i] for i in idxs if 0 <= i < n]

    def _prune(self, now_ts: float) -> None:
        cutoff = now_ts - HISTORY_WINDOW_SEC
        for tid in list(self.history.keys()):
            self.history[tid] = [p for p in self.history[tid] if p.t >= cutoff]
            if not self.history[tid]:
                del self.history[tid]

    # --- observability -------------------------------------------------------

    @property
    def stats(self) -> dict:
        return {
            "cameraId": self.camera.camera_id,
            "frames_seen": self.frames_seen,
            "detections_seen": self.detections_seen,
            "alerts_emitted": self.alerts_emitted,
            "active_tracks": len(self.history),
        }


# --- convenience ------------------------------------------------------------

def run_once(
    reader: FrameReader,
    tracker: Tracker,
    camera: CameraCtx,
    estate: EstateCtx,
    on_alert: Optional[Callable[[dict], None]] = None,
    max_frames: Optional[int] = None,
) -> CameraPipeline:
    """
    Simple synchronous loop. Reads frames until the source stops or
    max_frames is hit, calling on_alert for each alert.

    Returns the CameraPipeline so the caller can inspect stats.
    """
    pipeline = CameraPipeline(camera, estate, reader, tracker)
    frames = 0
    try:
        while True:
            if max_frames is not None and frames >= max_frames:
                break
            alerts = pipeline.process_one()
            for a in alerts:
                log.info(
                    "ALERT %s on %s (severity %s)",
                    a["behaviour"], a["cameraId"], a["severity"],
                )
                if on_alert:
                    on_alert(a)
            frames += 1
            if not pipeline.reader.is_alive() and not pipeline.reader.is_connected():
                break
    finally:
        pipeline.stop()
    return pipeline