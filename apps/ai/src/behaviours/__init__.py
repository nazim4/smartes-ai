"""
Rules package — the four behaviours from the Smartes AI build plan.

Each module exposes:
  - a Rule subclass
  - a module-level `rule` instance
  - a `check(history, camera, estate)` function that delegates to `rule.check`

See page 10 of the AI security camera build plan for the source spec.
"""

from . import car_door, fence_climb, loitering, restricted_night

__all__ = ["car_door", "fence_climb", "loitering", "restricted_night"]
