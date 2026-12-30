"""Small Sentinel-1 and Sentinel-2 windows around a numbered building, within 15 days of a date. Cached.
Usage: 04_chips.py practice | test. "test" is refused until RULE_LOCKED.txt exists (the PROTOCOL.md line that fixes the image rule)."""
import csv
import datetime as dt
import importlib.util
import io
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import ee
import numpy as np

sys.path.insert(0, ".")
import common

HERE = "projects/G_data_centers"
CACHE = f"{HERE}/outputs/cache/chips"
LOCK = f"{HERE}/RULE_LOCKED.txt"
MARGIN, PX, DAYS = 150, 10, 15
S2 = ["B2", "B3", "B4", "B8", "B11"]
# Foreign sites and finished US buildings outside the test, read by hand from the same Epoch AI table. For practice only.
MORE = {"on": """China Unicom Hohhot: 4 5 @2024-12-31 | China Mobile Horinger: 2 @2024-08-19, 1 @2025-02-24 | EcoDataCenter 2: 1 2 @2026-08-17
Huawei Horinger: 1 @2025-02-24 | Oracle Batam: 1 2 @2025-06-13, 3 @2026-03-19 | DayOne Kempas: 3 4 @2026-01-22
Google Mesa: 1 @2025-07-01, 2 @2026-08-15 | QTS Richmond 1: 3 @2025-02-04, 4 @2025-06-03 | Meta Temple: 1 2 @2025-12-09
QTS Richmond 2: 1 2 @2025-02-04, 3 @2025-12-31 | Google The Dalles: 1 @2025-03-07, 2 @2026-04-29 | QTS Richmond 3: 1 @2026-02-13
Meta Kuna: 1 2 @2026-06-01 | Meta Eagle Mountain: 1 2 @2026-05-02 | Meta Aiken: 1 @2026-08-07 | Google Storey County: 2 @2025-06-30
Google Lancaster: 1 @2024-01-01, 2 @2025-10-31 | Meta-QTS Hillsboro 2: 1 2 @2025-04-14 | Microsoft SAT40: 1 @2024-05-24, 2 @2025-12-01
STACK Infrastructure NVA02: 1 @2024-10-01 | Microsoft SAT14: 1 @2026-03-31 | Vantage TX1: 1 @2026-02-15 | Google Pryor (North): 1 @2024-07-19
Meta Huntsville: 1 @2026-03-04 | AWS Berwick: 1 2 @2026-05-05 | Meta Montgomery: 1 2 @2026-06-18 | Meta Rosemount: 1 2 @2026-06-19
Google Omaha: 1 @2025-01-20 | Meta Eagle Mountain: 1 @2026-01-20 | Google Lancaster: 1 @2025-01-20, 2 @2026-01-30
Meta-QTS Hillsboro 2: 1 @2026-02-05 | AWS Berwick: 1 @2026-02-05 | STACK Infrastructure NVA02: 1 @2026-02-01""",
           "not_yet": """China Unicom Hohhot: 4 5 @2023-03-30, 6 7 8 @2024-07-30 | China Mobile Horinger: 1 2 @2023-03-01, 7 8 9 10 @2025-08-01
VNET Bayin Ulanqab: 1 2 @2024-03-25, 3 4 5 @2025-02-05 | Huawei Horinger: 1 4 @2023-10-08 | Envision Galaxy Ulanqab: 1 @2025-08-01
DayOne Kempas: 1 2 @2023-11-11 | Oracle Batam: 1 @2022-07-01 | OpenAI Stargate UAE: 1 2 @2025-06-09""",
        "part": """Meta Montgomery: 3 4 @2026-03-20 | Google Storey County: 3 @2026-04-13 | QTS Richmond 3: 2 @2025-02-04 | Google Omaha: 3 @2025-03-16
OpenAI Stargate Milam: 1 @2026-03-23 | Google Mesa: 2 @2025-07-01 | Meta Huntsville: 2 @2025-03-03 | Meta Bowling Green: 1 @2026-07-30"""}  # half built: looked at, never scored


def load(name):
    spec = importlib.util.spec_from_file_location("m", f"{HERE}/{name}")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def outlines(sites):
    """{(site, building): [ring, ...]} for the first outline with each number."""
    o, out = load("02_outlines.py"), {}
    for s in sites:
        for m in re.finditer(r'props="([^"]*)"', o.page(s)):
            if "FeatureCollection" in m[1]:
                for f in (o.find(json.loads(o.html.unescape(m[1]))) or {}).get("features", []):
                    p, g = f["properties"], f["geometry"]
                    if p.get("type") == "Building":
                        out.setdefault((s, str(p.get("buildingNumber"))), {
                            "Polygon": lambda c: c, "LineString": lambda c: [c + c[:1]], "MultiPolygon": lambda c: [r for q in c for r in q]}[g["type"]](g["coordinates"]))
    return out


def cases(use):
    rows = [r for r in csv.DictReader(open(f"{HERE}/outputs/hg1_split.csv")) if r["use"] == use]
    if use == "practice":
        d = load("01_draw.py")
        rows += [dict(use=use, truth=t, order="", site=s, building=str(b), date=day) for t in MORE for s, b, day, _ in d.rows(MORE[t], t)]
    return rows + [r | {"truth": "empty"} for r in rows if r["truth"] != "part"]


