"""What stands now on the plots that lost their green, 500 to 1,000 m from the roofs? Looked at after GR1, which does not change.

    python projects/I_muddy_water/14_plots.py list      cleared plots, and a sample drawn by area -> outputs/plots.csv
    python projects/I_muddy_water/14_plots.py chips     photo pairs of the sample -> outputs/cache/plots/
    python projects/I_muddy_water/14_plots.py now       the same squares in summer 2026, Sentinel-2, because the photos end in 2022 or 2023
    python projects/I_muddy_water/14_plots.py count     shares from outputs/plot_labels.csv (labelled by eye)
"""
import importlib.util
import io
import json
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy import ndimage as nd

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("green", HERE / "08_green.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
SMALL, N, CHIPS = 6, 120, m.OUT / "cache" / "plots"             # smallest plot in 30 m pixels (0.5 ha); size of the sample


def plots(i, g, avoid, more):
    v, lc, seal, me, far = m.load(i, g, avoid, more)
    ring = (me > 500) & (me <= 1000)
    r = m.excess(v, lc, seal, far, ring, m.OLD, m.NEW, "boosted trees")
    lab, n = nd.label(np.nan_to_num(r) < -0.2, np.ones((3, 3)))
    crs, T, _ = m.grid(g.geometry[g.id == i].iloc[0])
    out = []
    for k in range(1, n + 1):
        y, x = np.nonzero(lab == k)
        if len(y) >= SMALL:
            j = np.argmin((y - y.mean()) ** 2 + (x - x.mean()) ** 2)      # the plot's own pixel nearest to its middle
            p = gpd.GeoSeries.from_xy([T.c + (x[j] + 0.5) * m.PX], [T.f - (y[j] + 0.5) * m.PX], crs=crs).to_crs(4326).iloc[0]
            out.append(dict(campus=i, lon=p.x, lat=p.y, ha=round(len(y) * 0.09, 2), away_m=int(me[y, x].min()), crs=str(crs)))
    return out


def list_():
    R = json.loads((m.OUT / "green_campuses.json").read_text())
    g, avoid, more = m.roofs()
    with ThreadPoolExecutor(4) as ex:
        p = pd.DataFrame([x for z in ex.map(lambda i: plots(int(i), g, avoid, more), R) for x in z])
    p["case"] = [R[str(i)]["case"] for i in p.campus]
    p["plot"] = p.index
    s = np.random.default_rng(0).choice(len(p), N, replace=True, p=p.ha / p.ha.sum())     # drawn by area: a share of the draws is a share of the land
    p["draws"] = np.bincount(s, minlength=len(p))
    p.to_csv(m.OUT / "plots.csv", index=False)
    print(len(p), "plots,", round(p.ha.sum()), "ha, at", p.campus.nunique(), "campuses; sample:", int((p.draws > 0).sum()), "different plots at", p[p.draws > 0].campus.nunique(), "campuses")
    print("five campuses with the most cleared land hold", round(p.groupby("campus").ha.sum().nlargest(5).sum() / p.ha.sum(), 2))


def chips():
    import ee
    from PIL import Image, ImageDraw
    CHIPS.mkdir(parents=True, exist_ok=True)
    p = pd.read_csv(m.OUT / "plots.csv")
    p = p[p.draws > 0]
    g = gpd.read_file(m.OUT / "campuses.geojson")
    half, px = 700, 700                                          # metres to each side, pixels

    def photo(row, new):
        pt = gpd.GeoSeries.from_xy([row.lon], [row.lat], crs=4326).to_crs(row.crs).iloc[0]
        box = ee.Geometry.Rectangle([pt.x - half, pt.y - half, pt.x + half, pt.y + half], row.crs, False)
        col = ee.ImageCollection("USDA/NAIP/DOQQ").filterBounds(box)
        col = col.sort("system:time_start", False) if new else col.filterDate("2013-01-01", "2017-12-31").sort("system:time_start", False)
        day = m.p3.patient(lambda: ee.Date(col.first().get("system:time_start")).format("YYYY-MM-dd").getInfo())
        im = col.filterDate(ee.Date(day).advance(-400, "day"), ee.Date(day).advance(1, "day")).sort("system:time_start").mosaic().select(["R", "G", "B"])
        ask = {"expression": im, "fileFormat": "PNG", "grid": {"dimensions": {"width": px, "height": px}, "crsCode": row.crs,
               "affineTransform": {"scaleX": 2 * half / px, "shearX": 0, "translateX": pt.x - half, "shearY": 0, "scaleY": -2 * half / px, "translateY": pt.y + half}}}
        a = Image.open(io.BytesIO(m.p3.patient(lambda: ee.data.computePixels(ask)))).convert("RGB")
        d = ImageDraw.Draw(a)
        to = lambda x, y: ((x - pt.x + half) * px / 2 / half, (pt.y + half - y) * px / 2 / half)
        for q in g.to_crs(row.crs).clip_by_rect(pt.x - half, pt.y - half, pt.x + half, pt.y + half).explode():
            if q.geom_type == "Polygon" and not q.is_empty:
                d.line([to(*c[:2]) for c in q.exterior.coords], fill=(255, 0, 0), width=3)
        d.ellipse([px / 2 - 12, px / 2 - 12, px / 2 + 12, px / 2 + 12], outline=(255, 255, 0), width=3)
        d.text((8, 8), f"{row['plot']}  {day}", fill=(255, 255, 0))
        return a, day

    def go(k):
        row, f = p.loc[k], CHIPS / f"{p.loc[k, 'plot']}.png"
        if not f.exists():
            (a, d1), (b, d2) = photo(row, False), photo(row, True)
            s = Image.new("RGB", (2 * px + 10, px))
            s.paste(a, (0, 0)), s.paste(b, (px + 10, 0))
            s.save(f)
            f.with_suffix(".txt").write_text(f"{d1} {d2}")
        return f.with_suffix(".txt").read_text()

    with ThreadPoolExecutor(3) as ex:
        d = list(ex.map(go, p.index))
    print(len(d), "pairs; newest photo by year", pd.Series([x.split()[1][:4] for x in d]).value_counts().sort_index().to_dict())



def now():
    import ee
    from PIL import Image
    p = pd.read_csv(m.OUT / "plots.csv")
    p = p[p.draws > 0]

    def go(row):
        f = CHIPS / f"{row['plot']}_now.jpg"
        if f.exists():
            return
        pt = gpd.GeoSeries.from_xy([row.lon], [row.lat], crs=4326).to_crs(row.crs).iloc[0]
        box = ee.Geometry.Rectangle([pt.x - 700, pt.y - 700, pt.x + 700, pt.y + 700], row.crs, False)
        im = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(box).filterDate("2026-06-01", "2026-09-16").sort("CLOUDY_PIXEL_PERCENTAGE").limit(6)
              .select(["B4", "B3", "B2"]).median().divide(2500).multiply(255).clamp(0, 255).toUint8())
        ask = {"expression": im, "fileFormat": "PNG", "grid": {"dimensions": {"width": 140, "height": 140}, "crsCode": row.crs,
               "affineTransform": {"scaleX": 10, "shearX": 0, "translateX": pt.x - 700, "shearY": 0, "scaleY": -10, "translateY": pt.y + 700}}}
        Image.open(io.BytesIO(m.p3.patient(lambda: ee.data.computePixels(ask)))).convert("RGB").resize((700, 700), Image.BICUBIC).save(f, quality=92)

    with ThreadPoolExecutor(3) as ex:
        list(ex.map(go, [r for _, r in p.iterrows()]))
    print(len(list(CHIPS.glob("*_now.jpg"))), "pictures of summer 2026")



