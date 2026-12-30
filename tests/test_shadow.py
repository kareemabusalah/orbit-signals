"""Run: pytest tests/test_shadow.py"""
import math

import numpy as np
import pytest

from orbit.shadow import shadow_ceiling

FLAT = -9999.0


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


def test_slanted_sun_points_the_shadow_the_right_way():
    dem = np.full((181, 181), FLAT)
    dem[90, 90] = 100                                 # one 100 m tower, sun 60 degrees east of north
    S = shadow_ceiling(dem, 1, 45, 60, 80)
    r, c = np.nonzero(S > 0)
    d, side = np.hypot(r - 90, c - 90), (r - 90) * math.sin(math.radians(60)) - (90 - c) * math.cos(math.radians(60))
    assert len(r) > 65 and (r > 90).any() and (c <= 90).all()    # shade runs to the southwest
    assert abs(side).max() < 1                                   # on one straight line
    assert np.allclose(S[r, c], 100 - d, atol=1)                 # and drops 1 m per metre
    assert 79 < d.max() < 81                                     # as far as reach, no further


def test_holes_shade_nothing_and_night_is_refused():
    dem = wall()
    dem[160:165] = np.nan
    assert np.allclose(shadow_ceiling(dem, 5, 30, 180, 800)[:150], shadow_ceiling(wall(), 5, 30, 180, 800)[:150])
    with pytest.raises(ValueError):
        shadow_ceiling(dem, 5, 0, 180, 800)
