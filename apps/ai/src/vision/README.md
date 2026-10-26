Purpose: Turns camera video into tracked people/cars with stable IDs and body keypoints.
Files: frame_reader.py (RTSP/file at 5 fps, auto-reconnect), detector.py (YOLOv8n), tracker.py (ByteTrack + YOLO pose).
Talks to: upstream - RTSP streams from estate cameras; downstream - src/pipeline.py.