def count():
    """Shares of the cleared land, and how much of it is data center by the maps: OpenStreetMap outlines and the FracTracker points."""
    p = pd.read_csv(m.OUT / "plots.csv").merge(pd.read_csv(m.OUT / "plot_labels.csv"), on="plot")
    assert len(p) == (pd.read_csv(m.OUT / "plots.csv").draws > 0).sum(), "labels missing"
    q = gpd.GeoDataFrame(p, geometry=gpd.points_from_xy(p.lon, p.lat), crs=4326).to_crs(5070)
    osm = gpd.read_file(m.OUT / "campuses.geojson").to_crs(5070)
    t = pd.DataFrame([f["properties"] for f in json.loads((HERE.parents[1] / "data/greenery/tracker/all.json").read_text())])
    t = t[~t.status.isin(["Cancelled", "Suspended"])]
    t = gpd.GeoDataFrame(t, geometry=gpd.points_from_xy(t.long.astype(float), t.lat.astype(float)), crs=4326).to_crs(5070)
    size = np.sqrt(pd.to_numeric(t.property_size_acres, errors="coerce").fillna(0) * 4046.86 / np.pi).clip(200, 800)
    q["osm_m"] = [osm.distance(x).min() for x in q.geometry]
    q["listed"] = [bool((t.distance(x) <= size).any()) or a <= 100 for x, a in zip(q.geometry, q.osm_m)]
    q["listed"] &= q.now.isin(["big_building", "cleared_not_built", "power"])
    q.drop(columns="geometry").round(1).to_csv(m.OUT / "plots_labelled.csv", index=False)
    n, rng, cases = q.draws.sum(), np.random.default_rng(0), q.case.unique()

    def spread(mask):
        """Campuses of one case stand or fall together: draw cases, not plots."""
        d = q.assign(hit=mask * q.draws).groupby("case")[["hit", "draws"]].sum()
        k = rng.integers(0, len(d), (4000, len(d)))
        s = d.hit.to_numpy()[k].sum(1) / d.draws.to_numpy()[k].sum(1)
        return f"{(mask * q.draws).sum() / n:.0%} (95% range {np.quantile(s, 0.025):.0%} to {np.quantile(s, 0.975):.0%})"

    for k in q.now.unique():
        print(f"{k:18s}", spread(q.now == k), "| listed as a data center:", f"{(q.draws * ((q.now == k) & q.listed)).sum() / n:.0%}")
    print("listed as a data center, all:", spread(q.listed), "\nno building and no clearing (field):", spread(q.now == "field"), "\n", len(cases), "cases")


if __name__ == "__main__":
    if sys.argv[1] in ("chips", "now"):
        import common
        common.start()
        {"chips": chips, "now": now}[sys.argv[1]]()
    else:
        {"list": list_, "count": count}[sys.argv[1]]()
