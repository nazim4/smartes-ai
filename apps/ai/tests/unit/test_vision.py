"""Tests for the YOLO detector and ByteTrack tracker wrappers."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import numpy as np
import pytest
import supervision as sv

from src.vision.detector import YoloDetector
from src.vision.tracker import Tracker


@pytest.fixture
def fake_frame():
    # 1080p black frame
    return np.zeros((1080, 1920, 3), dtype=np.uint8)


@patch("src.vision.detector.YOLO")
def test_detector_filters_to_people_and_cars(mock_yolo, fake_frame):
    # Setup the mock to return a fake YOLO result with 3 boxes:
    # a person (0), a car (2), and a dog (16 - should be filtered out)
    mock_model = MagicMock()
    mock_yolo.return_value = mock_model

    mock_result = MagicMock()
    mock_boxes = MagicMock()
    
    # Fake numpy arrays for boxes, classes, confidences
    mock_boxes.xyxy.cpu().numpy.return_value = np.array([
        [10, 20, 50, 100],    # person
        [100, 200, 300, 400], # car
        [0, 0, 10, 10],       # dog
    ])
    mock_boxes.cls.cpu().numpy.return_value = np.array([0, 2, 16])
    mock_boxes.conf.cpu().numpy.return_value = np.array([0.9, 0.8, 0.7])
    
    mock_boxes.__len__.return_value = 3  # <--- ADD THIS LINE
    mock_result.boxes = mock_boxes
    mock_model.predict.return_value = [mock_result]

    detector = YoloDetector()
    detections = detector.detect(fake_frame)

    # Should only return person and car
    assert len(detections) == 2
    assert detections[0]["cls"] == "person"
    assert detections[0]["conf"] == 0.9
    assert detections[0]["xyxy"] == [10.0, 20.0, 50.0, 100.0]
    
    assert detections[1]["cls"] == "car"
    assert detections[1]["conf"] == 0.8


@patch("src.vision.tracker.YOLO")
@patch("src.vision.tracker.sv.ByteTrack", new_callable=MagicMock)
def test_tracker_wraps_byte_track(mock_bytetrack, mock_pose_yolo, fake_frame):
    # Mock the detector output
    fake_detections = [
        {"cls": "person", "conf": 0.9, "xyxy": [10, 20, 50, 100]}
    ]

    detector = MagicMock()
    detector.detect.return_value = fake_detections

    # Mock ByteTrack to just return the input detections with a tracker_id
    mock_bt_instance = MagicMock()
    mock_bytetrack.return_value = mock_bt_instance
    
    mock_tracked_dets = MagicMock(spec=sv.Detections)
    mock_tracked_dets.tracker_id = [1]
    mock_tracked_dets.class_id = [0]
    mock_tracked_dets.xyxy = np.array([[10, 20, 50, 100]])
    mock_bt_instance.update_with_detections.return_value = mock_tracked_dets

    # Mock the pose model to return empty keypoints (so it skips)
    mock_pose_instance = MagicMock()
    mock_pose_yolo.return_value = mock_pose_instance

    tracker = Tracker(detector=detector, enable_pose=False)
    
    # Patch out the internal pose extraction since enable_pose=False
    tracked, poses = tracker.process(fake_frame)

    assert tracked == mock_tracked_dets
    assert tracked.tracker_id == [1]
    assert poses == {}
    
    # Verify ByteTrack was updated
    mock_bt_instance.update_with_detections.assert_called_once()


def test_tracker_empty_detections(fake_frame):
    # What happens when YOLO finds nothing?
    detector = MagicMock()
    detector.detect.return_value = []

    tracker = Tracker(detector=detector, enable_pose=False)
    tracked, poses = tracker.process(fake_frame)

    assert len(tracked) == 0
    assert poses == {}