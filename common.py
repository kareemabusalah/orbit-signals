"""Shared settings. Run this file to check that the setup works."""
import ee

EE_PROJECT = "orbit-signals"


def start():
    ee.Initialize(project=EE_PROJECT)


def patient(f, tries=6):
    """Wait and ask again when Earth Engine is busy or the connection drops."""
    import re
    import time
    for k in range(tries):
        try:
            return f()
        except Exception as e:
            if k == tries - 1 or not re.search("Too many|429|timed out|unavailable|internal|resolve|connection", str(e), re.I):
                raise
            time.sleep(10 * 2 ** k)


if __name__ == "__main__":
    start()
    square = ee.Geometry.Rectangle([500000, 4100000, 501000, 4101000], "EPSG:32612", False)
    km2 = square.area(1).getInfo() / 1e6
    assert abs(km2 - 1) < 0.01, km2
    print("setup works: Earth Engine answers and measures a 1 km square correctly")
