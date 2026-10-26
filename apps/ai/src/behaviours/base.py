"""
Rule interface and shared constants.

Every behaviour implements `Rule.check()` and returns either None (no
hit) or a dict matching the shape below. The pipeline turns a hit into
an alert.

Return shape:
    {
        "behaviour": "FENCE_CLIMB",
        "severity": "HIGH" | "MEDIUM",
        "track_id": <int>,
        "zone": <str, optional>,
        "meta": <dict, optional>
    }
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

# --- spec constants (page 10) ------------------------------------------------

FPS = 5.0                        # each camera read at 5 frames per second
COOLDOWN_SECONDS = 120           # no repeat alert within 2 minutes
NIGHT_FROM = "22:00"
NIGHT_TO = "05:30"

SEVERITY_HIGH = "HIGH"
SEVERITY_MEDIUM = "MEDIUM"

BEHAVIOUR_FENCE = "FENCE_CLIMB"
BEHAVIOUR_LOITER = "LOITERING"
BEHAVIOUR_CAR_DOOR = "CAR_DOOR_CHECKING"
BEHAVIOUR_RESTRICTED_NIGHT = "RESTRICTED_AREA_NIGHT"
BEHAVIOUR_UNKNOWN_NIGHT = "UNKNOWN_PERSON_NIGHT"


# --- data structures ---------------------------------------------------------

@dataclass
class TrackPoint:
    """One observation of one tracked entity at one moment."""
    t: float                                     # unix timestamp (seconds)
    cx: float                                    # foot-point x (pixels or fraction)
    cy: float                                    # foot-point y
    bbox: tuple[float, float, float, float]      # x1, y1, x2, y2
    kps: Optional[list] = None                   # pose keypoints (17, 2) or None
    cls: int = 0                                 # 0=person, 1=car, 2=motorcycle
    identity: Optional[str] = None               # RESIDENT|STAFF|UNKNOWN|UNVERIFIED (people only)


@dataclass
class CameraCtx:
    """Context for the camera a rule is running on."""
    camera_id: str
    zones: list[dict] = field(default_factory=list)
    # zones entries: {"type": "FENCE"|"PARKING"|"RESTRICTED"|"LOITER",
    #                 "name": "Back wall",
    #                 "points": [[x1,y1], [x2,y2], ...]}  # fractions 0..1
    width: int = 1920
    height: int = 1080
    face_recognition: bool = True                # off for cameras too far to see faces


@dataclass
class EstateCtx:
    """Context for the estate the camera belongs to."""
    estate_id: str
    night_hours: dict = field(
        default_factory=lambda: {"from": NIGHT_FROM, "to": NIGHT_TO}
    )


# --- rule base ---------------------------------------------------------------

class Rule(ABC):
    """All behaviour rules implement this interface."""
    behaviour: str = ""
    severity: str = SEVERITY_MEDIUM

    @abstractmethod
    def check(
        self,
        history: dict[int, list[TrackPoint]],
        camera: CameraCtx,
        estate: EstateCtx,
    ) -> Optional[dict]:
        """Return a hit dict, or None if the behaviour was not observed."""

    # --- shared helper -------------------------------------------------------

    def _result(self, track_id: int, **extra) -> dict:
        out = {
            "behaviour": self.behaviour,
            "severity": self.severity,
            "track_id": int(track_id),
        }
        out.update(extra)
        return out


# --- time helper -------------------------------------------------------------

def is_night(ts: float, estate: EstateCtx) -> bool:
    """
    True if the unix timestamp falls inside the estate's night hours.
    Handles windows that cross midnight (e.g. 22:00 -> 05:30).
    """
    t = datetime.fromtimestamp(ts).time()
    f_h, f_m = map(int, estate.night_hours["from"].split(":"))
    t_h, t_m = map(int, estate.night_hours["to"].split(":"))
    start = f_h * 60 + f_m
    end = t_h * 60 + t_m
    now = t.hour * 60 + t.minute
    if start <= end:
        return start <= now < end
    return now >= start or now < end
