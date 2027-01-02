"""Greenery around new data centers: how much is lost, how far out? Summer NDVI, Landsat 8 and 9, 30 m, 2013 to 2026.

Land within 3 km of a data center is only read when outputs/cache/LOCK_GREEN exists. Before that, load() hides it.
    python projects/I_muddy_water/08_green.py fetch [id]
    python projects/I_muddy_water/08_green.py noise      fake data centers on land far away, and what the test can detect
    python projects/I_muddy_water/08_green.py rehearse 0.03   the scoring, with fake places as stand-ins and a planted loss
    python projects/I_muddy_water/08_green.py score      once. Rules: PROTOCOL.md, the GR1 line
"""
import importlib.util
import io
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
import rasterio.features
from scipy import ndimage as nd

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("clearing", HERE / "03_clearing.py")
p3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p3)
p2 = p3.p2
OUT, CACHE, LOCK = HERE / "outputs", HERE / "outputs" / "cache" / "green", HERE / "outputs" / "cache" / "LOCK_GREEN"
YEARS, PX, HALF, FAR = range(2013, 2027), 30, 8000, 3000


def new_ids():
    return [r["id"] for r in json.loads((OUT / "ponds.json").read_text())]


def grid(g):
    """Local metre grid around a campus: crs, transform, size."""
    c = gpd.GeoSeries([g], crs=4326)
    crs = c.estimate_utm_crs()
    p = c.to_crs(crs).iloc[0].centroid
    return crs, rasterio.transform.from_origin(round((p.x - HALF) / PX) * PX, round((p.y + HALF) / PX) * PX, PX, PX), 2 * HALF // PX


def picture(crs, T, n, years=YEARS):
    """Bands: NDVI of each summer (100 + 100 x NDVI, 0 = no value), then land cover class and sealed share of 2016."""
    import ee

    def ndvi(im):
        q = im.select("QA_PIXEL")
        ok = q.bitwiseAnd(0b10111110).eq(0)                     # no cloud, cirrus, shadow, snow or water
        s = im.select(["SR_B5", "SR_B4"]).multiply(2.75e-5).add(-0.2).max(0.001)
        return s.normalizedDifference().updateMask(ok).rename("n")

    box = ee.Geometry.Rectangle([T.c, T.f - n * PX, T.c + n * PX, T.f], str(crs), False)
    col = ee.ImageCollection("LANDSAT/LC08/C02/T1_L2").merge(ee.ImageCollection("LANDSAT/LC09/C02/T1_L2")).filterBounds(box)
    ims = [col.filterDate(f"{y}-06-01", f"{y}-09-16").map(ndvi).median().multiply(100).add(100).round().unmask(0).toUint8().rename(f"y{y}") for y in years]
    lc = ee.ImageCollection("USGS/NLCD_RELEASES/2019_REL/NLCD").filter(ee.Filter.eq("system:index", "2016")).first()
    im = ee.Image.cat([*ims, lc.select("landcover").unmask(0).toUint8(), lc.select("impervious").unmask(0).toUint8()])
    ask = {"expression": im, "fileFormat": "GEO_TIFF", "grid": {"dimensions": {"width": n, "height": n}, "crsCode": str(crs),
           "affineTransform": {"scaleX": PX, "shearX": 0, "translateX": T.c, "shearY": 0, "scaleY": -PX, "translateY": T.f}}}
    raw = p3.patient(lambda: ee.data.computePixels(ask))
    with rasterio.open(io.BytesIO(raw)) as s:
        return s.read()


def fetch(only=None):
    CACHE.mkdir(parents=True, exist_ok=True)
    g = gpd.read_file(OUT / "campuses.geojson").set_index("id").geometry

    def go(i):
        f = CACHE / f"{i}.npz"
        if not f.exists():
            np.savez_compressed(f, a=picture(*grid(g[i])))
        return i, np.load(f)["a"].shape

    with ThreadPoolExecutor(2) as ex:
        for i, s in ex.map(go, only or new_ids()):
            print(i, s, flush=True)


# ---------- what would this land have done without the data center? ----------

RINGS = ((0, 0), (1, 100), (100, 250), (250, 500), (500, 1000), (1000, 2000))      # metres from the nearest roof; (0, 0) is the roof itself
OLD, NEW, EARLY = (2015, 2016), (2025, 2026), (2013, 2014)                          # before, after, and for the fake period before "before"


