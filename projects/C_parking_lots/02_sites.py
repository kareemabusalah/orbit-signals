"""Store lots for the radar gate (GC1): four chains that closed to shoppers in spring 2020, four that stayed open.
Outlines from OpenStreetMap, trimmed like in the pilot. No radar is read here.   Usage: 02_sites.py fetch | lots
Also Kmart and Big Lots stores that the USDA list shows as closed from February 2019 to November 2025: gate (d)."""
import importlib.util
import json
import random
import sys

import geopandas as gpd
from shapely.geometry import Polygon, mapping

s = importlib.util.spec_from_file_location("count", "projects/C_parking_lots/01_count.py")
K = importlib.util.module_from_spec(s)
s.loader.exec_module(K)
OUT = "projects/C_parking_lots/outputs/lots.geojson"
# chain: (name in OpenStreetMap, smallest building in m2, closed to shoppers in April 2020)
CHAINS = {"Kohl's": ("^Kohl'?s$", 4500, True), "Macy's": ("^Macy'?s$", 5000, True), "Best Buy": ("^Best Buy$", 1800, True), "J.C. Penney": ("^(JCPenney|J\\\\.? ?C\\\\.? Penney)$", 4500, True),
          "Target": ("^(Super)?Target$", 6000, False), "Home Depot": ("^(The )?Home Depot$", 6000, False), "Lowe's": ("^Lowe'?s( Home Improvement)?$", 6000, False),
          "Costco": ("^Costco( Wholesale)?$", 9000, False), "Hobby Lobby": ("^Hobby Lobby$", 3000, None)}      # closed every Sunday: only for the Sunday test
REGIONS = {"south": "25.8,-99.0,33.6,-94.5", "east": "25.0,-84.8,41.6,-72.6",      # the pilot's: Texas east of 99 W, and Georgia and Florida to New York
           "middle": "29.0,-94.5,42.0,-84.8"}                                         # added so that more chains reach 100 lots
MOST = 200                                                                           # lots per chain


def fetch(chain, region):
    rx, _, _ = CHAINS[chain]
    name = f"{chain.replace(' ', '_').replace(chr(39), '').replace('.', '')}_{region}"
    sel = f'way["building"]["name"~"{rx}"]({REGIONS[region]})'
    return K.overpass(f'[out:json][timeout:200];{sel}->.s;(.s;way["amenity"="parking"](around.s:220););out tags geom;', f"{K.CACHE}/gate/{name}.json")["elements"]


SIZE = {"Kmart": (5000, 16000), "Big Lots": (1500, 6000)}      # building in m2, so that the closed store was most of it


