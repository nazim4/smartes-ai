#!/usr/bin/env python3
"""
End-to-end pipeline demo.

Reads a video source, runs detection + tracking + behaviours, and prints
any alerts that fire. This is the whole loop: frames in, alerts out.

Run:
    python tools/pipeline_demo.py --source tests/fixtures/recorded/sample.mp4
    python tools/pipeline_demo.py --source 0 --frames 200
    python tools/pipeline_demo.py --source rtsp://... --frames 500

Note: on CPU this runs at roughly 1-3 fps. On GPU it hits the 5 fps target.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.behaviours.base import CameraCtx, EstateCtx
from src.pipeline import CameraPipeline
from src.vision.frame_reader import FrameReader, redact
from src.vision.tracker import Tracker


# Demo zones — full-frame LOITER zone, so any stationary track fires
# after the 90s (day) / 45s (night) dwell. Real estates will have
# proper fence, parking, and restricted-area zones drawn in the app.
DEFAULT_CAMERA = {
    "camera_id": "cam_demo",
    "width": 1920,
    "height": 1080,
    "zones": [
        {
            "type": "LOITER",
            "name": "full frame",
            "points": [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]],
        },
    ],
}
DEFAULT_ESTATE = {
    "estate_id": "est_demo",
    "night_hours": {"from": "22:00", "to": "05:30"},
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    ap.add_argument("--frames", type=int, default=300)
    ap.add_argument("--fps", type=float, default=5.0)
    ap.add_argument("--no-pose", action="store_true")
    args = ap.parse_args()

    camera = CameraCtx(
        camera_id=DEFAULT_CAMERA["camera_id"],
        zones=DEFAULT_CAMERA["zones"],
        width=DEFAULT_CAMERA["width"],
        height=DEFAULT_CAMERA["height"],
    )
    estate = EstateCtx(
        estate_id=DEFAULT_ESTATE["estate_id"],
        night_hours=DEFAULT_ESTATE["night_hours"],
    )

    reader = FrameReader(args.source, target_fps=args.fps, name="demo").start()
    tracker = Tracker(enable_pose=not args.no_pose)
    pipeline = CameraPipeline(camera, estate, reader, tracker)

    print(f"Reading from: {redact(args.source)}")
    print(f"Target:       {args.frames} frames")
    print("(CPU inference — slower than real time. That's expected.)")
    print()

    start = time.time()
    frame_count = 0
    alert_count = 0

    try:
        while frame_count < args.frames:
            alerts = pipeline.process_one()
            frame_count += 1

            for a in alerts:
                alert_count += 1
                elapsed = a["detectedAt"] - start
                print(
                    f"  ALERT  {a['behaviour']:<25}  "
                    f"sev={a['severity']:<6}  "
                    f"track={a.get('track_id')}  "
                    f"t={elapsed:.1f}s"
                )

            if frame_count % 25 == 0:
                s = pipeline.stats
                print(
                    f"  frames={s['frames_seen']:>4}  "
                    f"detections={s['detections_seen']:>4}  "
                    f"active_tracks={s['active_tracks']:>3}  "
                    f"alerts={s['alerts_emitted']}"
                )

            if not pipeline.reader.is_alive() and not pipeline.reader.is_connected():
                break
    finally:
        pipeline.stop()

    elapsed = time.time() - start
    print()
    print("Summary")
    print(f"  frames processed: {frame_count}")
    print(f"  alerts fired:     {alert_count}")
    print(f"  elapsed:          {elapsed:.1f}s")
    print(f"  effective FPS:    {frame_count / max(elapsed, 1e-6):.1f}")
    print()
    print("Note: on CPU this is a correctness demo, not a speed one.")
    print("On GPU (RunPod RTX 4000 Ada) the same code hits the 5 fps target")


if __name__ == "__main__":
    main()