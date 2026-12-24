"""Small free aerial photo windows (USDA NAIP) around each tank, cached. No radar is read here."""
import csv
import io
import math
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import ee
import numpy as np

sys.path.insert(0, ".")
import common

DATES = {"2017": ("2017-05-07", "2017-05-09", 1.0), "2019": ("2019-08-12", "2019-08-13", 0.6),
         "2021": ("2021-05-06", "2021-05-07", 0.6), "2023": ("2023-06-15", "2023-06-16", 0.3)}
CACHE, HALF = "projects/E_oil_tanks/outputs/cache/naip", 75  # metres from the centre to the window's edge


def utm(lat, lon):
    return ee.Geometry.Point([lon, lat]).transform("EPSG:32614", 0.01).coordinates()


def fetch(job):
    t, year, x, y = job
    path = f"{CACHE}/{t['osm']}_{year}.npy"
    if os.path.exists(path):
        return 0
    a, b, px = DATES[year]
    n = round(2 * HALF / px)
    img = ee.ImageCollection("USDA/NAIP/DOQQ").filterDate(a, b).filterBounds(ee.Geometry.Point([float(t["lon"]), float(t["lat"])])).mosaic()
    raw = ee.data.computePixels({"expression": img.select(["R", "G", "B", "N"]), "fileFormat": "NPY", "grid": {
        "dimensions": {"width": n, "height": n}, "crsCode": "EPSG:32614",
        "affineTransform": {"scaleX": px, "shearX": 0, "translateX": x - HALF, "shearY": 0, "scaleY": -px, "translateY": y + HALF}}})
    z = np.load(io.BytesIO(raw))
    np.save(path, np.stack([z[c] for c in "RGBN"], -1).astype("uint8"))
    return 1


if __name__ == "__main__":
    common.start()
    os.makedirs(CACHE, exist_ok=True)
    T = list(csv.DictReader(open("projects/E_oil_tanks/outputs/tanks.csv")))
    xy = ee.List([utm(float(t["lat"]), float(t["lon"])) for t in T]).getInfo()
    jobs = [(t, y, *p) for t, p in zip(T, xy) for y in DATES]
    with ThreadPoolExecutor(6) as ex:
        print("downloaded", sum(ex.map(fetch, jobs)), "of", len(jobs))