def closed_stores():
    """Stores whose USDA record ended and where the same chain has no open record. Returns the lots and the date the record ended."""
    import pandas as pd
    d = pd.read_csv(f"{K.CACHE}/usda_stores.csv", parse_dates=["auth", "end"])
    d = d[d.chain.isin(SIZE) & d.lat.notna()]
    box = [tuple(map(float, b.split(","))) for b in REGIONS.values()]
    here = [any(a <= y <= c and w <= x <= e for a, w, c, e in box) for y, x in zip(d.lat, d.lon)]
    d = d[here]
    still = set(d[d.end.isna()].key)
    d = d[d.end.between("2019-02-01", "2025-11-30") & ~d.key.isin(still)].drop_duplicates("key").sample(frac=1, random_state=1).reset_index(drop=True)
    n = len(d)
    E = []
    for i in range(0, n, 40):
        q = "".join(f'way["building"](around:120,{a:.5f},{o:.5f});way["amenity"="parking"](around:160,{a:.5f},{o:.5f});' for a, o in zip(d.lat[i:i + 40], d.lon[i:i + 40]))
        E += K.overpass(f"[out:json][timeout:200];({q});out tags geom;", f"{K.CACHE}/gate/shut_{i}.json")["elements"]
    P = [(e.get("tags", {}), Polygon([(g["lon"], g["lat"]) for g in e["geometry"]])) for e in E if len(e.get("geometry", [])) >= 4]
    g = gpd.GeoDataFrame({"shop": ["building" in t for t, _ in P]}, geometry=[p for _, p in P], crs=4326)
    g, pts = g[g.is_valid], gpd.GeoSeries(gpd.points_from_xy(d.lon, d.lat), crs=4326)
    out = []
    for z, h in pts.groupby(((pts.x + 180) // 6).astype(int).values + 1):
        u = g[((g.representative_point().x + 180) // 6).astype(int) + 1 == z].to_crs(32600 + z)
        shop, park = u[u.shop & (u.area >= 1500)].reset_index(drop=True), u[~u.shop].reset_index(drop=True)
        for k, p in h.to_crs(32600 + z).items():
            b = shop.geometry[(shop.distance(p) < 120) & shop.area.between(*SIZE[d.chain[k]])]
            if b.empty:
                continue
            b = min(b, key=lambda q: q.distance(p))
            near = park.geometry[park.distance(b) < 40]
            if near.empty:
                continue
            lot, roof = max(near, key=lambda q: q.area).difference(b.buffer(30)).buffer(-10), b.buffer(-20)
            if lot.area >= 10000 and not roof.is_empty and not any(lot.intersects(q[0]) for q in out if q[2] == 32600 + z):
                out.append((lot, roof, 32600 + z, f"{d.chain[k]} {d.end[k]:%Y-%m-%d}"))
    return out


def lots(chain):
    """Trimmed lots of at least one hectare, in random order: the largest parking outline within 40 m, minus 30 m around the building, shrunk by 10 m."""
    rx, floor, closed = CHAINS[chain]
    out = []
    for region in REGIONS:
        P = [(e.get("tags", {}), Polygon([(g["lon"], g["lat"]) for g in e["geometry"]])) for e in fetch(chain, region) if len(e.get("geometry", [])) >= 4]
        g = gpd.GeoDataFrame({"shop": [not t.get("amenity") == "parking" for t, _ in P]}, geometry=[p for _, p in P], crs=4326)
        g = g[g.is_valid]
        for z, h in g.groupby(((g.representative_point().x + 180) // 6).astype(int) + 1):
            h = h.to_crs(32600 + z)
            park = h[~h.shop].reset_index(drop=True)
            for b in h[h.shop & (h.area >= floor)].geometry:
                near = park.iloc[park.sindex.query(b.buffer(40), predicate="intersects")].geometry
                if near.empty:
                    continue
                lot = max(near, key=lambda p: p.area).difference(b.buffer(30)).buffer(-10)
                roof = b.buffer(-20)                                 # no cars there: nothing should change
                if lot.area >= 10000 and not roof.is_empty:
                    out.append((lot, roof, 32600 + z, region))
    random.Random(20270101).shuffle(out)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        for c in CHAINS:
            print(c, {r: len(fetch(c, r)) for r in REGIONS}, flush=True)
    else:
        F = []
        for c in [*CHAINS, "Closed"]:
            L = closed_stores() if c == "Closed" else lots(c)
            print(f"{c:12s} {len(L)} usable lots, median {sorted(q[0].area for q in L)[len(L) // 2] / 1e4:.1f} ha, {min(len(L), MOST)} kept")
            for k, (l, roof, z, r) in enumerate(L[:MOST]):
                for part, l in (("lot", l), ("roof", roof)):
                    F.append({"type": "Feature", "properties": {"chain": c, "lot": k, "part": part, "region": r, "closed": CHAINS[c][2] if c in CHAINS else None, "ha": round(l.area / 1e4, 2)},
                              "geometry": mapping(gpd.GeoSeries([l], crs=z).to_crs(4326).iloc[0])})
        json.dump({"type": "FeatureCollection", "features": F}, open(OUT, "w"))
