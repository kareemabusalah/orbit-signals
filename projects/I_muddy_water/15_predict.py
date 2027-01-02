"""How much land will a data center clear? Learned on US campuses, tested once on campuses in other countries.

Nothing about the land of the sites abroad is read until the rules are in PROTOCOL.md.
    python projects/I_muddy_water/15_predict.py fetch us|world|planned|unseen
    python projects/I_muddy_water/15_predict.py learn       formula from the US campuses, and what a test abroad can show -> outputs/predict_model.json
    python projects/I_muddy_water/15_predict.py score       once, needs outputs/cache/LOCK_PREDICT -> outputs/predict_result.json
    python projects/I_muddy_water/15_predict.py floors      floor area against roof, and the range for floor area -> outputs/predict_floor.json
    python projects/I_muddy_water/15_predict.py score_us    once, needs outputs/cache/LOCK_PREDICT_US -> outputs/predict_us_result.json
    python projects/I_muddy_water/15_predict.py list        hectares for each proposed US site -> outputs/proposed_sites.csv

Cleared = built or bare land (Dynamic World) up by more than 20 points, on land that was neither built, bare nor water before.
On the 77 plots labelled by eye this finds 81% of the cleared ones and 2 of 15 farm fields; the 20 was chosen on those same plots.
"""
import importlib.util
import io
import json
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
    if where == "planned":                                       # proposed US sites with a known floor area
        g = gpd.read_file(m.OUT / "planned.geojson")
        return g[(g.group == "proposed") & (pd.to_numeric(g.facility_size_sqft, errors="coerce") > 0)].reset_index(drop=True)
    if where == "unseen":
        return gpd.read_file(m.OUT / "unseen.geojson") if (m.OUT / "unseen.geojson").exists() else unseen()
    g, b = gpd.read_file(WORLD / "campuses.geojson"), pd.read_csv(WORLD / "built.csv").set_index("id")
    new = b.index[(b.built2017 < 0.3) & (b.built2025 > 0.45)]    # the same rule as for the US list
    return g[g.id.isin(new)].reset_index(drop=True)


def tracker():
    t = pd.DataFrame([f["properties"] for f in json.loads((HERE.parents[1] / "data/greenery/tracker/all.json").read_text())])
    t = t[t.delete_dup.fillna("") == ""]
    t["floor_m2"] = pd.to_numeric(t.facility_size_sqft, errors="coerce") * 0.092903
    return gpd.GeoDataFrame(t, geometry=gpd.points_from_xy(t.long.astype(float), t.lat.astype(float)), crs=4326).to_crs(5070)


def unseen():
    """US data centers that stand, 3 km or more from every campus the formula learned from and from the promise test. Maps only.
    Floor area 0.5 ha or more, the smallest roof the formula learned from."""
    import shapely
    t, (g, avoid, _) = tracker(), m.roofs()
    text = (t.facility_name.fillna("") + " " + t.operator_name.fillna("") + " " + t.tenant.fillna("")).str.lower().str.replace("-", " ")
    promise = text.apply(lambda s: any(w in s.split() or (" " in w and w in s) for w in m.p2.PROMISE))
    far = lambda x: t.distance(shapely.union_all(shapely.make_valid(np.array(list(x.to_crs(5070).geometry))))) >= 3000
    all_campuses = gpd.read_file(m.OUT / "campuses.geojson")
    k = t.status.isin(["Operating", "Expanding"]) & (t.floor_m2 >= 5000) & (t.location_confidence.str.lower() == "high") & ~promise & far(all_campuses) & far(avoid)
    q = t[k].sort_values("facility_id").reset_index(drop=True)
    q["id"], q["roof_m2"] = q.index + 30000, q.floor_m2           # the floor area stands in for the roof
    q = q[["id", "facility_name", "state", "status", "expected_date_online", "roof_m2", "geometry"]].to_crs(4326)
    q.to_file(m.OUT / "unseen.geojson", driver="GeoJSON")
    return q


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


NEAR, FAR, MORE, FIVE = 1000, (3000, 6000), 20, 5              # metres from the middle of the site; points; ha added before the logarithm
SOUTH_NOT = ("1. High income: OECD", "2. High income: nonOECD")


def cases(g, m=4000):
    c = g.to_crs(4326).geometry.centroid
    lon, lat = np.radians(c.x.values), np.radians(c.y.values)
    s = np.sin((lat[:, None] - lat) / 2) ** 2 + np.cos(lat[:, None]) * np.cos(lat) * np.sin((lon[:, None] - lon) / 2) ** 2
    near, lab, k = 2 * 6371000 * np.arcsin(np.sqrt(s)) < m, np.full(len(g), -1), 0
    for i in range(len(g)):
        todo = [i] if lab[i] < 0 else []
        k += bool(todo)
        while todo:
            j = todo.pop()
            if lab[j] < 0:
                lab[j] = k - 1
                todo += list(np.nonzero(near[j] & (lab < 0))[0])
    return lab


