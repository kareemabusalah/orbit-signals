"""Where a shadow falls on a lake, and what water level that implies."""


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
    """
    raise NotImplementedError("Kareem writes this one. Check it with: pytest tests/test_shadow.py")
