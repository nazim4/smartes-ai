"""
RTSP / video-file frame reader.

Runs a background thread that:
  1. Opens the source with OpenCV.
  2. Reads frames as fast as the source delivers them.
  3. Throttles delivery to the target FPS (default 5).
  4. Puts (timestamp, frame) tuples on a bounded queue.
  5. Reconnects automatically if the source drops.

Design notes:
  - Only cv2 is imported. No heavy deps at module load.
  - The reader knows nothing about TrackPoints or behaviours.
  - When the queue is full, the oldest frame is dropped so latency stays low.
  - File sources (mp4, etc.) loop back to the start on EOF so dev tests
    behave like a continuous stream. Network sources reconnect instead.
"""

from __future__ import annotations

import logging
import queue
import re
import threading
import time
from typing import Optional

import cv2
import numpy as np

log = logging.getLogger(__name__)

DEFAULT_TARGET_FPS = 5.0
DEFAULT_QUEUE_SIZE = 30
RECONNECT_INTERVAL_SEC = 3.0
STALE_AFTER_SEC = 30.0

STREAM_SCHEMES = ("rtsp://", "rtmp://", "http://", "https://", "udp://")


def redact(source) -> str:
    """Hide the password in a stream URL before logging it."""
    return re.sub(r"://([^:/@]+):[^@]*@", r"://\1:****@", str(source))


class FrameReader:
    """Pulls frames from a video source at a fixed target FPS."""

    def __init__(
        self,
        source,
        target_fps: float = DEFAULT_TARGET_FPS,
        queue_size: int = DEFAULT_QUEUE_SIZE,
        name: str = "source",
    ):
        self.source = source
        self.target_fps = float(target_fps)
        self.queue = queue.Queue(maxsize=queue_size)
        self.name = name

        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()
        self._last_frame_ts: float = 0.0
        self._connected: bool = False
        self._frames_emitted: int = 0
        self._reconnects: int = 0

    # --- lifecycle -----------------------------------------------------------

    def start(self) -> "FrameReader":
        if self._thread and self._thread.is_alive():
            return self
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run, name=f"FrameReader[{self.name}]", daemon=True
        )
        self._thread.start()
        return self

    def stop(self, timeout: float = 3.0) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=timeout)
            self._thread = None

    # --- consumer API --------------------------------------------------------

    def read(self, timeout: float = 2.0):
        """Return the next (timestamp, frame) or None on timeout."""
        try:
            return self.queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def is_connected(self) -> bool:
        return self._connected

    def is_alive(self, stale_after: float = STALE_AFTER_SEC) -> bool:
        """True if a frame has been received within stale_after seconds."""
        if self._last_frame_ts == 0.0:
            return False
        return (time.time() - self._last_frame_ts) < stale_after

    @property
    def stats(self) -> dict:
        return {
            "name": self.name,
            "connected": self._connected,
            "alive": self.is_alive(),
            "frames_emitted": self._frames_emitted,
            "reconnects": self._reconnects,
        }

    # --- internal ------------------------------------------------------------

    def _run(self) -> None:
        interval = 1.0 / self.target_fps if self.target_fps > 0 else 0.0

        while not self._stop.is_set():
            cap = self._open()
            if cap is None:
                self._connected = False
                self._stop.wait(RECONNECT_INTERVAL_SEC)
                continue

            self._connected = True
            log.info("[%s] connected to %s", self.name, redact(self.source))

            try:
                self._pump(cap, interval)
            finally:
                cap.release()
                self._connected = False

            if not self._stop.is_set():
                self._reconnects += 1
                log.warning(
                    "[%s] source dropped, reconnecting in %.1fs",
                    self.name,
                    RECONNECT_INTERVAL_SEC,
                )
                self._stop.wait(RECONNECT_INTERVAL_SEC)

    def _open(self):
        try:
            cap = cv2.VideoCapture(self.source, cv2.CAP_FFMPEG)
        except Exception as exc:
            log.warning("[%s] open failed: %s", self.name, exc)
            return None
        if not cap.isOpened():
            cap.release()
            return None
        return cap

    def _pump(self, cap, interval: float) -> None:
        next_emit = 0.0
        is_stream = self._is_stream_url()

        while not self._stop.is_set():
            ok, frame = cap.read()

            if not ok:
                if is_stream:
                    return
                # File source: seek back to the start and keep going
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                continue

            now = time.time()
            if interval and now < next_emit:
                # Skip emission but don't spin the CPU
                self._stop.wait(min(0.005, next_emit - now))
                continue

            next_emit = now + interval
            self._emit(now, frame)

    def _is_stream_url(self) -> bool:
        """True if the source is a live stream (vs a local file)."""
        s = str(self.source).lower()
        return s.startswith(STREAM_SCHEMES)

    def _emit(self, ts: float, frame: np.ndarray) -> None:
        if self.queue.full():
            try:
                self.queue.get_nowait()
            except queue.Empty:
                pass
        try:
            self.queue.put((ts, frame), block=False)
        except queue.Full:
            return
        self._last_frame_ts = ts
        self._frames_emitted += 1