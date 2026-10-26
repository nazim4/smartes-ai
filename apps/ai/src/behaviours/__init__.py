"""
Rules package — the behaviours that raise alerts.

Four come from the Smartes AI build plan (page 10); unknown_night was
added with face recognition.

Each module exposes:
  - a Rule subclass
  - a module-level `rule` instance
  - a `check(history, camera, estate)` function that delegates to `rule.check`
"""

from . import car_door, fence_climb, loitering, restricted_night, unknown_night

__all__ = ["car_door", "fence_climb", "loitering", "restricted_night", "unknown_night"]
