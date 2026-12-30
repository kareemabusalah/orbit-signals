"""Colour of ponds over time. First only the comparison ponds: how much do ponds change on their own?

Red light coming back from the water (log10, Sentinel-2 L1C) stands for mud. A pond is always compared with other ponds in the same image.
    python projects/I_muddy_water/06_pond_colour.py fetch        comparison ponds only
    python projects/I_muddy_water/06_pond_colour.py noise        fake clearings at comparison ponds, and what the test can detect
    python projects/I_muddy_water/06_pond_colour.py fetch down   ponds downstream; refused without outputs/cache/LOCK_MUD
    python projects/I_muddy_water/06_pond_colour.py score        once. Rules: PROTOCOL.md, the HI1 line
"""
import datetime as dt
import importlib.util
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from sklearn.linear_model import RidgeCV
from sklearn.svm import SVR
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))


def load(n):
    spec = importlib.util.spec_from_file_location(n[:2] + "m", HERE / n)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


p2, p3 = load("02_ponds.py"), load("03_clearing.py")
OUT, CACHE, LOCK = HERE / "outputs", HERE / "outputs" / "cache" / "colour", HERE / "outputs" / "cache" / "LOCK_MUD"
BIG, N_OTHER, BEFORE, AFTER = 10000, 14, 3 * 365, 2 * 365       # largest pond (10 m pixels), comparison ponds, days around the clearing
MONTHS = range(4, 12)                                           # no winter: ice and low sun


def sites():
    """Campuses dated the same by both models, with two years of images before and one after, and a pond of up to 100 ha downstream."""
    d = {r["id"]: r for r in json.loads((OUT / "clearing_dates.json").read_text())}
    out = []
    for r in json.loads((OUT / "ponds.json").read_text()):
        down = [p for p in r["down"] if p["inner"] <= BIG]
        if down and d[r["id"]]["agree"] and "2018-06" <= d[r["id"]]["cnn"][:7] <= "2025-06":
            other = sorted((p for p in r["other"] if p["inner"] <= BIG), key=lambda p: -min(p["inner"], 400))[:N_OTHER]
            out.append(dict(r, date=d[r["id"]]["cnn"], down=down, other=other))
    return out


def polygons(r, ponds):
    """Outline of the inner pixels of each pond, from the summer 2017 water map."""
    import ee
    import rasterio.features
    from scipy import ndimage as nd
    from shapely.geometry import shape
    s, q = 1 / 1200, 9
    n = int(2 * p2.HALF_KM / 111.2 / s)
    x0, y1 = round((r["lon"] - n * s / 2) / s) * s, round((r["lat"] + n * s / 2) / s) * s
    w = ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1").filterDate("2017-06-01", "2017-10-01").select("water").mean().unmask(0).multiply(100).toUint8()
    wet = p2.grab(w, x0, y1, s / q, n * q) >= 50
    lab, k = nd.label(wet)
    pos = nd.center_of_mass(wet, lab, range(1, k + 1))
    c = np.array([(x0 + (b + 0.5) * s / q, y1 - (a + 0.5) * s / q) for a, b in pos])
    inner = nd.binary_erosion(wet, np.ones((3, 3)))
    T = rasterio.transform.from_origin(x0, y1, s / q, s / q)
    out = []
    for p in ponds:
        i = int(np.hypot(c[:, 0] - p["lon"], c[:, 1] - p["lat"]).argmin()) + 1
        assert np.hypot(*(c[i - 1] - (p["lon"], p["lat"]))) < 2e-4, "pond not found again"
        m = inner & (lab == i)
        out.append(p2_union([shape(g) for g, v in rasterio.features.shapes(m.astype("uint8"), mask=m, transform=T)]))
    return out


def p2_union(g):
    import shapely
    return shapely.union_all(g)


