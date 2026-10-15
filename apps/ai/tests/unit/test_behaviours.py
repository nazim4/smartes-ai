"""Rule tests. Positives must fire, negatives must stay silent."""

from src.behaviours import car_door, fence_climb, loitering, restricted_night


def _assert_case(fixture, mod):
    hit = mod.check(fixture["history"], fixture["camera"], fixture["estate"])
    if fixture["label"] == "positive":
        assert hit is not None, f"missed positive: {fixture['path'].name}"
        assert "behaviour" in hit and "severity" in hit
    else:
        assert hit is None, f"false alarm: {fixture['path'].name} -> {hit}"


def test_fence_climb(fence_climb_fixture):
    _assert_case(fence_climb_fixture, fence_climb)


def test_restricted_night(restricted_night_fixture):
    _assert_case(restricted_night_fixture, restricted_night)


def test_car_door(car_door_fixture):
    _assert_case(car_door_fixture, car_door)


def test_loitering(loitering_fixture):
    _assert_case(loitering_fixture, loitering)


def test_severities():
    assert fence_climb.rule.severity == "HIGH"
    assert restricted_night.rule.severity == "HIGH"
    assert car_door.rule.severity == "MEDIUM"
    assert loitering.rule.severity == "MEDIUM"


def test_behaviour_names():
    assert fence_climb.rule.behaviour == "FENCE_CLIMB"
    assert loitering.rule.behaviour == "LOITERING"
    assert car_door.rule.behaviour == "CAR_DOOR_CHECKING"
    assert restricted_night.rule.behaviour == "RESTRICTED_AREA_NIGHT"
