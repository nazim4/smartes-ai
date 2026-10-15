# smartes-ai — AI service
> **Python version:** This service requires Python 3.11 or 3.12.
> Python 3.13+ does not have wheels for the AI stack (torch, opencv,
> ultralytics) yet. If `py --list` shows multiple versions, create
> the venv with `py -3.11 -m venv venv`.

Python service that watches estate cameras, detects four suspicious
behaviours, and posts alerts to the Smartes estate app.

## Requirements

- Python 3.11 or newer
- pip
- (Optional) Docker Desktop
- (Optional) NVIDIA GPU for real-time inference

## Windows setup

From this folder (`apps\ai`):

## Folder guide

| Folder | Purpose | Phase |
|--------|---------|-------|
| src/vision/ | RTSP to TrackPoints (frame reader, YOLO, ByteTrack) | 2 |
| src/behaviours/ | The four detection rules | 3 |
| src/api/ | HTTPS client to the estate app | 1, 3, 5 |
| src/llm/ | Claude Haiku double-check | 4 |
| src/storage/ | Snapshot + clip upload to R2 | 3 |
| src/auth/ | HMAC-SHA256 signing | 3 |
| tests/unit/ | Fast tests, no external deps | ongoing |
| tests/integration/ | Tests needing Postgres or reference-api | 1+ |
| tests/fixtures/synthetic/ | Handcrafted fixtures (no camera) | ongoing |
| tests/fixtures/recorded/ | Fixtures from real footage | 2+ |
| tools/ | Dev-time utilities | ongoing |
