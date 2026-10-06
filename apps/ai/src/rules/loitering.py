"""
Loitering.

A tracked person who remains inside a LOITER-typed zone for
DWELL_DAY_SEC (90s) by day or DWELL_NIGHT_SEC (45s) at night, without
leaving, fires the alert.

Severity is MEDIUM.

Spec nuance: "stays in one area without passing through". We require
the centroid to remain inside the same zone for the dwell period,
without exit + re-enter. If the day/night state changes mid-dwell, the
timer restarts so a 90s window can't fire on a now-night scene.
"""

from __future__ import annotations

from typing import Optional

from .base import (
    BEHAVIOUR_LOITER,
    SEVERITY_MEDIUM,
    CameraCtx,
    EstateCtx,
    Rule,
    TrackPoint,
    is_night,
)
from .geometry import point_in_polygon

DWELL_DAY_SEC = 90.0
DWELL_NIGHT_SEC = 45.0


class LoiteringRule(Rule):
    behaviour = BEHAVIOUR_LOITER
    severity = SEVERITY_MEDIUM

    def check(
        self,
        history: dict[int, list[TrackPoint]],
        camera: CameraCtx,
        estate: EstateCtx,
    ) -> Optional[dict]:

        zones = [z for z in camera.zones if z["type"] == "LOITER"]
        if not zones:
            zones = [z for z in camera.zones if z["type"] == "PARKING"]
        if not zones:
            return None

        for track_id, points in history.items():
            if len(points) < 2:
                continue

            for zone in zones:
                poly = zone["points"]
                if len(poly) < 3:
                    continue

                enter_ts: Optional[float] = None
                enter_was_night: Optional[bool] = None
                for pt in points:
                    inside = point_in_polygon(pt.cx, pt.cy, poly)
                    if not inside:
                        enter_ts = None
                        enter_was_night = None
                        continue

                    night_now = is_night(pt.t, estate)
                    if enter_ts is None:
                        enter_ts = pt.t
                        enter_was_night = night_now

                    if night_now != enter_was_night:
                        enter_ts = pt.t
                        enter_was_night = night_now

                    threshold = DWELL_NIGHT_SEC if night_now else DWELL_DAY_SEC
                    if pt.t - enter_ts >= threshold:
                        return self._result(
                            track_id,
                            zone=zone.get("name", zone.get("type", "ZONE")),
                            dwell=round(pt.t - enter_ts, 1),
                            at_night=night_now,
                        )

        return None


rule = LoiteringRule()


def check(history, camera, estate):
    return rule.check(history, camera, estate)
