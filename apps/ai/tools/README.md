Purpose: Developer-time utilities. Not imported by the running service.
Run from apps/ai with the venv active.
Contains:
- pipeline_demo.py           - full detect -> track -> rules loop on a file, webcam (--source 0) or RTSP URL; prints alerts.
- vision_smoke_test.py       - check a camera works; --save writes a video with boxes and track IDs.
- make_demo_video.py         - downloads a sample image and makes a 20 s test video (sample_video.mp4).
- make_synthetic_fixture.py  - generates test fixtures for the rules without a camera.
- visualize_fixture.py       - matplotlib replay of a fixture against the rules.