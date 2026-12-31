"""Looked at after the GR1 result. Nothing here changes the verdict.

    python projects/I_muddy_water/09_green_after.py
"""
import importlib.util
import json
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("green", HERE / "08_green.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
R = {int(i): r for i, r in json.loads((m.OUT / "green_campuses.json").read_text()).items()}
g, avoid, more = m.roofs()
c = g.set_index("id").geometry.centroid
state = {i: "Virginia" if -78.2 < c[i].x < -77 and 38.4 < c[i].y < 39.4 else "elsewhere" for i in R}


def mean(ids, j=4, k="boosted trees"):
    by = {}
    for i in ids:
        if R[i][k][j] is not None:
            by.setdefault(R[i]["case"], []).append(R[i][k][j])
    v = np.array([np.mean(x) for x in by.values()])
    b = np.random.default_rng(1).choice(v, (10000, len(v))).mean(1)
    return f"{v.mean():+.3f} (95% range {np.quantile(b, 0.025):+.3f} to {np.quantile(b, 0.975):+.3f}, {len(v)} cases, median {np.median(v):+.3f})"


def lost(i):
    """Share of the ring 500 to 1000 m that lost more than 0.2, and the mean of the rest: a few cleared plots, or thinner green everywhere?"""
    v, lc, seal, me, far = m.load(i, g, avoid, more)
    out = []
    spots = m.fake_places(v, lc, seal, far, me, np.random.default_rng(i))[:1]
    for d, train, w in [(me, far, v)] + [(d, far & (d >= m.FAR), np.where(far, v, np.nan)) for d in spots]:
        r = m.excess(w, lc, seal, train, (d > 500) & (d <= 1000), m.OLD, m.NEW, "boosted trees")
        r = r[np.isfinite(r)]
        out.append((float((r < -0.2).mean()), float(r[r >= -0.2].mean())) if len(r) > 50 else (np.nan, np.nan))
    return out if len(out) == 2 else out + [(np.nan, np.nan)]


if __name__ == "__main__":
    va = [i for i in R if state[i] == "Virginia"]
    print("500 to 1000 m, all:", mean(R))
    print("  northern Virginia:", mean(va))
    print("  everywhere else:  ", mean([i for i in R if i not in va]))
    big = g.set_index("id").roof_m2
    half = np.median([big[i] for i in R])
    print("  larger half by roof:", mean([i for i in R if big[i] >= half]), "\n  smaller half:", mean([i for i in R if big[i] < half]))
    v = sorted(x for i in R if (x := R[i]["boosted trees"][4]) is not None)
    print("  without the 5 campuses that lost most:", mean([i for i in R if R[i]["boosted trees"][4] is not None and R[i]["boosted trees"][4] > v[4]]))
    with ThreadPoolExecutor(3) as ex:
        a = np.array(list(ex.map(lost, R)))
    print("  share of the ring that lost more than 0.2: %.1f%% at data centers, %.1f%% at fake ones; change of the rest %+.3f and %+.3f" % (100 * np.nanmean(a[:, 0, 0]), 100 * np.nanmean(a[:, 1, 0]), np.nanmean(a[:, 0, 1]), np.nanmean(a[:, 1, 1])))
