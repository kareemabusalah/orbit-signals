"""Clickable map for the front page: the 80 new US campuses, with the open land lost within 1 km. GitHub draws map.geojson itself."""
import importlib.util
import json
from pathlib import Path

s = importlib.util.spec_from_file_location("p", Path(__file__).with_name("15_predict.py"))
P = importlib.util.module_from_spec(s)
s.loader.exec_module(P)
t, g = P.usable(P.table("us")), P.sites("us").set_index("id")
out = []
for r in t.itertuples():
    c, extra = g.geometry[r.id].centroid, r.cleared - r.elsewhere * r.free
    name = g.name[r.id]
    out.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(c.x, 5), round(c.y, 5)]}, "properties": {
        "Name on OpenStreetMap": name if isinstance(name, str) and name else "no name on the map", "Roof, ha": round(r.roof, 1),
        "Open land before, ha within 1 km": round(r.free), "Gone by 2026, ha": round(r.cleared), "More than land 3 to 6 km away, ha": round(extra),
        "marker-color": "#b3261e" if extra >= 80 else "#eb6834" if extra >= 30 else "#f2b58c", "marker-size": "small"}})
(P.m.OUT / "map.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": out}, ensure_ascii=False, indent=1), encoding="utf-8")
e = [f["properties"]["More than land 3 to 6 km away, ha"] for f in out]
print(len(out), "campuses;", sum(x >= 80 for x in e), "red,", sum(30 <= x < 80 for x in e), "orange,", sum(x < 30 for x in e), "light; from", min(e), "to", max(e))
