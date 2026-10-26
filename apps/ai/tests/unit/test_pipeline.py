"""Tests for src/pipeline.py - the wiring layer."""

from __future__ import annotations

import numpy as np
import pytest

from src.behaviours.base import CameraCtx, EstateCtx
from src.pipeline import CameraPipeline


class FakeReader:
    """Returns a queued list of (ts, frame) tuples, then None forever."""

    def __init__(self, frames):
        self._frames = list(frames)

    def read(self, timeout=2.0):
        if not self._frames:
            return None
        return self._frames.pop(0)

    def is_alive(self):
        return bool(self._frames)

    def is_connected(self):
        return bool(self._frames)

    def stop(self):
        pass


class FakeTracker:
    """Returns canned detections and poses on each call."""

    def __init__(self, sequence):
        self._seq = list(sequence)

    def process(self, frame):
        if not self._seq:
            import supervision as sv
            return sv.Detections.empty(), {}
        return self._seq.pop(0)


class FakeDetections:
    """Minimal stand-in for supervision.Detections."""

    def __init__(self, xyxy, cls, tracker_id):
        self.xyxy = np.array(xyxy, dtype=float)
        self.class_id = np.array(cls, dtype=int)
        self.tracker_id = np.array(tracker_id, dtype=int)

    def __len__(self):
        return len(self.xyxy)


def _camera():
    return CameraCtx(
        camera_id="cam_test",
        zones=[
            {"type": "LOITER", "name": "gate",
             "points": [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]]},
        ],
        width=1920,
        height=1080,
    )


def _estate():
    return EstateCtx(
        estate_id="est_test",
        night_hours={"from": "22:00", "to": "05:30"},
    )


def _frame():
    return np.zeros((1080, 1920, 3), dtype=np.uint8)


def test_pipeline_updates_history_and_runs_rules():
    base = 1700000000.0
    dets_seq = []
    for i in range(11):
        dets = FakeDetections(
            xyxy=[[900, 500, 1000, 1000]],
            cls=[0],
            tracker_id=[1],
        )
        dets_seq.append((dets, {}))

    reader = FakeReader([(base + i * 10, _frame()) for i in range(11)])
    tracker = FakeTracker(dets_seq)

    pipeline = CameraPipeline(_camera(), _estate(), reader, tracker)

    alerts = []
    for _ in range(11):
        alerts.extend(pipeline.process_one())

    assert any(a["behaviour"] == "LOITERING" for a in alerts)
    assert pipeline.stats["frames_seen"] == 11
    assert pipeline.stats["detections_seen"] == 11


def test_pipeline_cooldown_suppresses_repeats():
    base = 1700000000.0
    dets_seq = []
    for i in range(22):
        dets = FakeDetections(
            xyxy=[[900, 500, 1000, 1000]],
            cls=[0],
            tracker_id=[1],
        )
        dets_seq.append((dets, {}))

    reader = FakeReader([(base + i * 10, _frame()) for i in range(22)])
    tracker = FakeTracker(dets_seq)

    pipeline = CameraPipeline(_camera(), _estate(), reader, tracker)

    alerts = []
    for _ in range(22):
        alerts.extend(pipeline.process_one())

    loiter_alerts = [a for a in alerts if a["behaviour"] == "LOITERING"]
    assert len(loiter_alerts) >= 1
    for a, b in zip(loiter_alerts, loiter_alerts[1:]):
        assert b["detectedAt"] - a["detectedAt"] >= 120.0


class FakeIdentities:
    """Labels every track UNKNOWN once observed."""

    def __init__(self):
        self.seen = set()

    def observe(self, track_id, ts, frame, bbox_px):
        self.seen.add(track_id)

    def get(self, track_id):
        from src.faces.identity import Identity
        return Identity(category="UNKNOWN" if track_id in self.seen else "UNVERIFIED")

    def forget_except(self, active_ids):
        self.seen &= active_ids


def test_pipeline_attaches_identity_and_fires_unknown_at_night():
    from datetime import datetime

    night = datetime(2026, 10, 23, 23, 0).timestamp()
    dets = FakeDetections(xyxy=[[900, 500, 1000, 1000]], cls=[0], tracker_id=[1])
    reader = FakeReader([(night, _frame())])
    tracker = FakeTracker([(dets, {})])

    pipeline = CameraPipeline(
        _camera(), _estate(), reader, tracker, identities=FakeIdentities()
    )
    alerts = pipeline.process_one()

    assert pipeline.history[1][-1].identity == "UNKNOWN"
    unknown = [a for a in alerts if a["behaviour"] == "UNKNOWN_PERSON_NIGHT"]
    assert len(unknown) == 1
    assert unknown[0]["person"] == {"category": "UNKNOWN"}


def test_pipeline_handles_empty_frames_gracefully():
    reader = FakeReader([])
    tracker = FakeTracker([])
    pipeline = CameraPipeline(_camera(), _estate(), reader, tracker)
    assert pipeline.process_one() == []

def test_live_jpeg_draws_latest_frame():
    dets = FakeDetections(xyxy=[[900, 500, 1000, 1000]], cls=[0], tracker_id=[4])
    pipeline = CameraPipeline(
        _camera(), _estate(), FakeReader([(1700000000.0, _frame())]),
        FakeTracker([(dets, {})]),
    )
    assert pipeline.live_jpeg() is None          # nothing read yet
    pipeline.process_one()
    jpeg = pipeline.live_jpeg()
    assert jpeg is not None and jpeg[:2] == b"\xff\xd8"   # JPEG magic bytes