def land(a):
    """Hectares of open land before, hectares cleared since, within NEAR; and the share cleared further out."""
    k = len(LAND)
    b, f = a[:k + 1].astype(float), a[k + 1:].astype(float)
    yy, xx = np.indices(b[0].shape)
    d = np.hypot(xx - b.shape[2] / 2 + 0.5, yy - b.shape[1] / 2 + 0.5) * PX
    ok = (b[0] != 255) & (f[0] != 255)
    free = ok & (b[0] + b[1] < 50) & (b[6] < 50)
    gone = free & (f[0] + f[1] - b[0] - b[1] > MORE)
    near, far = d < NEAR, (d > FAR[0]) & (d < FAR[1])
    ha = PX ** 2 / 1e4
    return dict(seen=ok[near].mean(), free=free[near].sum() * ha, cleared=gone[near].sum() * ha, elsewhere=gone[far].sum() / max(1, free[far].sum()))


def table(where):
    g = sites(where)
    g["case"] = cases(g)
    t = pd.DataFrame([land(np.load(CACHE / f"{i}.npz")["a"]) for i in g.id])
    t["id"], t["case"], t["roof"] = g.id, g.case, g.roof_m2 / 1e4
    if where == "world":
        w = gpd.read_file(f"zip://{HERE.parents[1] / 'data/greenery/ne_countries.zip'}").to_crs(6933)
        q = gpd.GeoDataFrame(geometry=g.geometry.centroid, crs=4326).to_crs(6933)
        j = gpd.sjoin_nearest(q, w[["ADMIN", "INCOME_GRP", "geometry"]]).groupby(level=0).first()
        t["country"], t["south"] = j.ADMIN, ~j.INCOME_GRP.isin(SOUTH_NOT)
    return t


def usable(t):
    return t[(t.seen > 0.8) & (t.free >= 50)].reset_index(drop=True)   # deserts and full cities have no open land to lose


def weight(t):
    return 1 / t.groupby("case").case.transform("count").to_numpy()


def middle(v, w):
    o = np.argsort(v)
    return v[o][np.searchsorted(np.cumsum(w[o]), w.sum() / 2)]


def learn_on(t):
    y, w = np.log(t.cleared + FIVE).to_numpy(), weight(t)
    X = np.c_[np.ones(len(t)), np.log(t.roof), np.log(t.free)]
    b = np.linalg.lstsq(X * np.sqrt(w)[:, None], y * np.sqrt(w), rcond=None)[0]
    return dict(formula=b.tolist(), median=float(middle(t.cleared.to_numpy(), w)), share=float(middle((t.cleared / t.free).to_numpy(), w)),
                times=float(middle((t.cleared / t.roof).to_numpy(), w)))


def guesses(M, t):
    b = M["formula"]
    f = np.exp(b[0] + b[1] * np.log(t.roof) + b[2] * np.log(t.free)) - FIVE
    return {"formula": np.clip(f, 0, t.free).to_numpy(), "always the median": np.full(len(t), M["median"]), "a fixed share of the open land": (M["share"] * t.free).to_numpy(),
            "a fixed multiple of the roof": np.minimum(M["times"] * t.roof, t.free).to_numpy()}


def held_out(t, folds=8, rep=20):
    out = {}
    for s in range(rep):
        f = (np.random.default_rng(s).permutation(t.case.max() + 1) % folds)[t.case]
        for h in range(folds):
            for k, v in guesses(learn_on(t[f != h]), t[f == h]).items():
                out.setdefault(k, np.zeros(len(t)))[f == h] += v / rep
    return out


def compare(t, G, draws=4000):
    """Mean miss in ha, each case counting once; how much smaller the formula's miss is, drawing whole cases."""
    w, miss = weight(t), {k: np.abs(v - t.cleared.to_numpy()) for k, v in G.items()}
    out = {"sites": len(t), "cases": int(t.case.nunique()), "miss_ha": {k: float(np.average(v, weights=w)) for k, v in miss.items()}}
    rng, gain = np.random.default_rng(0), {}
    for k in list(G)[1:]:
        d = pd.Series(miss[k] - miss["formula"]).groupby(t.case.to_numpy()).mean().to_numpy()
        s = d[rng.integers(0, len(d), (draws, len(d)))].mean(1)
        gain[k] = [float(d.mean()), *np.quantile(s, [0.025, 0.975]).tolist()]
    return {**out, "smaller_by_ha": gain}


