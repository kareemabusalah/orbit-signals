"""When was the ground cleared? Two ways, tested on the clearing dates that Epoch AI wrote down.

A: Dynamic World (a neural network) says how likely each pixel is bare or built.   B, the simple guess: NDVI falls and stays low.
    python projects/I_muddy_water/03_clearing.py fetch     land series of the Epoch sites
    python projects/I_muddy_water/03_clearing.py score
"""
import csv
import datetime as dt
import importlib.util
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import shapely.geometry as sg

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("ponds", HERE / "02_ponds.py")
p2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p2)
CACHE = HERE / "outputs" / "cache" / "land"
FIRST = "2016-01-01"


def epoch_sites():
    """{site: (first clearing date, [outline of each building])}, US sites of Epoch AI without those of the promise test."""
    b = {}
    for x in json.loads((ROOT / "projects/G_data_centers/outputs/outlines.geojson").read_text(encoding="utf-8"))["features"]:
        b.setdefault(x["properties"]["site"], []).append(sg.shape(x["geometry"]))
    d = {}
    for r in csv.DictReader(open(ROOT / "data/datacenters/epoch/data_center_timelines.csv", encoding="utf-8")):
        if re.search(r"land clearing|clearing begins|clearing of land|ground.?breaking|breaks ground", r["Construction status"], re.I):
            d[r["Data center"]] = min(d.get(r["Data center"], "9"), r["Date"])
    bad = (*p2.PROMISE, "barber lake", "lake mariner")
    return {s: (d[s], g) for s, g in b.items() if s in d and d[s] >= "2017-06" and not any(w in s.lower() for w in bad)}


def series(geoms):
    """[date, bare or built, NDVI] of the ground under each building, one row per clear image and building."""
    import ee
    fc = ee.FeatureCollection([ee.Feature(ee.Geometry(sg.mapping(g)), {"b": i}) for i, g in enumerate(geoms)])
    s2 = ee.ImageCollection("COPERNICUS/S2_HARMONIZED")
    dw = ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1").filterBounds(fc).filterDate(FIRST, "2026-12-01").linkCollection(s2, ["B8", "B4"])

    def f(im):
        x = im.select("bare").add(im.select("built")).rename("open").addBands(im.normalizedDifference(["B8", "B4"]).rename("ndvi"))
        r = x.reduceRegions(fc, ee.Reducer.mean(), 20)
        return ee.Feature(None, {"t": im.date().format("YYYY-MM-dd"), "o": r.aggregate_array("open"), "n": r.aggregate_array("ndvi"), "k": r.aggregate_array("b"), "m": r.filter(ee.Filter.notNull(["open"])).aggregate_array("b")})

    out = []
    for y in range(2016, 2027):
        for x in patient(dw.filterDate(f"{y}-01-01", f"{y + 1}-01-01").map(f).getInfo)["features"]:
            q = x["properties"]
            out += [[q["t"], b, round(o, 3), round(v, 3)] for b, o, v in zip(q["m"], q["o"], q["n"])]
    return out


def patient(f, tries=6):
    """Wait and ask again when Earth Engine is busy."""
    import ee
    for k in range(tries):
        try:
            return f()
        except ee.EEException as e:
            if k == tries - 1 or not re.search("Too many|429|timed out|unavailable|internal", str(e), re.I):
                raise
            time.sleep(10 * 2 ** k)


def pond_sites():
    """{id: ("", [outline of each roof])}, the new campuses with a pond downstream."""
    c = p2.gpd.read_file(p2.OUT / "campuses.geojson").set_index("id").geometry
    ids = [r["id"] for r in json.loads((p2.OUT / "ponds.json").read_text()) if r["down"]]
    parts = {i: sorted(getattr(c[i], "geoms", [c[i]]), key=lambda g: -g.area) for i in ids}
    return {f"osm {i}": ("", [g.simplify(1e-5) for g in v]) for i, v in parts.items()}


