"""
YOLO object detector wrapper.

Detects people, cars, and motorcycles in a single frame. Returns a
lightweight, framework-neutral list of dicts so the pipeline never sees
Ultralytics types.

Swap point: if we switch to RT-DETR (Apache 2.0) before Phase 5, write a
new BaseDetector subclass here. Nothing else in the codebase changes.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

import numpy as np
from ultralytics import YOLO

PERSON = 0
CAR = 2
MOTORCYCLE = 3

KEEP_CLASSES = {
    PERSON: "person",
    CAR: "car",
    MOTORCYCLE: "motorcycle",
}

DEFAULT_MODEL = "yolov8n.pt"
DEFAULT_CONF = 0.35


class BaseDetector(ABC):
    """Interface every detector must implement."""

    @abstractmethod
    def detect(self, frame: np.ndarray) -> list[dict]:
        """
        Return detections for one frame.

        Each detection: {"cls": "person"|"car"|"motorcycle",
                         "conf": float,
                         "xyxy": [x1, y1, x2, y2]}
        """


class YoloDetector(BaseDetector):
    """Ultralytics YOLO wrapper, filtered to people / cars / motorcycles."""

    def __init__(
        self,
        model_path: str = DEFAULT_MODEL,
        conf: float = DEFAULT_CONF,
        device: Optional[str] = None,
    ):
        self.model = YOLO(model_path)
        self.conf = conf
        self.device = device

    def detect(self, frame: np.ndarray) -> list[dict]:
        results = self.model.predict(
            frame,
            conf=self.conf,
            device=self.device,
            verbose=False,
        )
        out: list[dict] = []
        if not results:
            return out

        r = results[0]
        boxes = getattr(r, "boxes", None)
        if boxes is None or len(boxes) == 0:
            return out

        xyxy = boxes.xyxy.cpu().numpy()
        cls_ids = boxes.cls.cpu().numpy().astype(int)
        confs = boxes.conf.cpu().numpy()

        for i, cid in enumerate(cls_ids):
            if cid not in KEEP_CLASSES:
                continue
            out.append({
                "cls": KEEP_CLASSES[cid],
                "conf": float(confs[i]),
                "xyxy": [float(v) for v in xyxy[i]],
            })
        return out