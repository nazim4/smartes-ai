"""
Who is each tracked person? (per camera)

The tracker gives every person a track ID that stays the same while they
are in view. For each track we try to read a face about once a second,
match it against the estate gallery, and vote:

  - 2+ face reads match the same enrolled person  ->  RESIDENT / STAFF
  - 3+ clear face reads that match no one          ->  UNKNOWN
  - otherwise                                      ->  UNVERIFIED

One blurry frame can never label someone, in either direction. If the
estate has nobody enrolled yet, nobody is labelled UNKNOWN (otherwise
every person would trigger a night alert).
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Callable, Optional

import numpy as np

from .gallery import UNKNOWN, UNVERIFIED, FaceGallery, KnownPerson

# --- tunable numbers ---------------------------------------------------------
ATTEMPT_EVERY_SEC = 1.0         # face read rate per track
MIN_MATCH_VOTES = 2             # matching reads needed to name someone
MIN_UNMATCHED_FOR_UNKNOWN = 3   # clear non-matching reads before UNKNOWN

EmbedFn = Callable[[np.ndarray, tuple[float, float, float, float]], Optional[np.ndarray]]


@dataclass
class Identity:
    category: str = UNVERIFIED
    person_id: Optional[str] = None
    name: Optional[str] = None
    score: float = 0.0

    def as_dict(self) -> dict:
        out: dict = {"category": self.category}
        if self.person_id:
            out["personId"] = self.person_id
            out["name"] = self.name
        if self.score:
            out["matchScore"] = round(self.score, 3)
        return out


@dataclass
class _TrackFaces:
    last_attempt: Optional[float] = None
    votes: Counter = field(default_factory=Counter)
    best_score: dict = field(default_factory=dict)
    people: dict = field(default_factory=dict)
    unmatched: int = 0


class TrackIdentities:
    """Keeps a running identity verdict for every person track on one camera."""

    def __init__(self, gallery: FaceGallery, embed: EmbedFn):
        self.gallery = gallery
        self.embed = embed
        self._tracks: dict[int, _TrackFaces] = {}

    def observe(
        self,
        track_id: int,
        ts: float,
        frame: np.ndarray,
        bbox_px: tuple[float, float, float, float],
    ) -> None:
        """Try a face read for this track, at most once per ATTEMPT_EVERY_SEC."""
        state = self._tracks.setdefault(track_id, _TrackFaces())
        if state.last_attempt is not None and ts - state.last_attempt < ATTEMPT_EVERY_SEC:
            return
        if len(self.gallery) == 0:
            return
        if self._known(state) is not None:
            return                      # already identified; save the compute
        state.last_attempt = ts

        emb = self.embed(frame, bbox_px)
        if emb is None:
            return                      # no clear face this time
        match = self.gallery.match(emb)
        if match.person is None:
            state.unmatched += 1
            return
        pid = match.person.person_id
        state.votes[pid] += 1
        state.people[pid] = match.person
        state.best_score[pid] = max(state.best_score.get(pid, 0.0), match.score)

    def get(self, track_id: int) -> Identity:
        state = self._tracks.get(track_id)
        if state is None:
            return Identity()
        person = self._known(state)
        if person is not None:
            return Identity(
                category=person.category,
                person_id=person.person_id,
                name=person.name,
                score=state.best_score[person.person_id],
            )
        if state.unmatched >= MIN_UNMATCHED_FOR_UNKNOWN:
            return Identity(category=UNKNOWN)
        return Identity()

    def forget_except(self, active_ids: set[int]) -> None:
        """Drop state for tracks that have left the scene."""
        for tid in list(self._tracks):
            if tid not in active_ids:
                del self._tracks[tid]

    @staticmethod
    def _known(state: _TrackFaces) -> Optional[KnownPerson]:
        if not state.votes:
            return None
        pid, n = state.votes.most_common(1)[0]
        return state.people[pid] if n >= MIN_MATCH_VOTES else None
