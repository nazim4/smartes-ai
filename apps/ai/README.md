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