def fetch(sites=None):
    CACHE.mkdir(parents=True, exist_ok=True)

    def go(kv):
        s, (_, g) = kv
        f = CACHE / (re.sub(r"\W+", "_", s) + ".json")
        if not f.exists():
            f.write_text(json.dumps(series(g[:12])))
        return s, len(json.loads(f.read_text()))

    with ThreadPoolExecutor(2) as ex:
        for s, n in ex.map(go, (sites or epoch_sites()).items()):
            print(s, n, flush=True)


def cleared(rows, kind, jump, keep=5):
    """First date after which `keep` clear images in a row differ from the same time of earlier years by more than `jump`."""
    x = {}
    for t, _, o, v in rows:
        x.setdefault(t, []).append(o if kind == "open" else -v)
    t = sorted(x)
    y = np.array([np.mean(x[a]) for a in t])
    day = np.array([dt.date.fromisoformat(a).toordinal() for a in t])
    doy = day % 365.25
    run = 0
    for i in range(len(t)):
        season = np.minimum(abs(doy[:i] - doy[i]), 365.25 - abs(doy[:i] - doy[i])) <= 45
        old = y[:i][season & (day[:i] < day[i] - 180)]
        if len(old) < 4:
            continue
        run = run + 1 if y[i] - np.median(old) > jump else 0
        if run == keep:
            return t[i - keep + 1]
    return None


def score():
    S = {s: v for s, v in epoch_sites().items() if (CACHE / (re.sub(r"\W+", "_", s) + ".json")).exists()}
    data = {s: json.loads((CACHE / (re.sub(r"\W+", "_", s) + ".json")).read_text()) for s in S}

    def first(s, kind, jump):
        b = {}
        for r in data[s]:
            b.setdefault(r[1], []).append(r)
        d = [cleared(v, kind, jump) for v in b.values()]
        d = [x for x in d if x]
        return min(d) if d else None

    def err(s, kind, j):
        d = first(s, kind, j)
        return 9999 if d is None else (dt.date.fromisoformat(d) - dt.date.fromisoformat(S[s][0])).days

    for kind, grid in (("open", (0.15, 0.2, 0.3, 0.4, 0.5)), ("ndvi", (0.1, 0.15, 0.2, 0.25, 0.3))):
        e = {j: np.array([err(s, kind, j) for s in S]) for j in grid}
        out = []
        for i in range(len(S)):                     # the threshold is chosen on the other sites
            o = np.arange(len(S)) != i
            best = max(grid, key=lambda j: ((abs(e[j][o]) <= 60).mean(), -np.median(abs(e[j][o]))))
            out.append(e[best][i])
        out = np.array(out)
        print(f"{kind}: {len(S)} sites, within 60 days {np.mean(abs(out) <= 60):.0%}, within 120 days {np.mean(abs(out) <= 120):.0%}, median error {np.median(out):.0f} days, none found {np.sum(out == 9999)}")
        print("   ", sorted(int(x) for x in out))


def check():
    d = [dt.date(2018, 1, 1) + dt.timedelta(10 * i) for i in range(150)]
    v = [0.5 + 0.2 * np.sin(2 * np.pi * x.timetuple().tm_yday / 365) for x in d]
    rows = lambda cut: [[str(x), 0, 0.1 if x < cut else 0.8, a if x < cut else 0.1] for x, a in zip(d, v)]
    c = dt.date(2020, 9, 1)
    for k, j in (("open", 0.3), ("ndvi", 0.2)):
        got = dt.date.fromisoformat(cleared(rows(c), k, j))
        assert 0 <= (got - c).days <= 10, (k, got)
        assert cleared(rows(dt.date(2030, 1, 1)), k, j) is None       # winter alone is not clearing


if __name__ == "__main__":
    check()
    if sys.argv[1] == "fetch":
        import common
        common.start()
        fetch(pond_sites() if sys.argv[2:] == ["ponds"] else None)
    else:
        score()
