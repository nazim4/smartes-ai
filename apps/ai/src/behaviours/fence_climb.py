"""
Fence climbing / break-in.

Two independent triggers, either of which fires:
  1. Hips remain above the fence line for HALF_ABOVE_SEC (0.5s).
  2. A tracked person crosses the fence polyline.

Severity is HIGH (page 10 of the build plan).
"""

from __future__ import annotations

from typing import Optional

from .base import (
    BEHAVIOUR_FENCE,
    SEVERITY_HIGH,
    CameraCtx,
    EstateCtx,
    Rule,
    TrackPoint,
)
from .geometry import crosses_line, point_in_polygon

HALF_ABOVE_SEC = 0.5
KEYPOINT_HIP_LEFT = 11
KEYPOINT_HIP_RIGHT = 12


class FenceClimbRule(Rule):
    behaviour = BEHAVIOUR_FENCE
    severity = SEVERITY_HIGH

    def check(
        self,
        history: dict[int, list[TrackPoint]],
        camera: CameraCtx,
        estate: EstateCtx,
    ) -> Optional[dict]:

        fence_polys = [z for z in camera.zones if z["type"] == "FENCE"]
        if not fence_polys:
            return None

        for track_id, points in history.items():
            if len(points) < 2:
                continue

            for fence in fence_polys:
                poly = fence["points"]
                if len(poly) < 2:
                    continue
                fence_y = min(p[1] for p in poly)
                above_start = None
                for pt in points:
                    hy = self._hip_y(pt)
                    if hy is None:
                        above_start = None
                        continue
                    if hy < fence_y:
                        if above_start is None:
                            above_start = pt.t
                        elif pt.t - above_start >= HALF_ABOVE_SEC:
                            return self._result(
                                track_id,
                                zone=fence.get("name", "FENCE"),
                                trigger="hips_above",
                                dwell=round(pt.t - above_start, 2),
                            )
                    else:
                        above_start = None

            for fence in fence_polys:
                poly = fence["points"]
                if len(poly) < 2:
                    continue
                for prev_pt, curr_pt in zip(points, points[1:]):
                    crossed = crosses_line(
                        (prev_pt.cx, prev_pt.cy),
                        (curr_pt.cx, curr_pt.cy),
                        poly,
                    )
                    if crossed and self._far_side(curr_pt, poly):
                        return self._result(
                            track_id,
                            zone=fence.get("name", "FENCE"),
                            trigger="crossing",
                        )

        return None

    @staticmethod
    def _hip_y(pt: TrackPoint) -> Optional[float]:
        kps = pt.kps
        if not kps or len(kps) < 13:
            return None
        lh = kps[KEYPOINT_HIP_LEFT]
        rh = kps[KEYPOINT_HIP_RIGHT]
        ys = [k[1] for k in (lh, rh) if k is not None and len(k) >= 2]
        if not ys:
            return None
        return sum(ys) / len(ys)

    @staticmethod
    def _far_side(pt: TrackPoint, poly: list[list[float]]) -> bool:
        return not point_in_polygon(pt.cx, pt.cy, poly)


rule = FenceClimbRule()


def check(history, camera, estate):
    return rule.check(history, camera, estate)
