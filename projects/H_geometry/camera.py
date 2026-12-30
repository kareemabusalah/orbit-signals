"""A frame camera in orbit: where a ground point lands in the image, and how to correct the camera from known points."""
import numpy as np
from scipy.spatial.transform import Rotation

LOOK_DOWN = np.diag([1.0, -1.0, -1.0])


def project(camera, ground):
    """Image position (column, row) in pixels from the image centre, for ground points in local metres (east, north, up).

    camera  x, y, z of the satellite in metres; three small turns in radians about its own axes; focal length in pixels
    """
    x = (ground - camera[:3]) @ (Rotation.from_euler("xyz", camera[3:6]).as_matrix() @ LOOK_DOWN).T
    return camera[6] * x[:, :2] / x[:, 2:]


def fit(ground, image, start, sigma, pixel_sigma):
    """Best camera from points seen both on the ground and in the image. Returns the camera and its 7 x 7 covariance.

    start, sigma   first guess of the seven numbers, and how far off each may be (one standard deviation)
    pixel_sigma    measuring error of one image position, in pixels

    Make the sum of two parts as small as possible:
        ((image - project(camera, ground)) / pixel_sigma) ** 2    the points should land where they were seen
        ((camera - start) / sigma) ** 2                           the camera should stay near the first guess
    The second part is needed: from 475 km a small move and a small turn look almost the same.
    Solved by Gauss-Newton in units of sigma, because metres and radians would scale the equations badly.
    """
    def residuals(u):
        miss = (project(start + sigma * u, ground) - image) / pixel_sigma
        return np.r_[miss.ravel(), u]

    u, h = np.zeros(7), 1e-4
    for _ in range(20):
        J = np.array([residuals(u + e) - residuals(u - e) for e in h * np.eye(7)]).T / (2 * h)
        step = np.linalg.solve(J.T @ J, -J.T @ residuals(u))
        u = u + step
        if np.abs(step).max() < 1e-6:
            return start + sigma * u, np.linalg.inv(J.T @ J) * np.outer(sigma, sigma)
    raise RuntimeError("the camera fit did not settle in 20 steps")
