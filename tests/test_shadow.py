"""Run: pytest tests/test_shadow.py"""
import math

import numpy as np
import pytest

from orbit.shadow import shadow_ceiling

FLAT = -9999.0
pytestmark = pytest.mark.xfail(raises=NotImplementedError, reason="shadow_ceiling() is not written yet")


def wall():
    dem = np.full((200, 200), FLAT)
    dem[150:155] = 300                      # a 300 m wall running east-west
    return dem


def test_shadow_falls_away_from_the_sun():
    S = shadow_ceiling(wall(), 5, 30, 180, 800)       # sun due south: shade on the north side only
    assert abs(S[110, 100] - (300 - 200 * math.tan(math.radians(30)))) < 0.1    # 40 cells, 200 m from the wall
    assert S[180, 100] < 0


def test_direction_turns_with_the_sun():
    south = shadow_ceiling(wall(), 5, 30, 180, 800)
    east = shadow_ceiling(wall().T, 5, 30, 90, 800)   # same wall turned, sun due east
    assert np.allclose(south, east.T, atol=0.1)


def test_low_sun_makes_longer_shadows():
    low, high = (shadow_ceiling(wall(), 5, e, 180, 800)[110, 100] for e in (20, 50))
    assert low > high


def test_open_ground_is_never_shaded():
    assert (shadow_ceiling(np.full((50, 50), FLAT), 5, 30, 160, 200) < 0).all()
