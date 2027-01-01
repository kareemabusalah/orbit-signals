"""Evening Sentinel-1 brightness of every lot and roof, 2017 to 2026, one track per store. Refused until the rules are public.
Usage: 03_radar.py get   (start it again after a break: finished stores are kept)"""
import json
import math
import os
from concurrent.futures import ThreadPoolExecutor

import common
import ee

HERE = "projects/C_parking_lots/outputs"
DIR = f"{HERE}/cache/radar"


def one(job):
    name, parts = job
    path = f"{DIR}/{name}.json"
    if os.path.exists(path):
        return 0
    lot, roof = (ee.Geometry(parts[k]) for k in ("lot", "roof"))
    col = (ee.ImageCollection("COPERNICUS/S1_GRD_FLOAT").filterBounds(lot).filterDate("2017-01-01", "2026-12-31")
           .filter(ee.Filter.eq("instrumentMode", "IW")).filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING"))
           .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV")))
    track = ee.Number(col.aggregate_array("relativeOrbitNumber_start").reduce(ee.Reducer.mode()))

    def f(im):
        v = im.select("VV")
        return ee.Feature(None, {"t": im.date().millis(), "lot": v.reduceRegion(ee.Reducer.mean(), lot, 10).get("VV"), "roof": v.reduceRegion(ee.Reducer.mean(), roof, 10).get("VV"),
                                 "track": im.get("relativeOrbitNumber_start"), "sat": im.get("platform_number")})
    F = common.patient(lambda: col.filter(ee.Filter.eq("relativeOrbitNumber_start", track)).map(f).getInfo()["features"])
    rows = [[p["t"], p["track"], p["sat"]] + [round(10 * math.log10(p[k]), 3) for k in ("lot", "roof")] for p in (x["properties"] for x in F) if p.get("lot") and p.get("roof")]
    json.dump(rows, open(path + ".part", "w"))
    os.replace(path + ".part", path)
    return 1


if __name__ == "__main__":
    assert os.path.exists(f"{HERE}/cache/LOCK_GC1"), "the rules are not public yet"
    common.start()
    os.makedirs(DIR, exist_ok=True)
    J = {}
    for x in json.load(open(f"{HERE}/lots.geojson"))["features"]:
        p = x["properties"]
        J.setdefault(f"{p['chain'].replace(' ', '_').replace(chr(39), '').replace('.', '')}_{p['lot']}", {})[p["part"]] = x["geometry"]

    def safe(job):
        try:
            return one(job)
        except Exception as e:
            return f"{job[0]}: {str(e)[:90]}"
    with ThreadPoolExecutor(8) as ex:
        R = list(ex.map(safe, J.items()))
    bad = [r for r in R if isinstance(r, str)]
    print(len(J), "stores,", sum(r == 1 for r in R), "new,", len(bad), "failed", bad[:3])
