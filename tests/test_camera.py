"""Made-up satellite, 475 km up, 3.2 m pixels. Run: pytest tests/test_camera.py"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "projects/H_geometry"))
from camera import fit, project

TRUE = np.array([40e3, -15e3, 475e3, 0.0316, 0.0842, 0.2, 475e3 / 3.2])
SIGMA = np.array([20, 20, 20, 2e-3, 2e-3, 2e-3, 150])
todo = pytest.mark.xfail(raises=NotImplementedError, reason="fit() is not written yet")


def points(rng, n):
    return np.c_[rng.uniform(-9e3, 9e3, (n, 2)), rng.uniform(0, 800, n)]


def trial(seed, noise=0.3, n=60):
    rng = np.random.default_rng(seed)
    ground = points(rng, n)
    image = project(TRUE, ground) + rng.normal(0, noise, (n, 2))
    start = TRUE + rng.normal(0, SIGMA)
    return start, *fit(ground, image, start, SIGMA, noise)


def test_point_below_the_satellite_is_the_image_centre():
    camera = np.array([100, 200, 475e3, 0, 0, 0, 1.5e5])
    assert np.allclose(project(camera, np.array([[100.0, 200, 0]])), 0)


def test_one_pixel_is_the_right_size_on_the_ground():
    camera = np.array([0, 0, 475e3, 0, 0, 0, 475e3 / 3.2])
    assert np.allclose(project(camera, np.array([[3.2, 0, 0], [0, 3.2, 0]])), [[1, 0], [0, -1]])


def test_height_error_moves_a_point_by_the_tangent_of_the_view_angle():
    tilt = np.array([475e3 * np.tan(np.radians(10)), 0, 475e3, 0, 0, 0, 475e3 / 3.2])
    a, b = project(tilt, np.array([[0.0, 0, 0], [0, 0, 10]]))
    assert abs(np.hypot(*(b - a)) * 3.2 - 10 * np.tan(np.radians(10))) < 0.01


@todo
def test_fit_places_new_points_well():
    new = points(np.random.default_rng(99), 500)
    start, camera, _ = trial(1)
    before, after = (np.sqrt(np.mean((project(c, new) - project(TRUE, new)) ** 2)) for c in (start, camera))
    assert before > 20 and after < 0.15


@todo
def test_fit_knows_its_own_error():
    runs = [trial(s) for s in range(200)]
    z = np.array([(c - TRUE) / np.sqrt(np.diag(v)) for _, c, v in runs])
    assert (np.abs(z.std(0) - 1) < 0.2).all()
