"""
The face gallery: the enrolled people of one estate.

Estate admins upload photos of residents and staff in the Smartes app.
The estate app lists them in GET /api/ai/config under each estate:

    "people": [
        {"personId": "p_1", "name": "Ada Obi", "category": "RESIDENT",
         "photoUrls": ["https://.../ada.jpg"]},
        ...
    ]

The gallery downloads each photo once, keeps the face embeddings in
memory only, and answers "who is this face?" with a cosine-similarity
match. Nothing is written to disk.
"""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass
from typing import Callable, Optional

import numpy as np

log = logging.getLogger(__name__)

RESIDENT = "RESIDENT"
STAFF = "STAFF"
UNKNOWN = "UNKNOWN"          # face seen clearly, matches no one enrolled
UNVERIFIED = "UNVERIFIED"    # no clear face seen yet (back turned, too far, dark)

KNOWN_CATEGORIES = {RESIDENT, STAFF}

# SFace's published cosine threshold. Higher = stricter (fewer false matches,
# more "UNKNOWN"). Tune on real estate footage before going live.
MATCH_THRESHOLD = 0.363


@dataclass
class KnownPerson:
    person_id: str
    name: str
    category: str
    embeddings: np.ndarray          # shape (n_photos, 128), L2-normalised


@dataclass
class FaceMatch:
    person: Optional[KnownPerson]
    score: float


class FaceGallery:
    """Thread-safe store of enrolled faces for one estate."""

    def __init__(self, threshold: float = MATCH_THRESHOLD):
        self.threshold = threshold
        self._people: dict[str, KnownPerson] = {}
        self._photo_keys: dict[str, tuple[str, ...]] = {}
        self._lock = threading.Lock()

    def __len__(self) -> int:
        return len(self._people)

    def match(self, embedding: np.ndarray) -> FaceMatch:
        """Best enrolled match for one face, or person=None if below threshold."""
        with self._lock:
            people = list(self._people.values())
        best: Optional[KnownPerson] = None
        best_score = -1.0
        for person in people:
            score = float(np.max(person.embeddings @ embedding))
            if score > best_score:
                best, best_score = person, score
        if best is None or best_score < self.threshold:
            return FaceMatch(person=None, score=max(best_score, 0.0))
        return FaceMatch(person=best, score=best_score)

    def sync(
        self,
        people: list[dict],
        load_image: Callable[[str], Optional[np.ndarray]],
        embed: Callable[[np.ndarray], Optional[np.ndarray]],
    ) -> None:
        """
        Bring the gallery in line with the estate's people list.
        Only people whose photos changed are re-downloaded.
        """
        wanted_ids = set()
        for p in people:
            person_id = str(p.get("personId", ""))
            category = str(p.get("category", "")).upper()
            if not person_id or category not in KNOWN_CATEGORIES:
                continue
            wanted_ids.add(person_id)

            photo_key = tuple(p.get("photoUrls") or [])
            if self._photo_keys.get(person_id) == photo_key:
                if person_id in self._people:
                    self._people[person_id].name = p.get("name", "")
                    self._people[person_id].category = category
                continue

            embeddings = []
            for url in photo_key:
                image = load_image(url)
                if image is None:
                    log.warning("could not load photo for %s: %s", person_id, url)
                    continue
                emb = embed(image)
                if emb is None:
                    log.warning("no clear face in photo for %s: %s", person_id, url)
                    continue
                embeddings.append(emb)

            self._photo_keys[person_id] = photo_key
            if not embeddings:
                with self._lock:
                    self._people.pop(person_id, None)
                continue

            with self._lock:
                self._people[person_id] = KnownPerson(
                    person_id=person_id,
                    name=p.get("name", ""),
                    category=category,
                    embeddings=np.stack(embeddings),
                )

        with self._lock:
            for person_id in list(self._people):
                if person_id not in wanted_ids:
                    del self._people[person_id]
        for person_id in list(self._photo_keys):
            if person_id not in wanted_ids:
                del self._photo_keys[person_id]

        log.info("face gallery synced: %d people enrolled", len(self._people))
