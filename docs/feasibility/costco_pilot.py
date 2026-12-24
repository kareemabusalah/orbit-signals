"""PILOT, not the study: does free Sentinel-1 radar see a normal Costco lot empty out?

Written down before any result was looked at (24 Dec 2026):
  Natural experiment  US Costco warehouses close at 18:00 on Sundays and 20:30 on weekdays. In
                      daylight-saving months the evening pass is at about 18:30-19:40 local time.
                      Same store, same orbit, same clock time: Sunday = closed, Mon-Fri = open.
  Primary             lot VV backscatter (dB), Sunday minus weekday, inside store x month cells.
                      Expected sign: negative. Interval from a bootstrap over pass DATES.
  Placebo             the same contrast on the warehouse roof, which has no cars. Expected: zero.
  Second placebo      Mon-Tue against Wed-Fri on the lot. Expected: near zero.
  Secondary           VH; Saturdays before 30 Jun 2025 (closed at 18:00 then).
  Excluded            15 Mar - 30 Jun 2020 (special hours); passes before 18:30 local.
No sales, price or return is touched. The April 2020 and holiday controls are not looked at.
"""
import datetime as dt
import json
import math
import os
import random
import sys
import time
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

import ee
import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import Polygon
from shapely.ops import unary_union

OUT = sys.argv[1]
N_STORES = 40
random.seed(20261224)
REGIONS = [((25.8, -99.0, 33.6, -94.5), "America/Chicago"),      # Texas east of 99 W
           ((25.0, -84.8, 41.6, -72.6), "America/New_York")]     # Georgia/Florida to New York


def overpass(q, cache):
    if os.path.exists(cache):
        return json.load(open(cache, encoding="utf-8"))
    for url in ("https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter",
                "https://overpass.kumi.systems/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter") * 2:
        for _ in range(2):
            try:
                req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": q}).encode(),
                                             headers={"User-Agent": "research-script/1.0"})
                r = json.load(urllib.request.urlopen(req, timeout=180))
                json.dump(r, open(cache, "w", encoding="utf-8"))
                return r
            except Exception as e:  # rate limits are normal on the public servers
                print("  overpass retry:", str(e)[:80])
                time.sleep(20)
    raise SystemExit("Overpass unavailable")


def polys(elements):
    out = []
    for e in elements:
        if e["type"] == "way" and len(e.get("geometry", [])) >= 4:
            p = Polygon([(g["lon"], g["lat"]) for g in e["geometry"]])
            if p.is_valid:
                out.append((e, p))
    return out


stores = []
for i, ((s, w, n, e), tz) in enumerate(REGIONS):
    bb = f"{s},{w},{n},{e}"
    sel = f'way["building"]["name"~"^Costco( Wholesale)?$"]({bb})'
    shops = overpass(f'[out:json][timeout:170];{sel};out geom;', f"{OUT}/osm_costco_{i}.json")["elements"]
    parks = overpass(f'[out:json][timeout:170];{sel}->.s;way["amenity"="parking"](around.s:220);out geom;',
                     f"{OUT}/osm_parking_{i}.json")["elements"]
    print(f"region {i}: {len(shops)} Costco outlines, {len(parks)} parking outlines near them")
    ps = [p for _, p in polys(parks)]
    stores += [(p, tz, [q for q in ps if q.distance(p) < 0.003]) for _, p in polys(shops)]
random.shuffle(stores)

sites = []
for bld, tz, ps in stores:
    if len(sites) == N_STORES:
        break
    c = bld.centroid
    if not ps:
        continue
    g = gpd.GeoSeries([bld] + ps, crs=4326)
    g = g.to_crs(g.estimate_utm_crs())
    b, ps = g.iloc[0], list(g.iloc[1:])
    if b.area < 9000:                        # a warehouse is about 13,000 m2
        continue
    near = [p for p in ps if p.distance(b) < 40]
    if not near:
        continue
    lot = max(near, key=lambda p: p.area)
    lot = lot.difference(b.buffer(30)).buffer(-10)   # wall layover and lot edges removed
    roof = b.buffer(-20)
    if lot.is_empty or lot.area < 10000 or roof.is_empty:
        continue
    q = gpd.GeoSeries([lot, roof], crs=g.crs).to_crs(4326)
    sites.append(dict(id=len(sites), tz=tz, lat=c.y, lon=c.x, lot=q.iloc[0], roof=q.iloc[1], ha=lot.area / 1e4))
print(f"usable warehouses: {len(sites)}, lot area after trimming: median {np.median([s['ha'] for s in sites]):.1f} ha")

ee.Initialize(project="orbit-signals")
base = (ee.ImageCollection("COPERNICUS/S1_GRD_FLOAT")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
        .filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING"))
        .filterDate("2017-01-01", "2026-12-20"))
