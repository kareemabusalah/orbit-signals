"""Which campuses were built after 2017 and drain into a pond that was already there? No water colour is looked at.

    python projects/I_muddy_water/02_ponds.py new      share of roof ground that was already built in 2017 and is built in 2025
    python projects/I_muddy_water/02_ponds.py ponds    ponds downstream of the new campuses, and other ponds nearby
"""
import csv
import io
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
import rasterio.features
from scipy import ndimage as nd
from shapely.geometry import shape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
OUT, CACHE = HERE / "outputs", HERE / "outputs" / "cache" / "ponds"
HALF_KM, MAX_KM, GAP_M, MIN_INNER = 6, 5, 60, 9     # chip half width; longest way down; ponds nearer to a roof are part of the site; 10 m pixels off the shore
# Companies and places of the promise test (HG2). Nothing here may look at them.
PROMISE = ("applied digital", "core scientific", "coreweave", "galaxy", "riot", "terawulf", "cipher", "iren", "nebius", "whitefiber", "bitfarms", "keel", "bitdeer")
D8 = {1: (0, 1), 2: (1, 1), 4: (1, 0), 8: (1, -1), 16: (0, -1), 32: (-1, -1), 64: (-1, 0), 128: (-1, 1)}


def campuses():
    c = gpd.read_file(OUT / "campuses.geojson")
    g = []
    for f in ("outlines", "outlines_drawn"):
        for x in json.loads((ROOT / "projects/G_data_centers/outputs" / f"{f}.geojson").read_text(encoding="utf-8"))["features"]:
            s = x["properties"]["site"].lower()
            if f == "outlines_drawn" or any(w in s for w in (*PROMISE, "barber lake", "lake mariner")):
                g.append(shape(x["geometry"]))
    zone = gpd.GeoSeries(g, crs=4326).to_crs(5070).buffer(3000).union_all()
    named = (c.name.fillna("") + " " + c.operator.fillna("")).str.lower().apply(lambda s: any(w in s.replace("-", " ").split() or (" " in w and w in s) for w in PROMISE))
    out = named | c.to_crs(5070).intersects(zone)
    print(int(out.sum()), "campuses left out because of the promise test")
    return c[~out].reset_index(drop=True)