def move(rings, dx, dy):
    """The same outline, dx and dy metres away."""
    lat = np.radians(rings[0][0][1])
    return [[[x + dx / (111320 * np.cos(lat)), y + dy / 110574] for x, y in q] for q in rings]


def empty_place(rings):
    """Nearest of 24 moved outlines with no building or water within 50 m in ESA WorldCover 2021."""
    spots = [move(rings, d * np.sin(a), d * np.cos(a)) for d in (1500, 2500, 3500) for a in np.radians(range(0, 360, 45))]
    bad = ee.ImageCollection("ESA/WorldCover/v200").first().remap([50, 80], [1, 1], 0)
    fc = ee.FeatureCollection([ee.Feature(ee.Geometry.MultiPolygon([[q] for q in s], None, False).buffer(50, 5)) for s in spots])
    got = [f["properties"]["sum"] for f in bad.reduceRegions(fc, ee.Reducer.sum(), 10).getInfo()["features"]]
    return next((s for s, g in zip(spots, got) if g == 0), None)


def key(r):
    return re.sub(r"[^A-Za-z0-9]+", "-", f"{r['site']}_{r['building']}_{r['date']}" + "_empty" * (r["truth"] == "empty"))


def fetch(job):
    r, rings = job
    path = f"{CACHE}/{key(r)}.npz"
    if os.path.exists(path):
        return "cached"
    if r["truth"] == "empty":
        rings = empty_place(rings)
        if rings is None:
            return "no empty place: " + key(r)
    lon, lat = np.array(rings[0]).mean(0)
    crs = f"EPSG:{(32600 if lat >= 0 else 32700) + int((lon + 180) // 6) + 1}"
    poly = ee.Geometry.MultiPolygon([[q] for q in rings], None, False)
    box = np.array(poly.transform(crs, 0.1).bounds(0.1, crs).coordinates().getInfo()[0])
    x0, y0 = np.floor((box.min(0) - MARGIN) / PX) * PX
    x1, y1 = np.ceil((box.max(0) + MARGIN) / PX) * PX
    w, h = int((x1 - x0) / PX), int((y1 - y0) / PX)
    day = dt.date.fromisoformat(r["date"])
    a, b = str(day - dt.timedelta(DAYS)), str(day + dt.timedelta(DAYS + 1))
    pt = ee.Geometry.Point([float(lon), float(lat)])
    cs = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED")
    s2 = ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterDate(a, b).filterBounds(pt).linkCollection(cs, ["cs_cdf"])
    s2 = s2.map(lambda i: i.select(S2).updateMask(i.select("cs_cdf").gte(0.6)).toFloat())
    s1 = ee.ImageCollection("COPERNICUS/S1_GRD_FLOAT").filterDate(a, b).filterBounds(pt).filter(ee.Filter.eq("instrumentMode", "IW")).filter(
        ee.Filter.listContains("transmitterReceiverPolarisation", "VH")).select(["VV", "VH"])
    n2, n1 = ee.List([s2.size(), s1.size()]).getInfo()
    img = ee.Image.constant(ee.List.repeat(-1, 5)).rename(S2).toFloat() if not n2 else s2.median().unmask(-1)
    img = img.addBands(ee.Image.constant([-1, -1]).rename(["VV", "VH"]).toFloat() if not n1 else s1.mean().unmask(-1).toFloat())
    img = img.addBands(ee.Image.constant(0).paint(ee.FeatureCollection([ee.Feature(poly)]), 1).rename("inside").toFloat())
    raw = ee.data.computePixels({"expression": img, "fileFormat": "NPY", "grid": {"dimensions": {"width": w, "height": h}, "crsCode": crs,
          "affineTransform": {"scaleX": PX, "shearX": 0, "translateX": x0, "shearY": 0, "scaleY": -PX, "translateY": y1}}})
    z = np.load(io.BytesIO(raw))
    np.savez_compressed(path, **{c: z[c].astype("float32") for c in z.dtype.names}, n=[n2, n1])
    return "new"


if __name__ == "__main__":
    use = sys.argv[1]
    assert use == "practice" or os.path.exists(LOCK), "the image rule is not locked yet"
    os.makedirs(CACHE, exist_ok=True)
    R = cases(use)
    test_sites = {r["site"] for r in cases("test")}
    assert use in ("test", "unused") or not test_sites & {r["site"] for r in R}
    O = outlines(sorted({r["site"] for r in R}))
    miss = [key(r) for r in R if (r["site"], r["building"]) not in O]
    jobs = [(r, O[r["site"], r["building"]]) for r in R if (r["site"], r["building"]) in O]
    common.start()
    ee.data.setDeadline(60000)

    def safe(j):
        for k in range(3):
            try:
                return fetch(j)
            except Exception as e:
                err = f"{key(j[0])}: {e!r}"[:200]
        return err

    with ThreadPoolExecutor(6) as ex:
        got = list(ex.map(safe, jobs))
    print(len(jobs), "windows;", got.count("new"), "new;", got.count("cached"), "cached; no outline:", miss)
    print("\n".join(g for g in got if g not in ("new", "cached")))
