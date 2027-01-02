"""Places where a data center was planned and not built: the comparison GR1 did not have. Maps only, no satellite image.

Source: FracTracker Alliance, National Data Centers Tracker (open for non-commercial use), downloaded 1 January 2027.
    python projects/I_muddy_water/12_planned.py      writes outputs/planned.geojson
"""
import importlib.util
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("green", HERE / "08_green.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
RAW = HERE.parents[1] / "data/greenery/tracker/all.json"
GROUP = {"Cancelled": "dropped", "Suspended": "dropped", "Proposed": "proposed", "Pre-proposal": "proposed"}
AWAY = 3000                                                     # metres to any data center that stands or is being built, as for the fake places of GR1


def main():
    p = pd.DataFrame([f["properties"] for f in json.loads(RAW.read_text())])
    p = p[p.delete_dup.fillna("") == ""]
    t = gpd.GeoDataFrame(p, geometry=gpd.points_from_xy(p.long.astype(float), p.lat.astype(float)), crs=4326).to_crs(5070)
    t = t[~t.geometry.is_empty & np.isfinite(t.geometry.x)]
    g, avoid, more = m.roofs()
    built = pd.concat([x.to_crs(5070) for x in (g.geometry, more)])
    started = t[~t.status.isin(GROUP)].geometry                 # operating, expanding, approved or under construction
    text = (t.facility_name.fillna("") + " " + t.operator_name.fillna("") + " " + t.tenant.fillna("")).str.lower().str.replace("-", " ")
    promise = text.apply(lambda s: any(w in s.split() or (" " in w and w in s) for w in m.p2.PROMISE))
    q = t[t.status.isin(GROUP)].copy()
    print(q.status.value_counts().to_dict())
    steps = [("not a company of the promise test", ~promise.loc[q.index]), ("place known well (High or Medium)", q.location_confidence.str.lower().isin(["high", "medium"]))]
    near = lambda geoms, r: q.geometry.distance(shapely.union_all(shapely.make_valid(np.array(list(geoms))))) < r
    steps += [("3 km or more from the promise places", ~near(avoid.to_crs(5070), AWAY)), ("3 km or more from any mapped data center", ~near(built, AWAY)),
              ("3 km or more from any started project in the tracker", ~near(started, AWAY))]
    ok = pd.Series(True, q.index)
    for name, s in steps:
        ok &= s
        print(f"{name}: {ok.sum()} left,", q[ok].status.value_counts().to_dict())
    q = q[ok]
    q["group"] = q.status.map(GROUP)
    from scipy.cluster.hierarchy import fcluster, linkage
    q["case"] = fcluster(linkage(np.c_[q.geometry.x, q.geometry.y], "single"), 4000, "distance")
    q = q.sort_values(["group", "facility_id"]).reset_index(drop=True)
    q["id"] = q.index + 20000                                   # never the number of a real campus
    acres = pd.to_numeric(q.property_size_acres, errors="coerce")
    q["site_m"] = np.sqrt(acres * 4046.86 / np.pi).round()      # radius of a round site of that size
    for k, z in q.groupby("group"):
        print(k, len(z), "places in", z.case.nunique(), "cases; site size known for", int(z.site_m.notna().sum()), "median radius", z.site_m.median(), "m; states", z.state.value_counts().head(6).to_dict())
    q[["id", "case", "group", "status", "facility_name", "city", "state", "location_confidence", "site_m", "facility_size_sqft", "mw", "geometry"]].to_crs(4326).to_file(m.OUT / "planned.geojson", driver="GeoJSON")


if __name__ == "__main__":
    main()
