"""
Face detection + face embeddings, using OpenCV's built-in face models.

  - YuNet  (face detector)   Apache 2.0 / MIT, ~0.2 MB
  - SFace  (face embedder)   Apache 2.0,       ~37 MB

Both models ship in OpenCV's model zoo and run on cv2.dnn, so no extra
Python packages are needed. They are downloaded into apps/ai/models/ on
first use (that folder is git-ignored).

Why not InsightFace / ArcFace? Their pretrained weights are licensed for
non-commercial research only. Smartes is a paid product.
"""

from __future__ import annotations

import logging
import threading
import urllib.request
from pathlib import Path
from typing import Optional

import cv2
import numpy as np

log = logging.getLogger(__name__)

YUNET_FILE = "face_detection_yunet_2023mar.onnx"
SFACE_FILE = "face_recognition_sface_2021dec.onnx"
MODEL_URLS = {
    YUNET_FILE: "https://github.com/opencv/opencv_zoo/raw/main/models/"
                "face_detection_yunet/" + YUNET_FILE,
    SFACE_FILE: "https://github.com/opencv/opencv_zoo/raw/main/models/"
                "face_recognition_sface/" + SFACE_FILE,
}

# --- tunable numbers ---------------------------------------------------------
MIN_DETECTION_SCORE = 0.8     # YuNet confidence to accept a face
MIN_FACE_PX = 40              # smaller faces are too blurry to recognise
HEAD_REGION = 0.45            # top fraction of a person box searched for a face


def ensure_models(models_dir: Path) -> tuple[Path, Path]:
    """Download the two ONNX files if they are not already on disk."""
    models_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in (YUNET_FILE, SFACE_FILE):
        path = models_dir / name
        if not path.exists():
            log.info("downloading face model %s", name)
            tmp = path.with_suffix(".part")
            urllib.request.urlretrieve(MODEL_URLS[name], tmp)
            tmp.replace(path)
        paths.append(path)
    return paths[0], paths[1]


class FaceEngine:
    """Finds the clearest face in an image and turns it into a 128-number vector."""

    def __init__(self, models_dir: Path):
        yunet, sface = ensure_models(models_dir)
        self._detector = cv2.FaceDetectorYN.create(
            str(yunet), "", (320, 320), MIN_DETECTION_SCORE, 0.3, 5000
        )
        self._recognizer = cv2.FaceRecognizerSF.create(str(sface), "")
        # cv2.dnn networks are not thread-safe; every camera thread shares this.
        self._lock = threading.Lock()

    def embed_largest(self, image: np.ndarray) -> Optional[np.ndarray]:
        """Embedding of the biggest face in the image, or None if no usable face."""
        if image is None or image.size == 0:
            return None
        with self._lock:
            face = self._largest_face(image)
            if face is None:
                return None
            aligned = self._recognizer.alignCrop(image, face)
            feat = self._recognizer.feature(aligned)
        return _normalise(feat)

    def embed_person(
        self,
        frame: np.ndarray,
        bbox: tuple[float, float, float, float],
    ) -> Optional[np.ndarray]:
        """Search the head region of a person box (pixel coords) for a face."""
        h, w = frame.shape[:2]
        x1, y1, x2, y2 = bbox
        pad = 0.1 * (x2 - x1)
        cx1 = int(max(0, x1 - pad))
        cx2 = int(min(w, x2 + pad))
        cy1 = int(max(0, y1 - pad))
        cy2 = int(min(h, y1 + HEAD_REGION * (y2 - y1)))
        if cx2 - cx1 < MIN_FACE_PX or cy2 - cy1 < MIN_FACE_PX:
            return None
        return self.embed_largest(frame[cy1:cy2, cx1:cx2])

    def _largest_face(self, image: np.ndarray) -> Optional[np.ndarray]:
        h, w = image.shape[:2]
        self._detector.setInputSize((w, h))
        _, faces = self._detector.detect(image)
        if faces is None or len(faces) == 0:
            return None
        # columns: x, y, w, h, 5 landmarks (10 values), score
        faces = [f for f in faces if min(f[2], f[3]) >= MIN_FACE_PX]
        if not faces:
            return None
        return max(faces, key=lambda f: f[2] * f[3])


def _normalise(feat: np.ndarray) -> np.ndarray:
    v = np.asarray(feat, dtype=np.float32).reshape(-1)
    n = float(np.linalg.norm(v))
    return v / n if n > 0 else v
