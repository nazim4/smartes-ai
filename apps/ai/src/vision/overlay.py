"""
Draw what the AI sees on a frame, for the live view on the guard screen.

Each person gets a box coloured by identity, plus a label like
"#3 RESIDENT: Ada Obi" or "#7 UNKNOWN". Cars and motorcycles get a thin box.
"""

from __future__ import annotations

from typing import Optional

import cv2
import numpy as np

# BGR colours
COLOURS = {
    "RESIDENT": (80, 175, 40),
    "STAFF": (200, 120, 30),
    "UNKNOWN": (40, 40, 220),
    "UNVERIFIED": (190, 190, 190),
}
VEHICLE_COLOUR = (0, 170, 255)
VEHICLE_NAMES = {1: "car", 2: "motorcycle"}
LIVE_WIDTH = 1280                 # live view is scaled down to save bandwidth


def draw(frame: np.ndarray, items: list[dict]) -> np.ndarray:
    """
    items: [{"bbox": (x1, y1, x2, y2) pixels, "cls": int, "track_id": int,
             "identity": {"category": ..., "name": ...} or None}]
    """
    h, w = frame.shape[:2]
    scale = min(1.0, LIVE_WIDTH / w)
    out = cv2.resize(frame, (int(w * scale), int(h * scale))) if scale < 1.0 else frame.copy()

    for it in items:
        x1, y1, x2, y2 = (int(v * scale) for v in it["bbox"])
        if it["cls"] == 0:
            ident = it.get("identity") or {}
            category = ident.get("category", "UNVERIFIED")
            colour = COLOURS.get(category, COLOURS["UNVERIFIED"])
            label = f'#{it["track_id"]} {category}'
            if ident.get("name"):
                label += f': {ident["name"]}'
            cv2.rectangle(out, (x1, y1), (x2, y2), colour, 3)
            _label(out, label, x1, y1, colour)
        else:
            cv2.rectangle(out, (x1, y1), (x2, y2), VEHICLE_COLOUR, 2)
            _label(out, VEHICLE_NAMES.get(it["cls"], "vehicle"), x1, y1, VEHICLE_COLOUR)
    return out


def encode_jpeg(image: np.ndarray, quality: int = 75) -> Optional[bytes]:
    ok, buf = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, quality])
    return buf.tobytes() if ok else None


def _label(img: np.ndarray, text: str, x: int, y: int, colour) -> None:
    font, size, thick = cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2
    (tw, th), _ = cv2.getTextSize(text, font, size, thick)
    top = max(0, y - th - 10)
    cv2.rectangle(img, (x, top), (x + tw + 8, top + th + 10), colour, -1)
    cv2.putText(img, text, (x + 4, top + th + 4), font, size, (255, 255, 255), thick)