def roofs():
    """The US list; the places of the promise test, only to stay away from them; other outlines of Epoch AI, so that they do not count as far land."""
    g = gpd.read_file(OUT / "campuses.geojson")
    no, more = [], []
    for f in ("outlines", "outlines_drawn"):
        for x in json.loads((HERE.parents[1] / "projects/G_data_centers/outputs" / f"{f}.geojson").read_text(encoding="utf-8"))["features"]:
            name = x["properties"]["site"].lower()
            promise = f == "outlines_drawn" or any(w in name for w in (*p2.PROMISE, "barber lake", "lake mariner"))
            (no if promise else more).append(p2.shape(x["geometry"]))
    ok = set(p2.campuses().id)
    return g, gpd.GeoSeries(no + list(g.geometry[~g.id.isin(ok)]), crs=4326), gpd.GeoSeries(more, crs=4326)


def burn(shapes, crs, T, n):
    q = [x for x in gpd.GeoSeries(shapes, crs=4326).to_crs(crs) if not x.is_empty and np.isfinite(x.bounds).all()]
    return rasterio.features.rasterize([(x, 1) for x in q], (n, n), transform=T, all_touched=True).astype(bool) if q else np.zeros((n, n), bool)


def load(i, g, avoid, more):
    """NDVI by year, land cover, sealed share, distance to this campus, and the land far from every data center."""
    a = np.load(CACHE / f"{i}.npz")["a"]
    crs, T, n = grid(g.geometry[g.id == i].iloc[0])
    away = lambda m: nd.distance_transform_edt(~m) * PX if m.any() else np.full((n, n), 1e6)
    me, rest, no, others = (away(burn(x, crs, T, n)) for x in (g.geometry[g.id == i], g.geometry[g.id != i], avoid, more))
    far = np.minimum.reduce([me, rest, no, others]) >= FAR
    v = np.where(a[:len(YEARS)] > 0, a[:len(YEARS)] / 100.0 - 1, np.nan)
    me = np.where((rest < me) | (no < 1000), np.inf, me)           # nearer to another data center: not this one's land
    if not LOCK.exists():
        v[:, ~far] = np.nan                                         # not to be seen before the rules are public
    return v, a[-2], a[-1] / 100.0, me, far


def mean(v, years):
    return np.mean([v[y - YEARS[0]] for y in years], axis=0)


def features(v, lc, seal, years):
    """What the land looked like at the start: greenness here and around, and what covered it. x: pixels x features."""
    b = mean(v, years)
    fill = np.where(np.isfinite(b), b, np.nanmedian(b))
    return np.stack([b, v[years[1] - YEARS[0]] - v[years[0] - YEARS[0]], nd.uniform_filter(fill, 9), nd.uniform_filter(fill, 33), lc, seal, nd.uniform_filter(seal, 9), nd.uniform_filter(seal, 33)], -1)