def learn():
    t = usable(table("us"))
    M, G = learn_on(t), held_out(t)
    r = np.log(t.cleared + FIVE) - np.log(G["formula"] + FIVE)
    M["low"], M["high"] = np.quantile(r, [0.1, 0.9]).tolist()
    M.update(us=compare(t, G), cleared_median=float(middle(t.cleared.to_numpy(), weight(t))), elsewhere_median=float(middle((t.elsewhere * t.free).to_numpy(), weight(t))))
    g = sites("world")
    n = len(set(cases(g)))
    rng = np.random.default_rng(0)
    for k in list(G)[1:]:
        d = pd.Series(np.abs(G[k] - t.cleared) - np.abs(G["formula"] - t.cleared)).groupby(t.case).mean().to_numpy()
        for c in (25, 35, 50, n):
            s = d[rng.integers(0, len(d), (4000, c))]
            print(f"if it is as good abroad: {c} cases, beats '{k}' in {np.mean(s.mean(1) > 0):.0%} of draws, with a range above zero in {np.mean(s.mean(1) > 1.96 * s.std(1) / c ** .5):.0%}")
    (m.OUT / "predict_model.json").write_text(json.dumps(M, indent=1))
    print(json.dumps(M, indent=1))


def verdict(r):
    if r["cases"] < 20:
        return "not decided"
    return "pass" if min(v[0] for v in r["smaller_by_ha"].values()) > 0 and r["smaller_by_ha"]["always the median"][1] > 0 and r["inside_range"] >= 0.65 else "fail"


def score():
    assert (CACHE.parent / "LOCK_PREDICT").exists(), "rules first"
    assert not (m.OUT / "predict_result.json").exists(), "scored already"
    M, a = json.loads((m.OUT / "predict_model.json").read_text()), table("world")
    t = usable(a)
    G = guesses(M, t)
    for k, v in G.items():
        t[k] = v
    t["low"], t["high"] = [np.clip((t.formula + FIVE) * np.exp(M[k]) - FIVE, 0, t.free) for k in ("low", "high")]
    inside = (t.cleared >= t.low) & (t.cleared <= t.high)
    R = {"left_out": len(a) - len(t)}
    for name, k in (("global south", t.south), ("high income", ~t.south), ("all", t.south | True)):
        s = t[k].reset_index(drop=True)
        R[name] = {**compare(s, {q: s[q].to_numpy() for q in G}), "inside_range": float(np.average(inside[k], weights=weight(s))),
                   "cleared_median": float(middle(s.cleared.to_numpy(), weight(s))), "elsewhere_median": float(middle((s.elsewhere * s.free).to_numpy(), weight(s)))}
        R[name]["verdict"] = verdict(R[name])
    (m.OUT / "predict_result.json").write_text(json.dumps(R, indent=1))
    t.round(3).to_csv(m.OUT / "predict_sites.csv", index=False)
    print(json.dumps(R, indent=1))


def floors():
    """At campuses that stand and hold one listed facility: roof on the map against floor area in the tracker."""
    o = gpd.read_file(m.OUT / "campuses.geojson").to_crs(5070)
    t = tracker()
    j = t[(t.status == "Operating") & (t.floor_m2 > 0)].sjoin_nearest(o[["id", "roof_m2", "geometry"]], max_distance=150)
    j = j[~j.id.duplicated(keep=False)]
    s = np.log(j.roof_m2 / j.floor_m2).to_numpy()
    M, u = json.loads((m.OUT / "predict_model.json").read_text()), usable(table("us"))
    r = (np.log(u.cleared + FIVE) - np.log(held_out(u)["formula"] + FIVE)).to_numpy()
    low, high = np.quantile(r[:, None] + M["formula"][1] * s[None], [0.1, 0.9])
    F = dict(sites=len(j), roof_per_floor=np.exp(np.quantile(s, [0.1, 0.5, 0.9])).tolist(), low=float(low), high=float(high))
    (m.OUT / "predict_floor.json").write_text(json.dumps(F, indent=1))
    print(F, "range: times", np.exp([low, high]).round(2))


def fresh(a):
    """Hectares within 300 m that were not built before and are built now. The point on the map can be the gate and not the roof."""
    k = len(LAND) + 1
    yy, xx = np.indices(a[0].shape)
    near = np.hypot(xx - a.shape[2] / 2 + 0.5, yy - a.shape[1] / 2 + 0.5) * PX < 300
    return float((near & (a[0] < 30) & (a[k] > 45) & (a[k] != 255)).sum() * PX ** 2 / 1e4)


