"""Tests for src/vision/frame_reader.py."""

import time

import numpy as np
import pytest

from src.vision.frame_reader import FrameReader


@pytest.fixture
def synthetic_video(tmp_path):
    """Create a tiny mp4 with coloured frames for the reader to consume."""
    cv2 = pytest.importorskip("cv2")
    path = tmp_path / "test.mp4"
    writer = cv2.VideoWriter(
        str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (64, 64)
    )
    if not writer.isOpened():
        pytest.skip("VideoWriter could not be opened (codec unavailable in this env)")
    for i in range(20):
        frame = np.full((64, 64, 3), (i * 12) % 255, dtype=np.uint8)
        writer.write(frame)
    writer.release()
    return str(path)


def test_reader_emits_frames(synthetic_video):
    reader = FrameReader(synthetic_video, target_fps=30.0, name="test").start()
    try:
        got = []
        deadline = time.time() + 5.0
        while len(got) < 3 and time.time() < deadline:
            result = reader.read(timeout=1.0)
            if result is not None:
                got.append(result)

        assert len(got) >= 3, "reader did not emit at least 3 frames"
        for ts, frame in got:
            assert isinstance(ts, float)
            assert frame.shape == (64, 64, 3)
    finally:
        reader.stop()


def test_reader_stats_start_disconnected():
    reader = FrameReader("rtsp://invalid.example.com/nope", name="stats")
    stats = reader.stats
    assert stats["name"] == "stats"
    assert stats["connected"] is False
    assert stats["alive"] is False
    assert stats["frames_emitted"] == 0
    assert stats["reconnects"] == 0


def test_reader_stop_is_idempotent():
    reader = FrameReader("rtsp://invalid.example.com/nope")
    reader.stop()
    reader.stop()

def test_redact_hides_camera_password():
    from src.vision.frame_reader import redact

    url = "rtsp://admin:S3cret_Pass!@192.168.1.64:554/Streams/Channels/101"
    assert redact(url) == "rtsp://admin:****@192.168.1.64:554/Streams/Channels/101"
    assert redact("C:/videos/demo.mp4") == "C:/videos/demo.mp4"
    assert redact(0) == "0"
