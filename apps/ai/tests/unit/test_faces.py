"""Tests for src/faces/ - gallery matching, identity voting, unknown-at-night rule.

No ONNX models are loaded: embeddings are hand-made unit vectors.
"""

from __future__ import annotations

from datetime import datetime

import numpy as np

from src.behaviours import unknown_night
from src.behaviours.base import CameraCtx, EstateCtx, TrackPoint
from src.faces.gallery import RESIDENT, UNKNOWN, UNVERIFIED, FaceGallery
from src.faces.identity import TrackIdentities


def _vec(i: int) -> np.ndarray:
    v = np.zeros(128, dtype=np.float32)
    v[i] = 1.0
    return v


ADA = _vec(0)
MUSA = _vec(1)
STRANGER = _vec(2)

PEOPLE = [
    {"personId": "p_ada", "name": "Ada Obi", "category": "RESIDENT", "photoUrls": ["ada.jpg"]},
    {"personId": "p_musa", "name": "Musa", "category": "STAFF", "photoUrls": ["musa.jpg"]},
]
PHOTOS = {"ada.jpg": ADA, "musa.jpg": MUSA}


def _gallery(people=PEOPLE) -> FaceGallery:
    g = FaceGallery()
    # load_image returns the "image"; embed passes it straight through
    g.sync(people, load_image=PHOTOS.get, embed=lambda img: img)
    return g


# --- gallery -----------------------------------------------------------------

def test_gallery_matches_enrolled_person():
    g = _gallery()
    assert len(g) == 2
    m = g.match(ADA)
    assert m.person is not None and m.person.name == "Ada Obi"
    assert m.score > 0.99


def test_gallery_rejects_stranger():
    assert _gallery().match(STRANGER).person is None


def test_gallery_sync_removes_people_and_skips_bad_entries():
    g = _gallery()
    g.sync(
        [PEOPLE[0], {"personId": "p_x", "category": "VISITOR", "photoUrls": ["ada.jpg"]}],
        load_image=PHOTOS.get,
        embed=lambda img: img,
    )
    assert len(g) == 1
    assert g.match(MUSA).person is None


def test_gallery_sync_only_downloads_changed_photos():
    calls = []

    def load(url):
        calls.append(url)
        return PHOTOS.get(url)

    g = FaceGallery()
    g.sync(PEOPLE, load_image=load, embed=lambda img: img)
    g.sync(PEOPLE, load_image=load, embed=lambda img: img)
    assert calls == ["ada.jpg", "musa.jpg"]


# --- identity voting -----------------------------------------------------------

def _identities(faces, gallery=None):
    """faces: list of embeddings (or None) returned on successive reads."""
    seq = list(faces)
    if gallery is None:
        gallery = _gallery()
    return TrackIdentities(gallery, embed=lambda frame, box: seq.pop(0) if seq else None)


FRAME = np.zeros((10, 10, 3), dtype=np.uint8)
BOX = (0.0, 0.0, 5.0, 10.0)


def _observe(ids, n, start=0.0):
    for i in range(n):
        ids.observe(1, start + i * 1.0, FRAME, BOX)


def test_two_matching_reads_name_the_person():
    ids = _identities([ADA, ADA])
    _observe(ids, 1)
    assert ids.get(1).category == UNVERIFIED       # one read is not enough
    _observe(ids, 1, start=1.0)
    ident = ids.get(1)
    assert ident.category == RESIDENT
    assert ident.as_dict()["name"] == "Ada Obi"


def test_three_unmatched_reads_make_unknown():
    ids = _identities([STRANGER, None, STRANGER, STRANGER])
    _observe(ids, 4)
    assert ids.get(1).category == UNKNOWN


def test_reads_are_rate_limited():
    ids = _identities([STRANGER] * 10)
    for i in range(10):
        ids.observe(1, i * 0.1, FRAME, BOX)        # 10 frames inside one second
    assert ids.get(1).category == UNVERIFIED


def test_empty_gallery_never_labels_unknown():
    ids = _identities([STRANGER] * 5, gallery=FaceGallery())
    _observe(ids, 5)
    assert ids.get(1).category == UNVERIFIED


def test_forget_except_drops_departed_tracks():
    ids = _identities([ADA, ADA])
    _observe(ids, 2)
    ids.forget_except(set())
    assert ids.get(1).category == UNVERIFIED


# --- unknown-at-night rule -----------------------------------------------------

ESTATE = EstateCtx(estate_id="est", night_hours={"from": "22:00", "to": "05:30"})
CAMERA = CameraCtx(camera_id="cam")


def _ts(hour: int) -> float:
    return datetime(2026, 10, 23, hour, 0).timestamp()


def _pt(t, identity, cls=0):
    return TrackPoint(t=t, cx=0.5, cy=0.9, bbox=(0.4, 0.5, 0.6, 0.9), cls=cls, identity=identity)


def test_unknown_at_night_fires():
    hit = unknown_night.check({7: [_pt(_ts(23), UNKNOWN)]}, CAMERA, ESTATE)
    assert hit is not None
    assert hit["behaviour"] == "UNKNOWN_PERSON_NIGHT"
    assert hit["track_id"] == 7


def test_unknown_in_daytime_is_silent():
    assert unknown_night.check({7: [_pt(_ts(14), UNKNOWN)]}, CAMERA, ESTATE) is None


def test_known_or_unverified_at_night_is_silent():
    history = {1: [_pt(_ts(23), RESIDENT)], 2: [_pt(_ts(23), UNVERIFIED)], 3: [_pt(_ts(23), None)]}
    assert unknown_night.check(history, CAMERA, ESTATE) is None