def excess(v, lc, seal, train, want, old, new, how, seed=0):
    """Change of NDVI beyond what land that looked the same did far from any data center, for the pixels in want."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    x, d = features(v, lc, seal, old), mean(v, new) - mean(v, old)
    ok = np.isfinite(d) & np.isfinite(x).all(-1) & (lc != 11)
    t = np.flatnonzero(train & ok)
    t = np.random.default_rng(seed).choice(t, min(len(t), 15000), replace=False)
    q = np.flatnonzero(want & ok)
    r = np.full(v.shape[1:], np.nan)
    if len(t) < 3000 or not len(q):
        return r
    X, D = x.reshape(-1, x.shape[-1]), d.ravel()
    if how == "same land cover":                                    # the simple one
        m = {c: D[t][X[t, 4] == c].mean() for c in np.unique(X[t, 4])}
        p = np.array([m.get(c, D[t].mean()) for c in X[q, 4]])
    else:
        p = HistGradientBoostingRegressor(max_iter=60, max_leaf_nodes=15, min_samples_leaf=100, l2_regularization=10, random_state=0).fit(X[t], D[t]).predict(X[q])
    r.flat[q] = D[q] - p
    return r


def rings(r, dist, need=0.4):
    """Mean excess change in every ring; None where less than this share of the ring has a value."""
    out = []
    for a, b in RINGS:
        m = dist == 0 if b == 0 else (dist > a) & (dist <= b)
        ok = m & np.isfinite(r)
        full = max(m.sum(), 1)
        out.append(float(r[ok].mean()) if ok.sum() >= 5 and ok.sum() / full >= need else None)
    return out


def fake_places(v, lc, seal, far, me, rng, k=6):
    """The same roofs put down on open land far from every data center."""
    y, x = np.nonzero(me == 0)
    if not len(y):                                                  # beside a promise site: left out
        return []
    y, x = y - int(y.mean()), x - int(x.mean())
    room = nd.binary_erosion(far, iterations=1000 // PX)            # 1 km of far land on every side
    c = np.flatnonzero(room & (seal < 0.3) & (lc != 11))
    out = []
    for q in rng.permutation(c)[:200]:
        a, b = q // far.shape[1] + y, q % far.shape[1] + x
        if a.min() < 0 or b.min() < 0 or a.max() >= far.shape[0] or b.max() >= far.shape[1] or not far[a, b].all() or seal[a, b].mean() >= 0.3:
            continue
        m = np.zeros(far.shape, bool)
        m[a, b] = True
        out.append(np.where(far, nd.distance_transform_edt(~m) * PX, np.inf))
        if len(out) == k:
            break
    return out


def one_noise(i, g, avoid, more):
    v, lc, seal, me, far = load(i, g, avoid, more)
    v = np.where(far, v, np.nan)
    out = {}
    for how in ("same land cover", "boosted trees"):
        out[how] = [rings(excess(v, lc, seal, far & (d >= FAR), d <= 2000, OLD, NEW, how), d) for d in fake_places(v, lc, seal, far, me, np.random.default_rng(i))]
    return i, out


def groups(ids, g, m=4000):
    """Campuses closer than 4 km share land: one case."""
    from scipy.cluster.hierarchy import fcluster, linkage
    c = g.set_index("id").loc[ids].to_crs(5070).geometry.centroid
    return fcluster(linkage(np.c_[c.x, c.y], "single"), m, "distance")


def noise():
    ids = [i for i in new_ids() if (CACHE / f"{i}.npz").exists()]
    g, avoid, more = roofs()
    with ThreadPoolExecutor(3) as ex:
        res = dict(ex.map(lambda i: one_noise(i, g, avoid, more), ids))
    (OUT / "cache" / "green_noise.json").write_text(json.dumps(res))
    k = groups(ids, g)
    print(len(ids), "campuses in", len(set(k)), "cases;", sum(len(r["boosted trees"]) for r in res.values()), "fake places at", sum(bool(r["boosted trees"]) for r in res.values()), "campuses")
    rng = np.random.default_rng(0)
    for how in ("same land cover", "boosted trees"):
        for j, (a, b) in enumerate(RINGS):
            f = [[x[j] for i, z in zip(ids, k) if z == c for x in res[i][how] if x[j] is not None] for c in sorted(set(k))]
            f = [x for x in f if len(x) >= 3]
            if len(f) < 5:
                print(how, (a, b), "too few")
                continue
            null = np.mean([rng.choice(x, 10000) for x in f], axis=0)
            print(f"{how:16s} {a:4d} to {b:4d} m: one place {np.std(np.concatenate(f)):.3f}; mean of {len(f)} cases {null.mean():+.4f}, 5% of draws below {np.quantile(null, 0.05):+.4f}")


def fakes():
    """Draws for the 2015-16 to 2025-26 change (from noise()) and, for the period before, made here."""
    return {int(k): v for k, v in json.loads((OUT / "cache" / "green_noise.json").read_text()).items()}


def one_score(i, g, avoid, more, dated, stand_in):
    """Real rings of one campus. stand_in: rehearsal, a fake place plays the campus and a loss of 0.03 is planted at 500 to 1000 m."""
    v, lc, seal, me, far = load(i, g, avoid, more)
    spots = fake_places(v, lc, seal, far, me, np.random.default_rng(i))
    if stand_in is not None:
        v = np.where(far, v, np.nan)
        if not spots:
            return i, None
        me = spots[0]
        v[YEARS.index(2025):, (me > 500) & (me <= 1000)] -= stand_in
        train = far & (me >= FAR)
    else:
        train = far
    want = me <= 2000
    out = {h: rings(excess(v, lc, seal, train, want, OLD, NEW, h), me) for h in ("boosted trees", "same land cover")}
    out["before"] = rings(excess(v, lc, seal, train, want, EARLY, OLD, "boosted trees"), me)
    out["before, fakes"] = [rings(excess(np.where(far, v, np.nan), lc, seal, far & (d >= FAR), d <= 2000, EARLY, OLD, "boosted trees"), d) for d in spots]
    if i in dated and stand_in is None:                             # year by year, for the campuses with a clearing date
        out["path"] = {y - dated[i]: rings(excess(v, lc, seal, train, want, OLD, (y, y), "boosted trees"), me) for y in range(2017, 2027)}
    return i, out


def verdict(real, fake, k):
    """Mean of one ring over the cases against draws with one fake place per case."""
    cases = [(np.mean(r), f) for c in sorted(set(k.values())) if (r := [real[i] for i in k if k[i] == c and real.get(i) is not None])
             and len(f := [x for i in k if k[i] == c for x in fake.get(i, []) if x is not None]) >= 3]
    r, rng = np.array([c[0] for c in cases]), np.random.default_rng(0)
    null = np.mean([rng.choice(c[1], 10000) for c in cases], axis=0)
    boot = np.random.default_rng(1).choice(r, (10000, len(r))).mean(1)
    return dict(cases=len(r), change=round(float(r.mean()), 4), low=round(float(np.quantile(boot, 0.025)), 4), high=round(float(np.quantile(boot, 0.975)), 4),
                needed=round(float(np.quantile(null, 0.05)), 4), chance=round(float((null <= r.mean()).mean()), 4), share_lower=round(float((r < 0).mean()), 2))


def score(stand_in=None):
    if stand_in is None and not LOCK.exists():
        sys.exit("REFUSED: the rules are not locked, so no land near a data center is looked at.")
    ids = new_ids()
    g, avoid, more = roofs()
    k = {i: int(c) for i, c in zip(ids, groups(ids, g))}
    dated = {d["id"]: int(d["cnn"][:4]) for d in json.loads((OUT / "clearing_dates.json").read_text()) if d["agree"] and d["cnn"] >= "2017-06"}
    use = ids if stand_in is None else ids[::3]
    with ThreadPoolExecutor(3) as ex:
        res = {i: r for i, r in ex.map(lambda i: one_score(i, g, avoid, more, dated, stand_in), use) if r}
    k, f, out = {i: c for i, c in k.items() if i in res}, fakes(), {}
    for j, (a, b) in enumerate(RINGS):
        name = "roof" if b == 0 else f"{a} to {b} m"
        for h in ("boosted trees", "same land cover"):
            out[f"{h}, {name}"] = verdict({i: r[h][j] for i, r in res.items()}, {i: [x[j] for x in f[i][h]] for i in res}, k)
        out[f"before anything was built, {name}"] = verdict({i: r["before"][j] for i, r in res.items()}, {i: [x[j] for x in r["before, fakes"]] for i, r in res.items()}, k)
    m, e = out["boosted trees, 500 to 1000 m"], out["before anything was built, 500 to 1000 m"]
    marks = [m["change"] < m["needed"], m["change"] <= -0.02, e["change"] >= e["needed"]]
    out["GR1"] = dict(marks=marks, verdict="not decided" if m["cases"] < 30 else "pass" if all(marks) else "fail")
    path = {}
    for r in res.values():
        for y, x in r.get("path", {}).items():
            path.setdefault(y, []).append(x)
    out["year by year"] = {y: dict(campuses=len(x), rings=[round(float(np.mean(q)), 3) if len(q := [z[j] for z in x if z[j] is not None]) >= 5 else None for j in range(len(RINGS))]) for y, x in sorted(path.items())}
    if stand_in is None:
        (OUT / "green_result.json").write_text(json.dumps(out, indent=1))
        (OUT / "green_campuses.json").write_text(json.dumps({i: dict(case=k[i], **{h: [None if x is None else round(x, 4) for x in r[h]] for h in ("boosted trees", "before")}) for i, r in res.items()}, indent=1))
    for n, v in out.items():
        print(n, v)


def check():
    rng = np.random.default_rng(0)
    n, dist = 300, np.hypot(*np.meshgrid(np.arange(300) - 150, np.arange(300) - 150)) * PX
    base, lc = 0.6 + nd.gaussian_filter(rng.normal(size=(n, n)), 8) * 2, np.full((n, n), 81)
    v = np.stack([base + 0.01 * rng.normal(size=(n, n)) for _ in YEARS])
    v[12:] += 0.05 - 0.3 * (dist < 300)                             # everything gets greener, the middle is cleared
    for how in ("same land cover", "boosted trees"):
        r = rings(excess(v, lc, np.zeros((n, n)), dist >= FAR, dist <= 2000, OLD, NEW, how), dist)
        assert abs(r[2] + 0.3) < 0.03 and abs(r[4]) < 0.02 and abs(r[5]) < 0.02, (how, r)


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore")
    if sys.argv[1] == "fetch":
        import common
        common.start()
        fetch([int(x) for x in sys.argv[2:]])
    else:
        check()
        {"noise": noise, "score": score, "rehearse": lambda: score(float(sys.argv[2]))}[sys.argv[1]]()
