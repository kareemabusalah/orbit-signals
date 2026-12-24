"""Add rain, snow and satellite id to each pilot pass, then see how much shared noise they remove. No sales data."""
import concurrent.futures as cf, datetime as dt, json, math, os
from zoneinfo import ZoneInfo
import ee, numpy as np, pandas as pd
ee.Initialize(project="orbit-signals")

src = open("costco_pilot.py", encoding="utf-8").read()
head = src[:src.index('ee.Initialize(project="orbit-signals")')].replace("OUT = sys.argv[1]", 'OUT = "costco_out"')
exec(head)                                                  # rebuilds the same 40 sites from cached outlines

base = (ee.ImageCollection("COPERNICUS/S1_GRD").filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
        .filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING")).filterDate("2017-01-01", "2026-12-20"))
era = ee.ImageCollection("ECMWF/ERA5_LAND/HOURLY")

def one(s):
    pt = ee.Geometry.Point([s["lon"], s["lat"]])
    col = base.filterBounds(pt)
    orb = col.aggregate_histogram("relativeOrbitNumber_start").getInfo()
    o = int(float(max(orb, key=orb.get)))
    col = col.filter(ee.Filter.eq("relativeOrbitNumber_start", o))
    area = pt.buffer(9000)
    def g(im):
        t = im.date()
        r12 = era.filterDate(t.advance(-12, "hour"), t.advance(1, "hour")).select("total_precipitation_hourly").sum().rename("r12")
        r3 = era.filterDate(t.advance(-3, "hour"), t.advance(1, "hour")).select("total_precipitation_hourly").sum().rename("r3")
        sn = era.filterDate(t.advance(-2, "hour"), t.advance(1, "hour")).select("snow_cover").mean().rename("snow")
        v = r12.addBands(r3).addBands(sn).reduceRegion(ee.Reducer.mean(), area, 11132)
        return ee.Feature(None, {"t": im.date().millis(), "sat": im.get("platform_number"),
                                 "r12": v.get("r12", -1), "r3": v.get("r3", -1), "snow": v.get("snow", -1)})
    out = []
    ids = col.aggregate_array("system:time_start").size().getInfo()
    L = col.toList(1000)
    for a in range(0, ids, 100):
        for x in ee.FeatureCollection(L.slice(a, min(a + 100, ids)).map(lambda im: g(ee.Image(im)))).getInfo()["features"]:
            p = x["properties"]
            loc = dt.datetime.fromtimestamp(p["t"] / 1000, dt.timezone.utc).astimezone(ZoneInfo(s["tz"]))
            out.append((s["id"], o, str(loc.date()), p.get("sat"), p.get("r12"), p.get("r3"), p.get("snow")))
    return out

if not os.path.exists("costco_out/weather.csv"):
    with cf.ThreadPoolExecutor(12) as ex:
        rows = [r for part in ex.map(one, sites) for r in part]
    pd.DataFrame(rows, columns="store orbit date sat r12 r3 snow".split()).drop_duplicates(["store", "date"]).to_csv("costco_out/weather.csv", index=False)

d = pd.read_csv("costco_out/costco_pilot.csv").merge(pd.read_csv("costco_out/weather.csv"), on=["store", "date"], how="left")
d["date"] = pd.to_datetime(d.date); d = d[d.hm >= 18.5]
d[["r12", "r3", "snow"]] = d[["r12", "r3", "snow"]].where(d[["r12", "r3", "snow"]] >= 0)
for c in ("r12", "r3"): d[c] *= 1000                         # mm
d["y"], d["m"] = d.date.dt.year, d.date.dt.month
d["rel"] = d.vv - d.groupby(["store", "m"]).vv.transform("mean")
k = d.dow <= 4
wet, snow = d.r3 > 0.3, d.snow > 5
print("tracks:", d.orbit.nunique(), " passes with weather:", int(d.r12.notna().sum()), "of", len(d))
print(f"wet passes (over 0.3 mm in 3 h): {wet[k].mean():.0%};  snow on ground: {snow[k].mean():.0%}")
print(f"weekday lot brightness: dry {d[k & ~wet & ~snow].rel.mean():+.2f} dB, wet {d[k & wet].rel.mean():+.2f} dB, snow {d[k & snow].rel.mean():+.2f} dB")
print("by satellite (weekday, dry):", d[k & ~wet & ~snow].groupby("sat").rel.agg(["mean", "size"]).round(2).to_dict("index"))

def common(z, col):
    """Shared (not store-sampling) year-over-year spread of the all-store quarterly index, 2020-21 left out."""
    z = z.assign(q=z.date.dt.to_period("Q")); st = z.store.unique(); rng = np.random.default_rng(3)
    def yoy(v):
        s = v.groupby("q")[col].mean().sort_index(); s = s.reindex(pd.period_range(s.index.min(), s.index.max(), freq="Q"))
        c = s - s.shift(4); return c[[not (p.year in (2020, 2021) or (p - 4).year in (2020, 2021)) for p in c.index]].dropna()
    tot = yoy(z).std(); cov = []
    for _ in range(200):
        p = rng.permutation(st); a, b = yoy(z[z.store.isin(p[::2])]), yoy(z[z.store.isin(p[1::2])]); j = a.index.intersection(b.index)
        cov.append(np.cov(a[j], b[j])[0, 1])
    return tot, math.sqrt(max(np.mean(cov), 0)), len(yoy(z))

w = d[k].copy()
steps = [("raw weekday index", w, "rel")]
w2 = w.copy(); w2["r2"] = w2.rel - w2.groupby("dow").rel.transform("mean"); steps.append(("+ weekday effect removed", w2, "r2"))
w3 = w2[~(w2.r3 > 0.3) & ~(w2.r12 > 2) & ~(w2.snow > 5)].copy(); w3["r3b"] = w3.r2 - w3.groupby(["store", "m"]).r2.transform("mean"); steps.append(("+ wet and snowy passes dropped", w3, "r3b"))
w4 = w3.copy(); w4["r4"] = w4.r3b - w4.groupby(["store", "sat"]).r3b.transform("mean"); steps.append(("+ satellite offset removed", w4, "r4"))
w5 = w4.copy(); w5["rf"] = w5.roof - w5.groupby(["store", "m"]).roof.transform("mean"); w5["r5"] = w5.r4 - 0.5 * w5.rf; steps.append(("+ half the roof signal removed", w5, "r5"))
print("\nquarterly year-over-year change of the 40-store index (dB)        total   shared part   passes kept")
for name, z, c in steps:
    t, s, n = common(z, c); print(f"  {name:42s} {'':18s}{t:.3f}     {s:.3f}        {len(z)}   (n={n})")
print("\nfor scale: a 5% change in cars is about 0.075 dB")
