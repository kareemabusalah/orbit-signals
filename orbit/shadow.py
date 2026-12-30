"""Where a shadow falls on a lake, and what water level that implies."""
import math

import numpy as np


def shadow_ceiling(dem, cell, elevation, azimuth, reach):
    """Height of the shadow plane above every cell of a terrain map.

    dem        2-D array of terrain heights in metres; row 0 is north
    cell       size of one cell in metres
    elevation  sun height above the horizon in degrees
    azimuth    sun direction in degrees clockwise from north
    reach      longest shadow to follow, in metres

    Stand at a cell and walk toward the sun. Terrain at distance d and height h shades you up to
    h - d * tan(elevation). The answer for the cell is the highest such value along the walk.
    Water at level z is in shadow where the result is above z.
    Holes in the terrain (nan) shade nothing. Where the walk meets no terrain the answer is -inf.
    """
    if elevation <= 0:
        raise ValueError("the sun is not up")
    drop = math.tan(math.radians(elevation))
    east, north = math.sin(math.radians(azimuth)), math.cos(math.radians(azimuth))
    dem = np.asarray(dem, dtype=float)
    rows, cols = dem.shape
    best = np.full(dem.shape, -np.inf)
    for step in range(1, int(reach / cell) + 1):
        down, right = round(-step * north), round(step * east)    # from the cell to the terrain, in rows and columns
        if abs(down) >= rows or abs(right) >= cols:               # walked off the map
            break
        here = best[max(0, -down):rows - max(0, down), max(0, -right):cols - max(0, right)]
        there = dem[max(0, down):rows + min(0, down), max(0, right):cols + min(0, right)]
        np.fmax(here, there - step * cell * drop, out=here)
    return best
