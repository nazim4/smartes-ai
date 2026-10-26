#!/usr/bin/env python3
"""
Visual smoke test for the vision pipeline.

Reads frames from a video source, runs YOLO detection + ByteTrack tracking,
and draws the results on-screen so you can eyeball whether it works.

Run:
    python tools/vision_smoke_test.py --source <file-or-rtsp-url>
    python tools/vision_smoke_test.py --source sample.mp4 --save out.mp4
    python tools/vision_smoke_test.py --source rtsp://... --frames 200
    python tools/vision_smoke_test.py --source sample.mp4 --no-pose

Press Q or ESC to quit the live window. If --save is given, the annotated
video is written to disk and no window is shown.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

# Make the project root importable regardless of where the script is run.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import cv2

from src.vision.frame_reader import FrameReader, redact
from src.vision.detector import YoloDetector
from src.vision.tracker import Tracker


COLOR_BY_CLASS = {
    0: (0, 255, 0),      # person = green
    1: (0, 165, 255),    # car = orange
    2: (255, 0, 255),    # motorcycle = magenta
}


def draw_frame(frame, tracked, poses):
    """Draw boxes, IDs, and pose keypoints on the frame."""
    if tracked.tracker_id is None or len(tracked) == 0:
        return frame

    for i, tid in enumerate(tracked.tracker_id):
        x1, y1, x2, y2 = tracked.xyxy[i].astype(int)
        cls = int(tracked.class_id[i])
        color = COLOR_BY_CLASS.get(cls, (255, 255, 255))

        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        label = f"T{int(tid)} cls{cls}"
        cv2.putText(
            frame, label, (x1, max(20, y1 - 6)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2,
        )

    for pts in poses.values():
        for x, y in pts:
            if x <= 0 and y <= 0:
                continue
            cv2.circle(frame, (int(x), int(y)), 3, (255, 255, 0), -1)

    return frame


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True,
                    help="Path to a video file or an RTSP/HTTP URL")
    ap.add_argument("--frames", type=int, default=200,
                    help="How many frames to process before stopping")
    ap.add_argument("--fps", type=float, default=5.0,
                    help="Target FPS for the frame reader")
    ap.add_argument("--save", type=str, default=None,
                    help="If set, write annotated video here instead of showing")
    ap.add_argument("--no-pose", action="store_true",
                    help="Skip pose extraction (faster)")
    args = ap.parse_args()

    print(f"Opening source: {redact(args.source)}")
    reader = FrameReader(args.source, target_fps=args.fps, name="smoke").start()

    print("Loading detector and tracker ...")
    detector = YoloDetector()
    tracker = Tracker(detector, enable_pose=not args.no_pose)

    writer = None
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")

    start = time.time()
    n_read = 0
    n_detected = 0
    unique_ids: set[int] = set()
    n_pose_frames = 0

    while n_read < args.frames:
        result = reader.read(timeout=2.0)
        if result is None:
            if reader.is_connected():
                continue
            print("No frames and source not connected - exiting")
            break

        ts, frame = result
        n_read += 1

        tracked, poses = tracker.process(frame)
        n_detected += len(tracked)

        if tracked.tracker_id is not None:
            unique_ids.update(int(t) for t in tracked.tracker_id)
        if poses:
            n_pose_frames += 1

        annotated = draw_frame(frame.copy(), tracked, poses)

        if args.save:
            if writer is None:
                h, w = annotated.shape[:2]
                writer = cv2.VideoWriter(args.save, fourcc, args.fps, (w, h))
            writer.write(annotated)
        else:
            cv2.imshow("vision smoke test", annotated)
            key = cv2.waitKey(1) & 0xFF
            if key in (27, ord("q")):
                break

        if n_read % 5 == 0:
            print(
                f"  frames={n_read}  detections={n_detected}  "
                f"unique_ids={len(unique_ids)}  pose_frames={n_pose_frames}"
            )

    reader.stop()
    if writer:
        writer.release()
    cv2.destroyAllWindows()

    elapsed = time.time() - start
    print()
    print("Summary")
    print(f"  frames processed: {n_read}")
    print(f"  total detections: {n_detected}")
    print(f"  unique track IDs: {len(unique_ids)}")
    print(f"  frames with pose: {n_pose_frames}")
    print(f"  elapsed:          {elapsed:.1f}s")
    print(f"  effective FPS:    {n_read / max(elapsed, 1e-6):.1f}")
    if args.save:
        print(f"  saved to:         {args.save}")


if __name__ == "__main__":
    main()