def series(r, polys):
    """[date, pond number, log10 red, log10 green, share of clear pixels]"""
    import ee
    from shapely.geometry import mapping
    fc = ee.FeatureCollection([ee.Feature(ee.Geometry(mapping(g.simplify(2e-5))), {"b": i}) for i, g in enumerate(polys)])
    cs = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED")
    d0 = dt.date.fromisoformat(r["date"])
    a, b = max(d0 - dt.timedelta(BEFORE), dt.date(2016, 1, 1)), min(d0 + dt.timedelta(AFTER), dt.date(2026, 12, 1))

    def f(im):
        ok = im.select("cs_cdf").gte(0.65).And(im.select("B11").lt(1000))       # clear, and water: dark at 1.6 micrometres
        x = im.select(["B4", "B3"]).updateMask(ok).addBands(ok.rename("ok").unmask(0))
        q = x.reduceRegions(fc, ee.Reducer.mean(), 10).filter(ee.Filter.notNull(["B4"]))
        return ee.Feature(None, {"t": im.date().format("YYYY-MM-dd"), **{k: q.aggregate_array(k) for k in ("b", "B4", "B3", "ok")}})

    out = []
    for y in range(a.year, b.year + 1):
        lo, hi = max(a, dt.date(y, MONTHS[0], 1)), min(b, dt.date(y, MONTHS[-1] + 1, 1))
        if lo < hi:
            col = ee.ImageCollection("COPERNICUS/S2_HARMONIZED").filterBounds(fc).filterDate(str(lo), str(hi)).filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 70)).linkCollection(cs, ["cs_cdf"])
            for x in p3.patient(col.map(f).getInfo)["features"]:
                q = x["properties"]
                out += [[q["t"], i, round(float(np.log10(u)), 4), round(float(np.log10(v)), 4), round(o, 2)] for i, u, v, o in zip(q["b"], q["B4"], q["B3"], q["ok"]) if o >= 0.7 and u > 0]
    return out


def fetch(kind):
    if kind == "down" and not LOCK.exists():
        sys.exit("REFUSED: the rules are not locked, so no pond downstream of a data center is looked at.")
    CACHE.mkdir(parents=True, exist_ok=True)

    def go(r):
        f = CACHE / f"{kind}_{r['id']}.json"
        if not f.exists():
            f.write_text(json.dumps(series(r, polygons(r, r[kind]))))
        return r["id"], len(json.loads(f.read_text()))

    with ThreadPoolExecutor(2) as ex:
        for i, n in ex.map(go, sites()):
            print(kind, i, n, flush=True)


# ---------- how far does a pond move away from what the other ponds say? ----------

def table(rows, n):
    """Months x ponds: median log red of the clear images of a month."""
    by = {}
    for t, i, red, *_ in rows:
        by.setdefault((t[:7], i), []).append(red)
    ms = sorted({k[0] for k in by})
    a = np.full((len(ms), n), np.nan)
    for (m, i), v in by.items():
        a[ms.index(m), i] = np.median(v)
    return ms, a


def features(a, ms, j):
    """What the other ponds say in each month: their median, quartiles, and the season."""
    o = np.delete(a, j, 1)
    o = o - np.nanmedian(o, 0)                       # each pond against its own usual colour
    m = np.array([int(x[5:]) for x in ms]) * np.pi / 6
    return np.column_stack([np.nanmedian(o, 1), np.nanpercentile(o, 25, 1), np.nanpercentile(o, 75, 1), np.sin(m), np.cos(m)]), np.isfinite(o).sum(1)


