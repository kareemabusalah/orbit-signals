"""Built data centers against places where one was planned and dropped (GR2). Same measure as GR1, same code.

Land within 3 km of a planned site is hidden until outputs/cache/LOCK_PLANNED exists.
    python projects/I_muddy_water/13_compare.py fetch
    python projects/I_muddy_water/13_compare.py part rehearse 0   (to 3, side by side; the same with score)
    python projects/I_muddy_water/13_compare.py rehearse   stand-ins on land far away: what can the test detect?
    python projects/I_muddy_water/13_compare.py score      once. Rules: PROTOCOL.md, the GR2 line
"""
import importlib.util
import json
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("green", HERE / "08_green.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
USED = sorted({*m.EARLY, *m.OLD, *m.NEW})
LOCK, TEST, BINS = HERE / "outputs/cache/LOCK_PLANNED", 4, (0, 0.1, 0.25, 0.5, 1.01)      # TEST: the ring 500 to 1,000 m


def places():
    """Dropped sites, each with the roofs of one real campus put down on its point, so that distances mean the same as in GR1."""
    p = gpd.read_file(m.OUT / "planned.geojson")
    p = p[p.group == "dropped"].reset_index(drop=True)
    g = gpd.read_file(m.OUT / "campuses.geojson").set_index("id").geometry
    ids, out = m.new_ids(), []
    for i, point in zip(p.id, p.geometry):
        roof = g[[np.random.default_rng(i).choice(ids)]]
        r = roof.to_crs(roof.estimate_utm_crs()).iloc[0]
        c = gpd.GeoSeries([point], crs=4326)
        crs = c.estimate_utm_crs()
        q, o = c.to_crs(crs).iloc[0], r.centroid
        out.append(gpd.GeoSeries([shapely.affinity.translate(r, q.x - o.x, q.y - o.y)], crs=crs).to_crs(4326).iloc[0])
    return p.set_geometry(gpd.GeoSeries(out, crs=4326))


def fetch():
    p = places()

    def go(a):
        f = m.CACHE / f"{a[0]}.npz"
        if not f.exists():
            s = m.picture(*m.grid(a[1]), years=USED)               # the other years stay empty: no test here reads them
            full = np.zeros((len(m.YEARS) + 2, *s.shape[1:]), np.uint8)
            full[[*(y - m.YEARS[0] for y in USED), -2, -1]] = s
            np.savez_compressed(f, a=full)
        return a[0]

    with ThreadPoolExecutor(3) as ex:
        for n, i in enumerate(ex.map(go, zip(p.id, p.geometry)), 1):
            print(n, i, flush=True)


def developed(v, lc, seal, me, far):
    return float(np.isin(lc, (21, 22, 23, 24))[me <= 2000].mean())


def one(i, p, g, avoid, more, stand_in):
    """The rings of one dropped place, as one_score() of GR1 makes them, without the parts this test does not use."""
    both = pd.concat([g[["id", "geometry"]], p.loc[p.id == i, ["id", "geometry"]]])
    v, lc, seal, me, far = m.load(i, both, avoid, more)
    r, train = dict(developed=developed(v, lc, seal, me, far)), far
    if stand_in:
        spots = m.fake_places(v, lc, seal, far, me, np.random.default_rng(i))
        if not spots:
            return None
        v, me = np.where(far, v, np.nan), spots[0]
        train = far & (me >= m.FAR)
    x = m.excess(v, lc, seal, train, me <= 2000, m.OLD, m.NEW, "boosted trees")
    r["rings"] = m.rings(x, me)
    r["change"] = r["rings"][TEST]
    r["before"] = m.rings(m.excess(v, lc, seal, train, me <= 2000, m.EARLY, m.OLD, "boosted trees"), me)[TEST]
    size = p.loc[p.id == i, "site_m"].iloc[0]
    if not stand_in and size < 900:                              # beside it: the same ring without the planned site itself
        yy, xx = np.indices(me.shape)
        x[np.hypot(yy - me.shape[0] / 2, xx - me.shape[1] / 2) * m.PX <= size] = np.nan
        r["outside"] = m.rings(x, me, 0.2)[TEST]
    return r


def built():
    """The saved rings of GR1, and how developed the land around each campus was in 2016."""
    f = m.OUT / "cache" / "built_developed.json"
    R = {int(k): r for k, r in json.loads((m.OUT / "green_campuses.json").read_text()).items()}
    if not f.exists():
        g, avoid, more = m.roofs()
        f.write_text(json.dumps({i: developed(*m.load(i, g, avoid, more)) for i in R}))
    d = json.loads(f.read_text())
    return [dict(case=r["case"], developed=d[str(i)], change=r["boosted trees"][TEST], before=r["before"][TEST]) for i, r in R.items()]


def gap(a, b, what="change", draws=10000):
    """Built minus dropped. Places of one case are averaged; dropped cases are weighted to the built mix of developed land."""
    def table(z):
        z = pd.DataFrame(z).dropna(subset=[what, "developed"]).groupby("case")[[what, "developed"]].mean()
        return z[what].to_numpy(), np.digitize(z.developed, BINS) - 1
    (x, bx), (y, by) = table(a), table(b)
    rng = np.random.default_rng(0)

    def diff(i, j):
        w = np.bincount(bx[i], minlength=4) / len(i)
        n = np.bincount(by[j], minlength=4)
        w = np.where(n > 0, w, 0) / w[n > 0].sum()
        return x[i].mean(), (w * np.bincount(by[j], y[j], 4) / np.maximum(n, 1)).sum()

    d = np.array([np.subtract(*diff(rng.integers(0, len(x), len(x)), rng.integers(0, len(y), len(y)))) for _ in range(draws)])
    u, v = diff(np.arange(len(x)), np.arange(len(y)))
    return dict(built=round(u, 4), dropped=round(v, 4), dropped_plain=round(float(y.mean()), 4), gap=round(u - v, 4), low=round(float(np.quantile(d, 0.025)), 4),
                high=round(float(np.quantile(d, 0.975)), 4), built_cases=len(x), dropped_cases=len(y), spread=round(float(y.std()), 4))


PARTS = 4


def part(mode, k):
    """One quarter of the places, so that four can run side by side."""
    if mode == "score" and not LOCK.exists():
        sys.exit("REFUSED: the rules are not locked.")
    p = places()
    g, avoid, more = m.roofs()
    rows = [dict(id=int(i), case=int(c), **r) for i, c in list(zip(p.id, p.case))[k::PARTS] if (r := one(i, p, g, avoid, more, mode == "rehearse"))]
    (m.OUT / "cache" / f"planned_{mode}_{k}.json").write_text(json.dumps(rows))
    print(mode, k, len(rows))


def rows_of(mode):
    return sorted((r for k in range(PARTS) for r in json.loads((m.OUT / "cache" / f"planned_{mode}_{k}.json").read_text())), key=lambda r: r["id"])


def rehearse():
    rows, a = rows_of("rehearse"), built()
    print(len(rows), "stand-ins")
    print("nothing happens at the dropped places:", gap(a, rows, draws=3000))
    for loss in (0.01, 0.015, 0.02, 0.03):
        print(f"dropped places lose {loss}:", gap(a, [dict(r, change=None if r["change"] is None else r["change"] - loss) for r in rows], draws=3000))


def score():
    rows, a, out = rows_of("score"), built(), {}
    out["GR2"] = r = gap(a, rows)
    out["verdict"] = "not decided" if r["dropped_cases"] < 60 else "pass" if r["gap"] <= -0.01 and r["high"] < 0 else "fail"
    out["before anything was built"] = gap(a, rows, "before")
    out["without the planned site itself"] = gap(a, [dict(x, change=x["outside"]) for x in rows if x.get("outside") is not None])
    for lo, hi in zip(BINS, BINS[1:]):
        u, v = ([x["change"] for x in z if lo <= x["developed"] < hi and x["change"] is not None] for z in (a, rows))
        out[f"developed {lo} to {hi}"] = dict(built=round(float(np.mean(u)), 4), places=len(u), dropped=round(float(np.mean(v)), 4) if v else None, dropped_places=len(v))
    out["dropped, every ring"] = [round(float(np.mean([x["rings"][j] for x in rows if x["rings"][j] is not None])), 4) for j in range(len(m.RINGS))]
    (m.OUT / "planned_result.json").write_text(json.dumps(out, indent=1))
    (m.OUT / "planned_places.json").write_text(json.dumps(rows, indent=1))
    for k, v in out.items():
        print(k, v)


def check():
    rng = np.random.default_rng(1)
    z = lambda n, shift: [dict(case=i, developed=d, change=-0.1 * d + shift + 0.01 * rng.normal()) for i, d in enumerate(rng.uniform(0, 1, n) ** (1 if shift else 3))]
    r = gap(z(300, -0.03), z(300, 0), draws=500)                 # the two groups differ in how developed they are; the gap must still be the planted one
    assert abs(r["gap"] + 0.03) < 0.006 and r["low"] < r["gap"] < r["high"], r


if __name__ == "__main__":
    check()
    built()                                        # read before the lock is swapped: GR1 land is already open
    m.LOCK = LOCK
    if sys.argv[1] == "fetch":
        import common
        common.start()
        fetch()
    elif sys.argv[1] == "part":
        part(sys.argv[2], int(sys.argv[3]))
    else:
        {"rehearse": rehearse, "score": score}[sys.argv[1]]()
