"""
ByteTrack + YOLO-pose tracker.

Takes raw detections per frame, gives every person a stable ID across
frames, and extracts pose keypoints (hips, wrists, ankles) for the
behaviours that need them (fence climb, car door).
"""

from __future__ import annotations

from typing import Optional

import numpy as np
import supervision as sv
from ultralytics import YOLO

from .detector import BaseDetector, YoloDetector

POSE_MODEL = "yolov8n-pose.pt"

CLASS_TO_ID = {"person": 0, "car": 1, "motorcycle": 2}

KP_LEFT_HIP = 11
KP_RIGHT_HIP = 12
KP_LEFT_WRIST = 9
KP_RIGHT_WRIST = 10


class Tracker:
    """Detections + ByteTrack + pose keypoints."""

    def __init__(
        self,
        detector: Optional[BaseDetector] = None,
        pose_model: str = POSE_MODEL,
        enable_pose: bool = True,
    ):
        self.detector = detector or YoloDetector()
        self.tracker = sv.ByteTrack()
        self.enable_pose = enable_pose
        self.pose = YOLO(pose_model) if enable_pose else None

    def process(self, frame: np.ndarray):
        """
        Returns:
            tracked: sv.Detections with .tracker_id populated
            poses: dict {track_id: np.ndarray of shape (17, 2)}
        """
        raw = self.detector.detect(frame)

        if not raw:
            return sv.Detections.empty(), {}

        xyxy = np.array([d["xyxy"] for d in raw], dtype=float)
        conf = np.array([d["conf"] for d in raw], dtype=float)
        cls = np.array([CLASS_TO_ID[d["cls"]] for d in raw], dtype=int)

        dets = sv.Detections(xyxy=xyxy, confidence=conf, class_id=cls)
        tracked = self.tracker.update_with_detections(dets)

        poses = self._extract_poses(frame, tracked)
        return tracked, poses

    def reset(self) -> None:
        """Clear tracker state - call this when a camera reconnects."""
        self.tracker = sv.ByteTrack()

    def _extract_poses(self, frame: np.ndarray, tracked: sv.Detections):
        poses: dict[int, np.ndarray] = {}

        # Early exit if pose is disabled at construction time
        if not self.enable_pose:
            return poses

        # Early exit if the tracker found nothing this frame
        if tracked.tracker_id is None or len(tracked) == 0:
            return poses

        for i, tid in enumerate(tracked.tracker_id):
            # Only pose people (class 0)
            if int(tracked.class_id[i]) != 0:
                continue
            x1, y1, x2, y2 = tracked.xyxy[i].astype(int)
            x1 = max(0, x1)
            y1 = max(0, y1)
            x2 = min(frame.shape[1], x2)
            y2 = min(frame.shape[0], y2)
            crop = frame[y1:y2, x1:x2]
            if crop.size == 0:
                continue

            p = self.pose.predict(crop, verbose=False)[0]
            kps = getattr(p, "keypoints", None)
            if kps is None or kps.xy is None or len(kps.xy) == 0:
                continue

            pts = kps.xy[0].cpu().numpy().copy()
            pts[:, 0] += x1
            pts[:, 1] += y1
            poses[int(tid)] = pts

        return poses


def hip_y(pts: np.ndarray) -> Optional[float]:
    """Average y of the two hips, or None if keypoints are missing."""
    if pts is None or len(pts) < 13:
        return None
    lh = pts[KP_LEFT_HIP]
    rh = pts[KP_RIGHT_HIP]
    ys = [float(p[1]) for p in (lh, rh)
          if p is not None and len(p) >= 2 and (p[0] > 0 or p[1] > 0)]
    if not ys:
        return None
    return sum(ys) / len(ys)


def wrists(pts: np.ndarray) -> list[tuple[float, float]]:
    """Return any visible wrist keypoints."""
    if pts is None or len(pts) < 11:
        return []
    out = []
    for idx in (KP_LEFT_WRIST, KP_RIGHT_WRIST):
        p = pts[idx]
        if p is None or len(p) < 2:
            continue
        if p[0] <= 0 and p[1] <= 0:
            continue
        out.append((float(p[0]), float(p[1])))
    return out