"""Pytest fixtures that load JSON track histories from tests/fixtures/."""

import json
from pathlib import Path

import pytest

from src.behaviours.base import CameraCtx, EstateCtx, TrackPoint
from src.config import Settings

# Tests must not depend on a developer's local apps/ai/.env (camera URLs, keys).
Settings.model_config["env_file"] = None

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures" / "synthetic"


def _load(path: Path):
    data = json.loads(path.read_text())
    camera = CameraCtx(
        camera_id=data["camera"]["camera_id"],
        zones=data["camera"].get("zones", []),
        width=data["camera"].get("width", 1920),
        height=data["camera"].get("height", 1080),
    )
    estate = EstateCtx(
        estate_id=data["estate"]["estate_id"],
        night_hours=data["estate"].get(
            "night_hours", {"from": "22:00", "to": "05:30"}
        ),
    )
    history = {}
    for tid_str, raw in data["history"].items():
        pts = [
            TrackPoint(
                t=float(p["t"]),
                cx=float(p["cx"]),
                cy=float(p["cy"]),
                bbox=tuple(p["bbox"]),
                kps=p.get("kps"),
                cls=int(p.get("cls", 0)),
            )
            for p in raw
        ]
        pts.sort(key=lambda x: x.t)
        history[int(tid_str)] = pts
    return {
        "path": path,
        "label": data.get("label", "negative"),
        "camera": camera,
        "estate": estate,
        "history": history,
    }


def _params(behaviour):
    d = FIXTURES_DIR / behaviour
    if not d.exists():
        return []
    return [pytest.param(f, id=f.stem) for f in sorted(d.glob("*.json"))]


@pytest.fixture(params=_params("fence_climb"))
def fence_climb_fixture(request):
    return _load(request.param)


@pytest.fixture(params=_params("loitering"))
def loitering_fixture(request):
    return _load(request.param)


@pytest.fixture(params=_params("car_door"))
def car_door_fixture(request):
    return _load(request.param)


@pytest.fixture(params=_params("restricted_night"))
def restricted_night_fixture(request):
    return _load(request.param)
