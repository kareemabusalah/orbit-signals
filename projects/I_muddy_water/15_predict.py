"""How much land will a data center clear? Learned on US campuses, tested once on campuses in other countries.

Nothing about the land of the sites abroad is read until the rules are in PROTOCOL.md.
    python projects/I_muddy_water/15_predict.py fetch us|world
"""
import importlib.util
import io
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("green", HERE / "08_green.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
CACHE, WORLD = m.OUT / "cache" / "predict", m.OUT / "world"
PX, HALF = 30, 6000                                             # metres
BEFORE, AFTER = (2016, 2017), (2025, 2026)
LAND = ("built", "bare", "trees", "crops", "grass", "shrub_and_scrub", "water")


def sites(where):
    if where == "us":
        g = gpd.read_file(m.OUT / "campuses.geojson")
        return g[g.id.isin(m.new_ids())].reset_index(drop=True)
    g, b = gpd.read_file(WORLD / "campuses.geojson"), pd.read_csv(WORLD / "built.csv").set_index("id")
    new = b.index[(b.built2017 < 0.3) & (b.built2025 > 0.45)]    # the same rule as for the US list
    return g[g.id.isin(new)].reset_index(drop=True)


def season(lat, y):
    """The local summer; the whole year in the tropics, where clouds leave too little of one season."""
    return (f"{y}-06-01", f"{y}-09-16") if lat > 23.4 else (f"{y - 1}-12-01", f"{y}-03-16") if lat < -23.4 else (f"{y}-01-01", f"{y + 1}-01-01")


def picture(g):
    """Bands: for before and after, the chance of each kind of land (Dynamic World, 0 to 100) and NDVI (100 + 100 x NDVI, 0 = no value)."""
    import ee
    c = gpd.GeoSeries([g], crs=4326)
    crs = c.estimate_utm_crs()
    p, lat, n = c.to_crs(crs).iloc[0].centroid, c.iloc[0].centroid.y, 2 * HALF // PX
    x0, y0 = round((p.x - HALF) / PX) * PX, round((p.y + HALF) / PX) * PX
    box = ee.Geometry.Rectangle([x0, y0 - n * PX, x0 + n * PX, y0], str(crs), False)

    def ndvi(im):
        ok = im.select("QA_PIXEL").bitwiseAnd(0b10111110).eq(0)
        return im.select(["SR_B5", "SR_B4"]).multiply(2.75e-5).add(-0.2).max(0.001).normalizedDifference().updateMask(ok)

    bands = []
    for when, years in (("before", BEFORE), ("after", AFTER)):
        pick = lambda name: ee.ImageCollection(name).filterBounds(box).filter(ee.Filter.Or(*[ee.Filter.date(*season(lat, y)) for y in years]))
        bands.append(pick("GOOGLE/DYNAMICWORLD/V1").select(LAND).mean().multiply(100).round().unmask(255).toUint8().rename([f"{k}_{when}" for k in LAND]))
        sat = pick("LANDSAT/LC08/C02/T1_L2").merge(pick("LANDSAT/LC09/C02/T1_L2"))
        bands.append(sat.map(ndvi).median().multiply(100).add(100).round().unmask(0).toUint8().rename(f"ndvi_{when}"))
    ask = {"expression": ee.Image.cat(bands), "fileFormat": "GEO_TIFF", "grid": {"dimensions": {"width": n, "height": n}, "crsCode": str(crs),
           "affineTransform": {"scaleX": PX, "shearX": 0, "translateX": x0, "shearY": 0, "scaleY": -PX, "translateY": y0}}}
    with rasterio.open(io.BytesIO(m.p3.patient(lambda: ee.data.computePixels(ask)))) as s:
        return s.read()


def fetch(where):
    CACHE.mkdir(parents=True, exist_ok=True)
    s = sites(where)

    def go(a):
        f = CACHE / f"{a[0]}.npz"
        if not f.exists():
            np.savez_compressed(f, a=picture(a[1]))

    with ThreadPoolExecutor(3) as ex:
        list(ex.map(go, zip(s.id, s.geometry)))
    print(where, len(s), "sites,", sum((CACHE / f"{i}.npz").exists() for i in s.id), "fetched")


if __name__ == "__main__":
    import common
    common.start()
    {"fetch": fetch}[sys.argv[1]](sys.argv[2])
