#!/usr/bin/env python3
"""
Visual replay of a fixture against a rule.

Draws a top-down view of the camera frame:
  - zones (fence, restricted, loiter) in their assigned colors
  - each tracked person as a moving dot with a bounding box
  - a red marker when the rule fires

Usage:
    python scripts/visualize_fixture.py fence_climb positive_01
    python scripts/visualize_fixture.py loitering positive_01
    python scripts/visualize_fixture.py car_door positive_01
    python scripts/visualize_fixture.py restricted_night positive_01
    python scripts/visualize_fixture.py all
"""

import json
import sys
from pathlib import Path

# Make the project root importable so `import src.behaviours` works
# regardless of which directory the script is run from.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MplPolygon, Rectangle

from src.behaviours.base import CameraCtx, EstateCtx, TrackPoint
from src.behaviours import fence_climb, loitering, car_door, restricted_night

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "synthetic"

ZONE_COLORS = {
    "FENCE": "#FFD400",
    "RESTRICTED": "#FF3B30",
    "LOITER": "#34C759",
    "PARKING": "#00C2FF",
}

RULES = {
    "fence_climb": fence_climb,
    "loitering": loitering,
    "car_door": car_door,
    "restricted_night": restricted_night,
}


def load_fixture(behaviour, name):
    path = FIXTURES / behaviour / f"{name}.json"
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
    return data, camera, estate, history


def replay(behaviour, name):
    data, camera, estate, history = load_fixture(behaviour, name)
    rule = RULES[behaviour]

    all_times = sorted({p.t for pts in history.values() for p in pts})
    if not all_times:
        print(f"{behaviour}/{name}: empty history")
        return

    fire_t = None
    for t in all_times:
        prefix = {
            tid: [p for p in pts if p.t <= t]
            for tid, pts in history.items()
        }
        hit = rule.check(prefix, camera, estate)
        if hit is not None:
            fire_t = t
            print(
                f"FIRED at t={t - all_times[0]:.1f}s  "
                f"behaviour={hit['behaviour']}  severity={hit['severity']}"
            )
            break

    if fire_t is None:
        print(f"{behaviour}/{name}: no hit (label={data['label']})")

    fig, ax = plt.subplots(figsize=(9, 5))

    for zone in camera.zones:
        pts = zone["points"]
        color = ZONE_COLORS.get(zone["type"], "#888888")
        poly = MplPolygon(
            pts, closed=True, facecolor=color, alpha=0.25,
            edgecolor=color, linewidth=2,
            label=f"{zone['type']}: {zone.get('name', '')}",
        )
        ax.add_patch(poly)

    track_colors = plt.cm.tab10.colors
    for i, (tid, pts) in enumerate(history.items()):
        c = track_colors[i % len(track_colors)]
        xs = [p.cx for p in pts]
        ys = [p.cy for p in pts]
        ax.plot(xs, ys, "-", color=c, alpha=0.5)
        ax.scatter(xs, ys, color=c, s=20)
        ax.annotate(f"T{tid}", (xs[0], ys[0]), color=c, fontsize=10,
                    fontweight="bold")

    if fire_t is not None:
        for tid, pts in history.items():
            for p in pts:
                if abs(p.t - fire_t) < 1e-6:
                    ax.scatter([p.cx], [p.cy], s=250, facecolors="none",
                               edgecolors="red", linewidth=3)
                    x1, y1, x2, y2 = p.bbox
                    rect = Rectangle(
                        (x1, y1), x2 - x1, y2 - y1,
                        facecolor="none", edgecolor="red",
                        linewidth=2, linestyle="--",
                    )
                    ax.add_patch(rect)

    ax.set_xlim(0, 1)
    ax.set_ylim(1, 0)
    ax.set_aspect("equal")
    ax.grid(alpha=0.2)
    ax.set_title(
        f"{behaviour}/{name}   label={data['label']}   "
        f"{'FIRED' if fire_t is not None else 'no hit'}"
    )
    handles, labels = ax.get_legend_handles_labels()
    if labels:
        ax.legend(loc="upper right", fontsize=8)
    plt.tight_layout()


def main():
    args = sys.argv[1:]
    if not args or args == ["all"]:
        for behaviour in RULES:
            for name in ("positive_01", "negative_01"):
                replay(behaviour, name)
        plt.show()
        return

    if len(args) == 1 and args[0] in RULES:
        for name in ("positive_01", "negative_01"):
            replay(args[0], name)
        plt.show()
        return

    if len(args) == 2 and args[0] in RULES:
        replay(args[0], args[1])
        plt.show()
        return

    print("usage: visualize_fixture.py <behaviour> [<fixture_name>]")
    print("       visualize_fixture.py all")
    print(f"behaviours: {list(RULES.keys())}")


if __name__ == "__main__":
    main()