def score_us():
    assert (CACHE.parent / "LOCK_PREDICT_US").exists(), "rules first"
    assert not (m.OUT / "predict_us_result.json").exists(), "scored already"
    M, F = [json.loads((m.OUT / f).read_text()) for f in ("predict_model.json", "predict_floor.json")]
    g, a = sites("unseen"), table("unseen")
    a["new_ha"] = [fresh(np.load(CACHE / f"{i}.npz")["a"]) for i in a.id]
    new = a[a.new_ha >= np.clip(a.roof / 2, 0.5, 5)]
    t = usable(new)
    G = guesses(M, t)
    for k, v in G.items():
        t[k] = v
    t["low"], t["high"] = [np.clip((t.formula + FIVE) * np.exp(F[k]) - FIVE, 0, t.free) for k in ("low", "high")]
    R = compare(t, G)
    R.update(listed=len(a), new=len(new), inside_range=float(np.average((t.cleared >= t.low) & (t.cleared <= t.high), weights=weight(t))),
             cleared_median=float(middle(t.cleared.to_numpy(), weight(t))), elsewhere_median=float(middle((t.elsewhere * t.free).to_numpy(), weight(t))))
    R["verdict"] = verdict(R)
    (m.OUT / "predict_us_result.json").write_text(json.dumps(R, indent=1))
    t.merge(g[["id", "facility_name", "state"]], on="id").round(3).to_csv(m.OUT / "predict_us_sites.csv", index=False)
    print(json.dumps(R, indent=1))


def list_():
    """Open land as it is now, floor area as announced. Outside what the formula learned from: no number."""
    M, F = [json.loads((m.OUT / f).read_text()) for f in ("predict_model.json", "predict_floor.json")]
    g, k = sites("planned"), len(LAND) + 1
    t = pd.DataFrame([land(a[np.r_[k:2 * k, k:2 * k]]) for a in (np.load(CACHE / f"{i}.npz")["a"] for i in g.id)])
    past = [land(np.load(CACHE / f"{i}.npz")["a"])["elsewhere"] for i in g.id]
    t["roof"] = pd.to_numeric(g.facility_size_sqft) * 0.092903 / 1e4
    f = guesses(M, t)["formula"]
    o = pd.DataFrame(dict(id=g.id, name=g.facility_name, city=g.city, state=g.state, status=g.status, place=g.location_confidence.str.lower(),
                          floor_ha=t.roof.round(1), open_ha=t.free.round(), cleared_ha=np.round(f), low_ha=np.round(np.clip((f + FIVE) * np.exp(F["low"]) - FIVE, 0, t.free)),
                          high_ha=np.round(np.clip((f + FIVE) * np.exp(F["high"]) - FIVE, 0, t.free)), at_the_rate_nearby_ha=np.round(past * t.free)))
    why = np.select([t.seen <= 0.8, t.free < 50, t.roof < 0.5, t.roof > 49, g.site_m > NEAR],
                    ["no map", "under 50 ha of open land", "smaller than any learned from", "larger than any learned from", "site is wider than the 1 km circle: expect more"], "")
    o["note"] = why
    o.loc[np.isin(why, ["no map", "under 50 ha of open land", "smaller than any learned from", "larger than any learned from"]), ["cleared_ha", "low_ha", "high_ha"]] = np.nan
    o = o.sort_values("cleared_ha", ascending=False)
    o.to_csv(m.OUT / "proposed_sites.csv", index=False)
    s = o.dropna(subset="cleared_ha")
    print(len(o), "sites,", len(s), "with a number;", o.note.value_counts().to_dict())
    print(s[["floor_ha", "open_ha", "cleared_ha", "low_ha", "high_ha", "at_the_rate_nearby_ha"]].describe().round(0).to_string())
    print(s.head(12).to_string(), "\n", s.groupby("state").cleared_ha.agg(["size", "sum"]).sort_values("sum", ascending=False).head(8).to_string())


def check():
    a = np.zeros((2 * len(LAND) + 2, 400, 400), np.uint8)
    a[len(LAND) + 1, 190:210, 190:210] = 90                      # 20 x 20 pixels built up in the middle: 36 ha
    r = land(a)
    assert abs(r["cleared"] - 36) < 1e-6 and r["elsewhere"] == 0 and abs(r["free"] - np.pi * 100) < 2, r
    assert 20 < fresh(a) < 29                                    # the circle holds 28 ha, the square fills most of it
    rng = np.random.default_rng(0)
    t = pd.DataFrame(dict(case=range(300), roof=rng.uniform(1, 30, 300), free=rng.uniform(60, 300, 300)))
    t["cleared"] = np.exp(0.2 + 0.3 * np.log(t.roof) + 0.6 * np.log(t.free)) - FIVE
    assert np.allclose(learn_on(t)["formula"], [0.2, 0.3, 0.6])


if __name__ == "__main__":
    check()
    if sys.argv[1] == "fetch":
        import common
        common.start()
        fetch(sys.argv[2])
    else:
        {"learn": learn, "score": score, "floors": floors, "score_us": score_us, "list": list_}[sys.argv[1]]()
