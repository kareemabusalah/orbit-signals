"""Share of sky covered over ten US oil storage hubs, every day from 2013, from NASA MODIS. No price is loaded here."""
import csv
import datetime as dt
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import ee

sys.path.insert(0, ".")
import common

# The ten hubs listed by Mukherjee, Panayotov and Shon (2021), footnote 6. Town or tank farm centres.
HUBS = {"Cushing": (35.95, -96.75), "Patoka": (38.75, -89.10), "Clovelly": (29.47, -90.27), "Saint James": (30.00, -90.85),
        "Houston": (29.73, -95.13), "Beaumont-Nederland": (30.00, -94.03), "Corpus Christi": (27.82, -97.48),
        "Midland": (31.95, -102.15), "Wink": (31.78, -103.15), "Wichita Falls": (33.90, -98.50)}
# Places without an oil hub, for the control.
CONTROL = {"Spokane": (47.66, -117.43), "Boise": (43.62, -116.20), "Reno": (39.53, -119.81), "Fresno": (36.74, -119.79),
           "Phoenix": (33.45, -112.07), "Duluth": (46.79, -92.10), "Albany": (42.65, -73.76), "Bangor": (44.80, -68.77),
           "Raleigh": (35.78, -78.64), "Savannah": (32.08, -81.09)}
OUT, HALF = "projects/F_clouds_oil/outputs/cache", 10000  # metres either side of the centre
SETS = {"terra": "MODIS/061/MOD09GA", "aqua": "MODIS/061/MYD09GA"}


def quarter(job):
    name, year, q, places, tag = job
    path = f"{OUT}/{tag}{name}_{year}q{q}.csv"
    if os.path.exists(path):
        return 0
    a = dt.date(year, 3 * q - 2, 1)
    b = dt.date(year + q // 4, 3 * q % 12 + 1, 1)
    if a > dt.date.today():
        return 0
    boxes = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([x, y]).buffer(HALF).bounds(), {"hub": h}) for h, (y, x) in places.items()])

    def one(img):
        s = img.select("state_1km")
        k = s.bitwiseAnd(3)  # 0 clear, 1 cloudy, 2 mixed, 3 not set (taken as clear)
        c = k.eq(1).add(k.eq(2).multiply(0.5)).rename("cloud")
        return c.reduceRegions(boxes, ee.Reducer.mean().combine(ee.Reducer.count(), sharedInputs=True), 1000).map(
            lambda f: ee.Feature(None, {"d": img.date().format("YYYY-MM-dd"), "h": f.get("hub"), "c": f.get("mean"), "n": f.get("count")}))
    for wait in (5, 15, 30, 60, 0):
        try:
            got = ee.ImageCollection(SETS[name]).filterDate(a.isoformat(), b.isoformat()).map(one).flatten().getInfo()["features"]
            break
        except Exception as e:  # too many at once, or no answer in time
            print(name, year, q, str(e)[:80], flush=True)
            if not wait:
                raise
            time.sleep(wait)
    rows = [[f["properties"].get(k) for k in "dhcn"] for f in got]
    with open(path + ".part", "w", newline="") as f:
        csv.writer(f).writerows([["date", "hub", "cloud", "pixels"]] + sorted(rows, key=lambda r: (r[0], r[1])))
    os.replace(path + ".part", path)
    print(path, flush=True)
    return 1


if __name__ == "__main__":
    common.start()
    ee.data.setDeadline(120_000)  # milliseconds; a call hung for ten minutes on 24 Dec
    os.makedirs(OUT, exist_ok=True)
    places, tag = (CONTROL, "control_") if "control" in sys.argv else (HUBS, "")
    years = [int(a) for a in sys.argv[1:] if a != "control"] or range(2003, 2027)
    jobs = [(n, y, q, places, tag) for y in years for q in (1, 2, 3, 4) for n in SETS]
    with ThreadPoolExecutor(3) as ex:
        print("fetched", sum(ex.map(quarter, jobs)), "quarters")
