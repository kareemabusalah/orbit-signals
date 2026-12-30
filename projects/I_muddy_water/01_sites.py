"""US data centers from OpenStreetMap, joined into campuses. Maps only, no satellite image.

    python projects/I_muddy_water/01_sites.py        writes outputs/campuses.geojson
"""
import json
import urllib.parse
import urllib.request
from pathlib import Path

import geopandas as gpd
import shapely
import shapely.geometry as sg

HERE = Path(__file__).resolve().parent
RAW, OUT = HERE / "outputs" / "cache" / "osm.json", HERE / "outputs" / "campuses.geojson"
JOIN_M, MIN_M2 = 400, 5000          # buildings closer than this are one campus; smaller campuses are server rooms, not building sites
QUERY = """[out:json][timeout:170];area["ISO3166-1"="US"][admin_level=2]->.a;
(way["telecom"="data_center"](area.a);way["building"="data_center"](area.a);way["man_made"="data_center"](area.a);
relation["telecom"="data_center"](area.a);relation["building"="data_center"](area.a););out geom;"""


def shape(e):
    ring = lambda g: [(p["lon"], p["lat"]) for p in g]
    if e["type"] == "way":
        g = ring(e.get("geometry", []))
        return sg.Polygon(g).buffer(0) if len(g) > 3 else None
    parts = [ring(m["geometry"]) for m in e["members"] if m.get("role") == "outer" and m.get("geometry")]
    return shapely.union_all([sg.Polygon(p).buffer(0) for p in parts if len(p) > 3]) if parts else None


if not RAW.exists():
    req = urllib.request.Request("https://overpass-api.de/api/interpreter", data=urllib.parse.urlencode({"data": QUERY}).encode(), headers={"User-Agent": "document-reader-script/1.0"})
    RAW.write_bytes(urllib.request.urlopen(req, timeout=175).read())
el = json.loads(RAW.read_text(encoding="utf-8"))["elements"]
rows = [dict(name=e["tags"].get("name", ""), operator=e["tags"].get("operator", ""), building="building" in e["tags"], status=e["tags"].get("building", ""), geometry=shape(e)) for e in el]
b = gpd.GeoDataFrame([r for r in rows if r["geometry"] is not None and not r["geometry"].is_empty], crs=4326).to_crs(5070)
print(len(el), "mapped objects,", int(b.building.sum()), "with a building outline")
b = b[b.building].reset_index(drop=True)
near = gpd.GeoDataFrame(geometry=list(shapely.get_parts(shapely.union_all(b.geometry.buffer(JOIN_M / 2)))), crs=5070)
b["campus"] = gpd.sjoin(b.set_geometry(b.geometry.representative_point()), near, predicate="within")["index_right"]
first = lambda s: next((x for x in s if x), "")
c = b.dissolve("campus", aggfunc={"name": first, "operator": first, "status": first}).join(b.groupby("campus").size().rename("buildings"))
c["roof_m2"] = c.area.round()
c = c[c.roof_m2 >= MIN_M2].sort_values("roof_m2", ascending=False).reset_index(drop=True)
c["id"] = c.index
c.to_crs(4326).to_file(OUT, driver="GeoJSON")
print(len(c), "campuses with", MIN_M2, "m2 of roof or more;", int((c.roof_m2 > 20000).sum()), "above 20,000 m2")
print(c[["name", "operator", "buildings", "roof_m2"]].head(12).to_string())
