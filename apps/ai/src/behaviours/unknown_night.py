"""
Unknown person at night.

A tracked person whose face has been read clearly several times and
matches no enrolled resident or staff member (identity == UNKNOWN), seen
during the estate's night hours, fires the alert. Needs face recognition
(src/faces/) to be on for the camera; without it no track is ever UNKNOWN.

Severity is MEDIUM: an unknown face at night may be a visitor, so the
guard checks. Combine with the other rules - an UNKNOWN person climbing
a fence also fires FENCE_CLIMB (HIGH), with the identity attached.
"""

from __future__ import annotations

from typing import Optional

from .base import (
    BEHAVIOUR_UNKNOWN_NIGHT,
    SEVERITY_MEDIUM,
    CameraCtx,
    EstateCtx,
    Rule,
    TrackPoint,
    is_night,
)

UNKNOWN = "UNKNOWN"
PERSON_CLS = 0


class UnknownNightRule(Rule):
    behaviour = BEHAVIOUR_UNKNOWN_NIGHT
    severity = SEVERITY_MEDIUM

    def check(
        self,
        history: dict[int, list[TrackPoint]],
        camera: CameraCtx,
        estate: EstateCtx,
    ) -> Optional[dict]:

        for track_id, points in history.items():
            if not points:
                continue
            last = points[-1]
            if last.cls != PERSON_CLS or last.identity != UNKNOWN:
                continue
            if not is_night(last.t, estate):
                continue
            return self._result(track_id)

        return None


rule = UnknownNightRule()


def check(history, camera, estate):
    return rule.check(history, camera, estate)
