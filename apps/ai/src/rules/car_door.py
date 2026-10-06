"""
Car door checking.

A tracked person who pauses next to >= 2 distinct parked cars within a
2-minute window, spending >= 3s at each, with a hand near the car's
bounding box, fires the alert.

Severity is MEDIUM.

The pipeline feeds both people and car tracks in `history`. Cars are
identified by cls == 1 (car) or 2 (motorcycle).
"""

from __future__ import annotations

from typing import Optional

from .base import (
    BEHAVIOUR_CAR_DOOR,
    SEVERITY_MEDIUM,
    CameraCtx,
    EstateCtx,
    Rule,
    TrackPoint,
)
from .geometry import normalised_distance

# --- tunable numbers ---------------------------------------------------------
WINDOW_SEC = 120                    # rolling window per person
DWELL_PER_CAR_SEC = 3.0             # minimum time at each car
MIN_DISTINCT_CARS = 2               # spec: 2 or more cars
HAND_PROXIMITY = 0.15               # gap as fraction of car width
KEYPOINT_WRIST_L = 9
KEYPOINT_WRIST_R = 10


class CarDoorRule(Rule):
    behaviour = BEHAVIOUR_CAR_DOOR
    severity = SEVERITY_MEDIUM

    def check(
        self,
        history: dict[int, list[TrackPoint]],
        camera: CameraCtx,
        estate: EstateCtx,
    ) -> Optional[dict]:

        people = {
            tid: pts for tid, pts in history.items()
            if pts and pts[-1].cls == 0
        }
        cars = {
            tid: pts for tid, pts in history.items()
            if pts and pts[-1].cls in (1, 2)
        }

        if not people or not cars:
            return None

        for tid, pts in people.items():
            hits = self._cars_visited(pts, cars)
            if len(hits) >= MIN_DISTINCT_CARS:
                return self._result(
                    tid,
                    trigger="multi_car_check",
                    cars=[
                        {"car_id": cid, "dwell": round(d, 1), "at": round(a, 1)}
                        for cid, d, a in hits
                    ],
                )

        return None

    # --- helpers -------------------------------------------------------------

    def _cars_visited(
        self,
        person_pts: list[TrackPoint],
        cars: dict[int, list[TrackPoint]],
    ) -> list[tuple[int, float, float]]:
        """Returns (car_id, dwell, first_seen) for cars this person stopped at."""
        car_index: list[tuple[int, TrackPoint]] = []
        for cid, cpts in cars.items():
            for cpt in cpts:
                car_index.append((cid, cpt))
        if not car_index or not person_pts:
            return []

        visited: dict[int, tuple[float, float]] = {}
        for pt in person_pts:
            for cid, cpt in car_index:
                if abs(cpt.t - pt.t) > 0.5:
                    continue
                if not self._is_at_car(pt, cpt):
                    continue
                start, _end = visited.get(cid, (pt.t, pt.t))
                visited[cid] = (start, pt.t)

        hits: list[tuple[int, float, float]] = []
        window_start = person_pts[-1].t - WINDOW_SEC
        for cid, (start, end) in visited.items():
            if start < window_start:
                continue
            dwell = end - start
            if dwell >= DWELL_PER_CAR_SEC:
                hits.append((cid, dwell, start))
        return hits

    @staticmethod
    def _is_at_car(person: TrackPoint, car: TrackPoint) -> bool:
        x1, y1, x2, y2 = car.bbox
        car_w = max(1e-6, (x2 - x1))
        px = min(max(person.cx, x1), x2)
        py = min(max(person.cy, y1), y2)
        gap = normalised_distance((person.cx, person.cy), (px, py))
        if gap / car_w > HAND_PROXIMITY:
            return False

        if person.kps and len(person.kps) > 10:
            for idx in (KEYPOINT_WRIST_L, KEYPOINT_WRIST_R):
                kp = person.kps[idx]
                if kp is None or len(kp) < 2:
                    continue
                wx, wy = kp[0], kp[1]
                if (
                    x1 - car_w * 0.1 <= wx <= x2 + car_w * 0.1
                    and y1 - car_w * 0.1 <= wy <= y2 + car_w * 0.1
                ):
                    return True
            return False
        return True


rule = CarDoorRule()


def check(history, camera, estate):
    return rule.check(history, camera, estate)