def effect(a, ms, j, date, how):
    """Change of pond j after the date, beyond what the other ponds did. None if there are too few months."""
    X, k = features(a, ms, j)
    y = a[:, j]
    ok = np.isfinite(y) & (k >= 4)
    after = np.array([m >= date[:7] for m in ms])
    if (ok & ~after).sum() < 10 or (ok & after).sum() < 6:
        return None
    if how == "difference":                          # the simple one: difference in differences
        r = y - X[:, 0]
        return float(np.mean(r[ok & after]) - np.mean(r[ok & ~after]))
    model = make_pipeline(StandardScaler(), RidgeCV(np.logspace(-1, 3, 9)) if how == "regression" else SVR(C=0.3, epsilon=0.02))
    tr = np.nonzero(ok & ~after)[0]
    left = [y[q] - model.fit(X[np.setdiff1d(tr, q)], y[np.setdiff1d(tr, q)]).predict(X[q]) for q in np.array_split(tr, 5)]
    model.fit(X[tr], y[tr])
    q = np.nonzero(ok & after)[0]
    return float(np.mean(y[q] - model.predict(X[q])) - np.mean(np.concatenate(left)))


def noise():
    S = [r for r in sites() if (CACHE / f"other_{r['id']}.json").exists()]
    fake = {h: {} for h in ("difference", "regression", "support vector machine")}
    for r in S:
        ms, a = table(json.loads((CACHE / f"other_{r['id']}.json").read_text()), len(r["other"]))
        for h in fake:
            e = [effect(a, ms, j, r["date"], h) for j in range(a.shape[1])]
            fake[h][r["id"]] = [x for x in e if x is not None]
    print(len(S), "campuses,", sum(len(v) for v in fake["difference"].values()), "comparison ponds with enough months")
    rng, res = np.random.default_rng(0), {}
    for h, f in fake.items():
        v = np.concatenate([x for x in f.values() if x])
        ok = [np.array(x) for x in f.values() if len(x) >= 3]
        null = np.array([np.mean([rng.choice(x) for x in ok]) for _ in range(4000)])          # one pond per campus, nothing happened there
        cut = np.quantile(null, 0.95)
        power = {p: float(np.mean(null + np.log10(1 + p / 100) > cut)) for p in (5, 10, 15, 20, 30, 40)}
        res[h] = dict(ponds=len(v), spread=round(float(v.std()), 4), campuses=len(ok), needed_percent=round(float(100 * (10 ** cut - 1)), 1), power=power)
        print(f"{h:24s} one pond moves by {100 * (10 ** v.std() - 1):.0f}% on its own; mean of {len(ok)} campuses must rise by {res[h]['needed_percent']}% to count;  chance to notice a rise of " + ", ".join(f"{p}%: {q:.0%}" for p, q in power.items()))
    (OUT / "pond_noise.json").write_text(json.dumps(res, indent=1))


def joined(r, other, down):
    """One table with the comparison ponds first and one downstream pond in the last column."""
    n = len(r["other"])
    return table(other + [[t, n, *v] for t, _, *v in down], n + 1)


def groups(S):
    """Campuses whose first pond on the way down is the same pond are one case."""
    g = []
    for r in S:
        p = min(r["down"], key=lambda p: p["down_km"])
        k = next((q for q in g if abs(q[0]["lon"] - p["lon"]) < 1e-3 and abs(q[0]["lat"] - p["lat"]) < 1e-3), None)
        k[1].append(r) if k else g.append((p, [r]))
    return [v for _, v in g]


def verdict(real, fake, seed=0):
    """real: one change per case. fake: for each case the changes of its comparison ponds. Draws one comparison pond per case, 10,000 times."""
    rng = np.random.default_rng(seed)
    null = np.mean([rng.choice(f, 10000) for f in fake], axis=0)
    m = float(np.mean(real))
    boot = np.random.default_rng(seed + 1).choice(real, (10000, len(real))).mean(1)
    pc = lambda v: round(float(100 * (10 ** v - 1)), 1)
    ok = [bool(m > np.quantile(null, 0.95)), pc(m) >= 5]
    return dict(cases=len(real), rise_percent=pc(m), low=pc(np.quantile(boot, 0.025)), high=pc(np.quantile(boot, 0.975)), comparison_mean=pc(null.mean()), needed=pc(np.quantile(null, 0.95)),
                chance=round(float(np.mean(null >= m)), 4), marks=ok, verdict="not decided" if len(real) < 12 else "pass" if all(ok) else "fail")