rows = []
for s in sites:
    lot = ee.Geometry(gpd.GeoSeries([s["lot"]]).__geo_interface__["features"][0]["geometry"])
    roof = ee.Geometry(gpd.GeoSeries([s["roof"]]).__geo_interface__["features"][0]["geometry"])
    col = base.filterBounds(lot)
    orb = col.aggregate_histogram("relativeOrbitNumber_start").getInfo()
    if not orb:
        continue
    col = col.filter(ee.Filter.eq("relativeOrbitNumber_start", int(float(max(orb, key=orb.get)))))

    def f(im):
        a = im.select(["VV", "VH"]).reduceRegion(ee.Reducer.mean(), lot, 10)
        r = im.select(["VV"]).reduceRegion(ee.Reducer.mean(), roof, 10)
        return ee.Feature(None, {"t": im.date().millis(), "vv": a.get("VV"), "vh": a.get("VH"), "roof": r.get("VV")})

    for x in col.map(f).getInfo()["features"]:
        p = x["properties"]
        if p.get("vv") and p.get("vh") and p.get("roof"):
            loc = dt.datetime.fromtimestamp(p["t"] / 1000, dt.timezone.utc).astimezone(ZoneInfo(s["tz"]))
            rows.append((s["id"], loc, *(10 * math.log10(p[k]) for k in ("vv", "vh", "roof"))))
df = pd.DataFrame(rows, columns=["store", "t", "vv", "vh", "roof"])
df["date"] = [t.date() for t in df.t]
df["hm"] = [t.hour + t.minute / 60 for t in df.t]
df["dow"] = [t.weekday() for t in df.t]
df["month"] = [t.month for t in df.t]
df = df.drop_duplicates(["store", "date"])
df.drop(columns="t").to_csv(f"{OUT}/costco_pilot.csv", index=False)
print(f"passes: {len(df)} at {df.store.nunique()} stores")

d = df[(df.hm >= 18.5)].copy()
dd = pd.to_datetime(d.date)
d = d[~((dd >= "2020-03-15") & (dd <= "2020-06-30"))]
before_sat_change = pd.to_datetime(d.date) < "2025-06-30"


def contrast(d, treat, ctrl, y):
    """Mean of (treated - control) inside store x month cells, with a bootstrap over dates."""
    x = d[treat | ctrl].assign(T=treat[treat | ctrl].astype(int))

    def est(z):
        g = z.groupby(["store", "month", "T"])[y].agg(["mean", "size"]).unstack("T").dropna()
        if g.empty:
            return np.nan
        diff = g[("mean", 1)] - g[("mean", 0)]
        wt = 1 / (1 / g[("size", 1)] + 1 / g[("size", 0)])
        return float((diff * wt).sum() / wt.sum())

    e = est(x)
    dates = x.date.unique()
    by = {k: v for k, v in x.groupby("date")}
    rng = np.random.default_rng(1)
    bs = [est(pd.concat([by[k] for k in rng.choice(dates, len(dates))])) for _ in range(400)]
    lo, hi = np.nanpercentile(bs, [2.5, 97.5])
    return e, lo, hi, e / np.nanstd(bs), int(x["T"].sum()), len(x)


sun, wk, sat = d.dow == 6, d.dow <= 4, (d.dow == 5) & before_sat_change
print(f"\nmedian local time of passes used: {np.median(d.hm):.2f} h")
print("contrast                                       dB     95% interval      t    n closed / n all")
for label, tr, ct, y in [
    ("PRIMARY  lot VV, Sunday (closed) - weekday", sun, wk, "vv"),
    ("PLACEBO  roof VV, Sunday - weekday", sun, wk, "roof"),
    ("PLACEBO2 lot VV, Mon-Tue - Wed-Fri", d.dow <= 1, (d.dow >= 2) & (d.dow <= 4), "vv"),
    ("second.  lot VH, Sunday - weekday", sun, wk, "vh"),
    ("second.  lot VV, Saturday (closed) - weekday", sat, wk, "vv"),
]:
    e, lo, hi, t, n1, n = contrast(d, tr, ct, y)
    print(f"{label:46s} {e:+.2f}   [{lo:+.2f}, {hi:+.2f}]   {t:+5.1f}   {n1} / {n}")

per = []
for s, z in d.groupby("store"):
    a, b = z[z.dow == 6].vv, z[z.dow <= 4].vv
    if len(a) >= 5 and len(b) >= 15:
        per.append(a.mean() - b.mean())
print(f"\nstores where the Sunday lot is darker than the weekday lot: {sum(x < 0 for x in per)} of {len(per)}")
sd = d[wk].groupby("store").vv.std().median()
print(f"typical pass-to-pass scatter of one lot on open weekdays: {sd:.2f} dB")
