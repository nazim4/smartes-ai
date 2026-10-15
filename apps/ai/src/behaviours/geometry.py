"""Geometry helpers used by the rules."""

from __future__ import annotations

from typing import Iterable


def point_in_polygon(x: float, y: float, polygon: list[list[float]]) -> bool:
    """
    Ray-casting test. `polygon` is a list of [x, y] pairs (fractions 0..1).
    Works for any winding order.
    """
    inside = False
    n = len(polygon)
    if n < 3:
        return False
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        if ((yi > y) != (yj > y)) and (
            x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi
        ):
            inside = not inside
        j = i
    return inside


def normalised_distance(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Euclidean distance between two points."""
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    return (dx * dx + dy * dy) ** 0.5


def bbox_center(box: Iterable[float]) -> tuple[float, float]:
    """Centre point of a bounding box."""
    x1, y1, x2, y2 = box
    return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)


def crosses_line(
    prev_pt: tuple[float, float],
    curr_pt: tuple[float, float],
    line: list[list[float]],
) -> bool:
    """
    True if the segment prev->curr crosses the polyline that represents
    the near edge of a fence. Uses the sign of the side on the first edge.
    """
    if len(line) < 2:
        return False
    (x1, y1), (x2, y2) = line[0], line[1]

    def side(px: float, py: float) -> float:
        return (x2 - x1) * (py - y1) - (y2 - y1) * (px - x1)

    s1 = side(*prev_pt)
    s2 = side(*curr_pt)
    return s1 * s2 < 0