def score():
    S, res, out = sites(), {}, []
    dat = {r["id"]: {k: json.loads((CACHE / f"{k}_{r['id']}.json").read_text()) for k in ("other", "down")} for r in S}
    first = {r["id"]: min(range(len(r["down"])), key=lambda i: r["down"][i]["down_km"]) for r in S}
    pick = lambda r, i: [x for x in dat[r["id"]]["down"] if x[1] == i]

    def run(how, which, shift=0):
        real, fake, km = [], [], []
        for g in groups(S):
            e, f = [], []
            for r in g:
                date = str(dt.date.fromisoformat(r["date"]) - dt.timedelta(shift))
                cut = (lambda rows: [x for x in rows if x[0] < r["date"]]) if shift else (lambda rows: rows)
                other = cut(dat[r["id"]]["other"])
                for i in which(r):
                    ms, a = joined(r, other, cut(pick(r, i)))
                    v = effect(a, ms, a.shape[1] - 1, date, how)
                    if v is not None:
                        e.append(v)
                        if how == "regression" and not shift and i == first[r["id"]]:
                            out.append(dict(campus=r["id"], name=r["name"], cleared=r["date"][:7], pond_km=r["down"][i]["down_km"], pond_ha=round(r["down"][i]["inner"] / 100, 1), change_percent=round(100 * (10 ** v - 1), 1)))
                ms, a = table(other, len(r["other"]))
                f += [x for x in (effect(a, ms, j, date, how) for j in range(a.shape[1])) if x is not None]
            if e and len(f) >= 3:
                real.append(float(np.mean(e)))
                fake.append(np.array(f))
                km.append(min(r["down"][first[r["id"]]]["down_km"] for r in g))
        return real, fake, km

    near = lambda r: [first[r["id"]]]
    real, fake, km = run("regression", near)
    res["HI1"] = verdict(real, fake)
    for t, keep in (("first pond within 2 km", lambda k: k <= 2), ("first pond farther than 2 km", lambda k: k > 2)):
        q = [i for i, k in enumerate(km) if keep(k)]
        res[t] = verdict([real[i] for i in q], [fake[i] for i in q])
    res["difference in differences"] = verdict(*run("difference", near)[:2])
    res["support vector machine"] = verdict(*run("support vector machine", near)[:2])
    res["all ponds on the way down"] = verdict(*run("regression", lambda r: range(len(r["down"])))[:2])
    v = run("regression", near, shift=365)
    res["fake date, one year too early"] = verdict(*v[:2]) if v[0] else None
    (OUT / "mud_result.json").write_text(json.dumps(res, indent=1))
    (OUT / "mud_cases.json").write_text(json.dumps(out, indent=1))
    for k, v in res.items():
        print(k, v)
    for r in sorted(out, key=lambda r: -r["change_percent"]):
        print(r)


def check():
    rng = np.random.default_rng(1)
    ms = [f"{y}-{m:02d}" for y in range(2018, 2023) for m in MONTHS]
    common = 0.1 * np.sin(np.arange(len(ms)))
    a = 2.8 + common[:, None] + 0.02 * rng.normal(size=(len(ms), 8))
    a[np.array(ms) >= "2021-01", 0] += 0.15
    for h in ("difference", "regression", "support vector machine"):
        assert abs(effect(a, ms, 0, "2021-01-01", h) - 0.15) < 0.04, h
        assert abs(effect(a, ms, 3, "2021-01-01", h)) < 0.04, h
    f = [rng.normal(0, 0.04, 12) for _ in range(15)]
    assert verdict([0.06] * 15, f)["verdict"] == "pass" and verdict([0.0] * 15, f)["verdict"] == "fail" and verdict([0.06] * 9, f[:9])["verdict"] == "not decided"


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore")
    check()
    if sys.argv[1:2] == ["fetch"]:
        import common
        common.start()
        fetch("down" if sys.argv[2:] == ["down"] else "other")
    else:
        {"noise": noise, "score": score}[sys.argv[1]]()