def new():
    import ee
    c = campuses()

    def built(y):
        d = ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1").filterDate(f"{y}-05-01", f"{y}-10-01").select(["built", "bare"])
        return d.mean().rename([f"built{y}", f"bare{y}"])

    im = built(2017).addBands(built(2025))

    def part(k):
        fc = ee.FeatureCollection([ee.Feature(ee.Geometry(g.__geo_interface__), {"id": int(i)}) for i, g in zip(c.id[k:k + 15], c.geometry[k:k + 15].simplify(1e-5))])
        return [f["properties"] for f in im.reduceRegions(fc, ee.Reducer.mean(), 10, tileScale=4).getInfo()["features"]]

    with ThreadPoolExecutor(6) as ex:
        r = [x for p in ex.map(part, range(0, len(c), 15)) for x in p]
    k = ["id", "built2017", "bare2017", "built2025", "bare2025"]
    with open(OUT / "built.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, k)
        w.writeheader()
        w.writerows({j: round(x[j], 3) if isinstance(x.get(j), float) else x.get(j) for j in k} for x in r)
    v = [x for x in r if x.get("built2017") is not None and x.get("built2025") is not None]
    print(len(v), "campuses with a value;", sum(x["built2017"] < 0.3 and x["built2025"] > 0.45 for x in v), "were mostly not built in 2017 and are built in 2025")


def grab(im, x0, y1, step, n):
    import ee
    raw = ee.data.computePixels({"expression": im, "fileFormat": "GEO_TIFF", "grid": {"dimensions": {"width": n, "height": n}, "crsCode": "EPSG:4326",
                                 "affineTransform": {"scaleX": step, "shearX": 0, "translateX": x0, "shearY": 0, "scaleY": -step, "translateY": y1}}})
    with rasterio.open(io.BytesIO(raw)) as s:
        return s.read(1)


def way_down(d, starts, step_km, lat, limit):
    """Cells that water from the start cells runs through, with the distance in km. d: flow direction codes."""
    path = {}
    for r, t in starts:
        km = 0.0
        while 0 <= r < d.shape[0] and 0 <= t < d.shape[1] and km <= limit and path.get((r, t), 1e9) > km:
            path[r, t] = km
            m = D8.get(int(d[r, t]))
            if m is None:
                break
            r, t, km = r + m[0], t + m[1], km + step_km * np.hypot(m[0], m[1] * np.cos(np.radians(lat)))
    return path


def one(row):
    import ee
    f = CACHE / f"{row.id}.json"
    if f.exists():
        return json.loads(f.read_text())
    c = row.geometry.centroid
    s, q = 1 / 1200, 9                              # flow map about 93 m, water map about 10 m
    n = int(2 * HALF_KM / 111.2 / s)
    x0, y1 = round((c.x - n * s / 2) / s) * s, round((c.y + n * s / 2) / s) * s
    d = grab(ee.Image("MERIT/Hydro/v1_0_1").select("dir").unmask(0).toInt16(), x0, y1, s, n)
    w = ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1").filterDate("2017-06-01", "2017-10-01").select("water").mean().unmask(0).multiply(100).toUint8()
    wet = grab(w, x0, y1, s / q, n * q) >= 50
    inner = nd.binary_erosion(wet, np.ones((3, 3)))
    lab, k = nd.label(wet)
    roof = rasterio.features.rasterize([(row.geometry, 1)], (n * q, n * q), transform=rasterio.transform.from_origin(x0, y1, s / q, s / q), all_touched=True)
    away = nd.distance_transform_edt(roof == 0) * s / q * 111200
    path = way_down(d, set(zip(*(i // q for i in np.nonzero(roof)))), s * 111.2, c.y, MAX_KM)
    hit = {}
    for (r, t), km in path.items():
        for i in np.unique(lab[r * q:r * q + q, t * q:t * q + q]):
            if i:
                hit[int(i)] = min(hit.get(int(i), 1e9), km)
    ids = np.arange(1, k + 1)
    size, near = nd.sum(inner, lab, ids), nd.minimum(away, lab, ids) if k else []
    pos = nd.center_of_mass(wet, lab, ids) if k else []
    ponds = [dict(down_km=round(float(hit[i]), 2) if i in hit else None, inner=int(size[i - 1]), roof_m=round(float(near[i - 1])),
                  lon=round(x0 + (pos[i - 1][1] + 0.5) * s / q, 5), lat=round(y1 - (pos[i - 1][0] + 0.5) * s / q, 5)) for i in ids if size[i - 1] >= MIN_INNER]
    r = dict(id=int(row.id), name=row["name"] or row["operator"] or "", lon=round(c.x, 5), lat=round(c.y, 5), ponds=ponds)
    f.write_text(json.dumps(r))
    return r


def ponds():
    CACHE.mkdir(parents=True, exist_ok=True)
    b = {int(x["id"]): x for x in csv.DictReader(open(OUT / "built.csv"))}
    ok = [i for i, x in b.items() if x["built2017"] and x["built2025"] and float(x["built2017"]) < 0.3 and float(x["built2025"]) > 0.45]
    c = campuses()
    c = c[c.id.isin(ok)]
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(one, [r for _, r in c.iterrows()]))
    good = lambda p, km: p["down_km"] is not None and p["down_km"] <= km and p["roof_m"] >= GAP_M
    rows = [dict(r, down=[p for p in r["ponds"] if good(p, MAX_KM)], other=[p for p in r["ponds"] if p["down_km"] is None and p["roof_m"] >= 500]) for r in res]
    (OUT / "ponds.json").write_text(json.dumps(rows))
    print(len(rows), "campuses built after 2017")
    for km in (1, 2, 3, 5):
        print(f"  a pond within {km} km downstream: {sum(any(good(p, km) for p in r['ponds']) for r in rows)}, of these with 3 or more other ponds nearby: "
              f"{sum(any(good(p, km) for p in r['ponds']) and len(r['other']) >= 3 for r in rows)}")


def check():
    d = np.full((5, 5), 1)                          # everything flows east
    p = way_down(d, [(2, 1)], 0.1, 0, 5)
    assert sorted(p) == [(2, 1), (2, 2), (2, 3), (2, 4)] and abs(p[2, 4] - 0.3) < 1e-9
    assert len(way_down(np.array([[1, 16]]), [(0, 0)], 1, 0, 50)) == 2      # two cells pointing at each other: stops
    assert len(way_down(d, [(2, 0)], 1.0, 0, 2)) == 3                       # the limit holds


if __name__ == "__main__":
    check()
    import common
    common.start()
    {"new": new, "ponds": ponds}[sys.argv[1]]()
