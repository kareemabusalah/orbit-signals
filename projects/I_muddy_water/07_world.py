"""New sites for the near-pond question: data centers outside the US, same steps as 01 and 02. Maps and land cover only, no water colour.

    python projects/I_muddy_water/07_world.py sites     OpenStreetMap, joined into campuses -> outputs/world/campuses.geojson
    python projects/I_muddy_water/07_world.py new       built share in 2017 and 2025
    python projects/I_muddy_water/07_world.py ponds     ponds downstream
    python projects/I_muddy_water/07_world.py land      land series of the campuses with a pond of up to 100 ha within 2 km, to date the clearing
    python projects/I_muddy_water/07_world.py other     colour of the comparison ponds only
    python projects/I_muddy_water/07_world.py noise     what a test on these sites could detect
    python projects/I_muddy_water/07_world.py down      ponds downstream; refused without outputs/cache/LOCK_MUD2
    python projects/I_muddy_water/07_world.py score     once. Rules: PROTOCOL.md, the HI2 line
"""
import importlib.util
import json
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely
import shapely.geometry as sg

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("ponds", HERE / "02_ponds.py")
p2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p2)
US = p2.OUT / "cache" / "osm.json"
p2.OUT, p2.CACHE = HERE / "outputs" / "world", HERE / "outputs" / "cache" / "ponds_world"
p2.ThreadPoolExecutor = lambda n: ThreadPoolExecutor(3)          # Earth Engine refuses more at once
RAW = HERE / "outputs" / "cache" / "osm_world.json"
KINDS = [f'{t}["{k}"="data_center"];' for t in ("way", "relation") for k in ("telecom", "building", "man_made")]


def shape(e):
    ring = lambda g: [(p["lon"], p["lat"]) for p in g if p]
    if e["type"] == "way":
        g = ring(e.get("geometry", []))
        return sg.Polygon(g).buffer(0) if len(g) > 3 else None
    parts = [ring(m["geometry"]) for m in e["members"] if m.get("role") == "outer" and m.get("geometry")]
    return shapely.union_all([sg.Polygon(p).buffer(0) for p in parts if len(p) > 3]) if parts else None


def sites():
    if not RAW.exists():
        q = "[out:json][timeout:170];(" + "".join(KINDS) + ");out geom;"
        req = urllib.request.Request("https://overpass-api.de/api/interpreter", data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": "document-reader-script/1.0"})
        RAW.write_bytes(urllib.request.urlopen(req, timeout=175).read())
    raw = json.loads(RAW.read_text(encoding="utf-8"))
    assert not raw.get("remark"), raw["remark"]                 # Overpass says here when it stopped early
    us = {(e["type"], e["id"]) for e in json.loads(US.read_text(encoding="utf-8"))["elements"]}
    rows = [dict(name=e["tags"].get("name", ""), operator=e["tags"].get("operator", ""), status=e["tags"].get("building", ""), geometry=shape(e))
            for e in raw["elements"] if (e["type"], e["id"]) not in us and "building" in e["tags"]]
    b = gpd.GeoDataFrame([r for r in rows if r["geometry"] is not None and not r["geometry"].is_empty], crs=4326)
    first, out = lambda s: next((x for x in s if x), ""), []
    for _, z in b.groupby((b.geometry.representative_point().x // 6).astype(int) * 2 + (b.geometry.representative_point().y > 0)):      # one UTM zone at a time, metres are right there
        z = z.to_crs(z.estimate_utm_crs()).reset_index(drop=True)
        near = gpd.GeoDataFrame(geometry=list(shapely.get_parts(shapely.union_all(z.geometry.buffer(200)))), crs=z.crs)
        z["campus"] = gpd.sjoin(z.set_geometry(z.geometry.representative_point()), near, predicate="within")["index_right"]
        c = z.dissolve("campus", aggfunc={"name": first, "operator": first, "status": first}).join(z.groupby("campus").size().rename("buildings"))
        c["roof_m2"] = c.area.round()
        out.append(c[c.roof_m2 >= 5000].to_crs(4326))
    c = pd.concat(out).sort_values("roof_m2", ascending=False).reset_index(drop=True)
    c["id"] = c.index + 10000                                   # never the same number as a US campus
    p2.OUT.mkdir(parents=True, exist_ok=True)
    c.to_file(p2.OUT / "campuses.geojson", driver="GeoJSON")
    print(len(raw["elements"]), "mapped objects in the world,", len(b), "buildings outside the US list,", len(c), "campuses with 5,000 m2 of roof or more")


def land():
    spec = importlib.util.spec_from_file_location("clearing", HERE / "03_clearing.py")
    p3 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(p3)
    p3.CACHE = HERE / "outputs" / "cache" / "land_world"
    c = gpd.read_file(p2.OUT / "campuses.geojson").set_index("id").geometry
    ids = [r["id"] for r in json.loads((p2.OUT / "ponds.json").read_text()) if any(p["down_km"] <= 2 and p["inner"] <= 10000 for p in r["down"])]
    p3.fetch({f"osm {i}": ("", [g.simplify(1e-5) for g in sorted(getattr(c[i], "geoms", [c[i]]), key=lambda g: -g.area)]) for i in ids})


def near():
    """The code of the first pond test (06), for the new sites and ponds within 2 km only. Own lock file."""
    spec = importlib.util.spec_from_file_location("colour", HERE / "06_pond_colour.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.OUT, m.CACHE, m.LOCK = p2.OUT / "near", HERE / "outputs" / "cache" / "colour_world", HERE / "outputs" / "cache" / "LOCK_MUD2"
    dated = {d["id"] for d in json.loads((m.OUT / "clearing_dates.json").read_text())}
    rows = [dict(r, down=[p for p in r["down"] if p["down_km"] <= 2]) for r in json.loads((p2.OUT / "ponds.json").read_text()) if r["id"] in dated]
    (m.OUT / "ponds.json").write_text(json.dumps(rows))
    m.check()
    return m


def score(m=None):
    """The scoring of HI1 on the new sites. Same marks, but 10 cases are enough."""
    m = m or near()
    v = m.verdict
    m.verdict = lambda real, fake: v(real, fake) if real else None      # all ponds here are within 2 km: the group "farther" is empty
    m.score()
    r = json.loads((m.OUT / "mud_result.json").read_text())["HI1"]
    print("HI2:", r["cases"], "cases,", "not decided" if r["cases"] < 10 else "pass" if all(r["marks"]) else "fail")


if __name__ == "__main__":
    if sys.argv[1] == "sites":
        sites()
    elif sys.argv[1] in ("noise", "score"):
        {"noise": lambda: near().noise(), "score": score}[sys.argv[1]]()
    else:
        import common
        common.start()
        {"new": p2.new, "ponds": p2.ponds, "land": land, "other": lambda: near().fetch("other"), "down": lambda: near().fetch("down")}[sys.argv[1]]()
