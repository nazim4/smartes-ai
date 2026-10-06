"""
Restricted area at night.

A tracked person whose foot-point stays inside a RESTRICTED polygon for
>= 2 seconds, while the estate is in night hours, fires the alert.

Severity is HIGH.
"""

from __future__ import annotations

from typing import Optional

from .base import (
    BEHAVIOUR_RESTRICTED_NIGHT,
    SEVERITY_HIGH,
    CameraCtx,
    EstateCtx,
    Rule,
    TrackPoint,
    is_night,
)
from .geometry import point_in_polygon

# --- tunable numbers ---------------------------------------------------------
DWELL_SEC = 2.0                     # spec: inside for 2s or more


class RestrictedNightRule(Rule):
    behaviour = BEHAVIOUR_RESTRICTED_NIGHT
    severity = SEVERITY_HIGH

    def check(
        self,
        history: dict[int, list[TrackPoint]],
        camera: CameraCtx,
        estate: EstateCtx,
    ) -> Optional[dict]:

        restricted = [z for z in camera.zones if z["type"] == "RESTRICTED"]
        if not restricted:
            return None

        for track_id, points in history.items():
            if len(points) < 2:
                continue

            for zone in restricted:
                poly = zone["points"]
                if len(poly) < 3:
                    continue

                inside_since: Optional[float] = None
                for pt in points:
                    if not is_night(pt.t, estate):
                        inside_since = None
                        continue
                    if point_in_polygon(pt.cx, pt.cy, poly):
                        if inside_since is None:
                            inside_since = pt.t
                        elif pt.t - inside_since >= DWELL_SEC:
                            return self._result(
                                track_id,
                                zone=zone.get("name", "RESTRICTED"),
                                dwell=round(pt.t - inside_since, 2),
                            )
                    else:
                        inside_since = None

        return None


rule = RestrictedNightRule()


def check(history, camera, estate):
    return rule.check(history, camera, estate)
