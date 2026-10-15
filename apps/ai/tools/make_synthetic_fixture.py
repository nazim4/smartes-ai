#!/usr/bin/env python3
"""Generate synthetic JSON fixtures for rule tests (no video required)."""

import json
import sys
from pathlib import Path

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "synthetic"
BASE_T = 1700064000.0
ALWAYS_NIGHT = {"from": "00:00", "to": "23:59"}
NEVER_NIGHT = {"from": "00:00", "to": "00:01"}


def _camera(zones):
    return {"camera_id": "cam_test", "width": 1920, "height": 1080, "zones": zones}


def _estate(night_hours):
    return {"estate_id": "est_test", "night_hours": night_hours}


def _kps_with_hips(hip_y):
    return [[0.5, hip_y if i in (11, 12) else hip_y + 0.05] for i in range(17)]


def _write(behaviour, name, payload):
    path = FIXTURES_DIR / behaviour / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2))
    print(f"  wrote {path}")


FENCE = {"type": "FENCE", "name": "Back wall",
         "points": [[0.1, 0.40], [0.9, 0.40], [0.9, 0.45], [0.1, 0.45]]}


def fence_climb_positive():
    history = {"1": []}
    for i in range(6):
        history["1"].append({
            "t": BASE_T + i * 0.2, "cx": 0.5, "cy": 0.35,
            "bbox": [0.45, 0.30, 0.55, 0.35],
            "cls": 0, "kps": _kps_with_hips(hip_y=0.35),
        })
    return {"label": "positive", "fps": 5.0,
            "camera": _camera([FENCE]),
            "estate": _estate(ALWAYS_NIGHT),
            "history": history}


def fence_climb_negative():
    history = {"1": []}
    for i in range(6):
        history["1"].append({
            "t": BASE_T + i * 0.2, "cx": 0.5, "cy": 0.65,
            "bbox": [0.45, 0.60, 0.55, 0.65],
            "cls": 0, "kps": _kps_with_hips(hip_y=0.55),
        })
    return {"label": "negative", "fps": 5.0,
            "camera": _camera([FENCE]),
            "estate": _estate(ALWAYS_NIGHT),
            "history": history}


LOITER = {"type": "LOITER", "name": "Gate area",
          "points": [[0.3, 0.3], [0.7, 0.3], [0.7, 0.8], [0.3, 0.8]]}


def _in_loiter(count):
    return {"1": [
        {"t": BASE_T + i * 10, "cx": 0.5, "cy": 0.5,
         "bbox": [0.4, 0.4, 0.6, 0.5], "cls": 0, "kps": None}
        for i in range(count)
    ]}


def loitering_positive():
    return {"label": "positive", "fps": 5.0,
            "camera": _camera([LOITER]),
            "estate": _estate(NEVER_NIGHT),
            "history": _in_loiter(11)}


def loitering_negative():
    return {"label": "negative", "fps": 5.0,
            "camera": _camera([LOITER]),
            "estate": _estate(NEVER_NIGHT),
            "history": _in_loiter(7)}


CAR_A_BBOX = [0.25, 0.5, 0.45, 0.55]
CAR_B_BBOX = [0.55, 0.5, 0.75, 0.55]


def _car_track(tid, cx, bbox, seconds):
    return {str(tid): [
        {"t": BASE_T + i, "cx": cx, "cy": 0.55, "bbox": bbox, "cls": 1, "kps": None}
        for i in range(seconds)
    ]}


def _person_at(cx, bbox, start, duration):
    return [
        {"t": BASE_T + start + i, "cx": cx, "cy": 0.55,
         "bbox": bbox, "cls": 0, "kps": None}
        for i in range(duration + 1)
    ]


def car_door_positive():
    history = {}
    history.update(_car_track(100, 0.35, CAR_A_BBOX, 60))
    history.update(_car_track(101, 0.65, CAR_B_BBOX, 60))
    history["1"] = (
        _person_at(0.35, [0.30, 0.50, 0.40, 0.55], start=0, duration=5)
        + _person_at(0.65, [0.60, 0.50, 0.70, 0.55], start=30, duration=10)
    )
    return {"label": "positive", "fps": 5.0,
            "camera": _camera([]),
            "estate": _estate(NEVER_NIGHT),
            "history": history}


def car_door_negative():
    history = {}
    history.update(_car_track(100, 0.35, CAR_A_BBOX, 30))
    history.update(_car_track(101, 0.65, CAR_B_BBOX, 30))
    history["1"] = _person_at(0.35, [0.30, 0.50, 0.40, 0.55], start=0, duration=10)
    return {"label": "negative", "fps": 5.0,
            "camera": _camera([]),
            "estate": _estate(NEVER_NIGHT),
            "history": history}


RESTRICTED = {"type": "RESTRICTED", "name": "Generator room",
              "points": [[0.4, 0.4], [0.6, 0.4], [0.6, 0.8], [0.4, 0.8]]}

def _restricted_track(seconds):

    return {"1": [
        {"t": BASE_T + i, "cx": 0.5, "cy": 0.6,

         "bbox": [0.45, 0.5, 0.55, 0.6], "cls": 0, "kps": None}
        for i in range(seconds)

    ]}



def restricted_night_positive():
    return {"label": "positive", "fps": 5.0,
            "camera": _camera([RESTRICTED]),

            "estate": _estate(ALWAYS_NIGHT),
            "history": _restricted_track(4)}



def restricted_night_negative():
    return {"label": "negative", "fps": 5.0,

            "camera": _camera([RESTRICTED]),
            "estate": _estate(NEVER_NIGHT),
            "history": _restricted_track(4)}



BUILDERS = {
    "fence_climb": [("positive_01", fence_climb_positive),
                    ("negative_01", fence_climb_negative)],
    "loitering": [("positive_01", loitering_positive),
                  ("negative_01", loitering_negative)],
    "car_door": [("positive_01", car_door_positive),

                 ("negative_01", car_door_negative)],
    "restricted_night": [("positive_01", restricted_night_positive),
                         ("negative_01", restricted_night_negative)],
}


def main(argv):
    targets = argv[1:] if len(argv) > 1 else list(BUILDERS.keys())
    for behaviour in targets:
        if behaviour not in BUILDERS:
            print(f"unknown: {behaviour}", file=sys.stderr)
            continue
        print(f"{behaviour}:")
        for name, fn in BUILDERS[behaviour]:
            _write(behaviour, name, fn())
    print("done.")


if __name__ == "__main__":
    main(sys.argv)
