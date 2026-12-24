"""Roof depth from the shadows in aerial photos, read twice in two different ways. No radar is read here.

Inside a tank the wall's shadow falls on the roof; outside it falls on the ground. Both are the rim's circle moved
along the same line, by the depth of the roof and by the height of the wall. A leaning photo moves both alike, so
depth = wall height x inner shift / outer shift.
Reading 1 fits the whole picture (lit roof, inner shadow, outer shadow, ground). Reading 2 measures the width of the
two dark bands along lines in the shadow's direction; it takes only that direction and a rough centre from reading 1.
The sunlit outside of the wall is as white as the roof, so inner shadow must be dark, and the sunny side may be
white wall or ground."""
import csv
import math
import sys

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.optimize import minimize

PX = {"2017": 1.0, "2019": 0.6, "2021": 0.6, "2023": 0.3}
DROP = {13: "fixed", 20: "fixed", 50: "fixed", 27: "building", 43: "building", 49: "building", 54: "building"}
WORK = 0.6  # metres per pixel used in the fit


def grey(z, px):
    g = z.astype(float).mean(-1)
    if px < WORK:
        k = round(WORK / px)
        g = g[:g.shape[0] // k * k, :g.shape[1] // k * k].reshape(g.shape[0] // k, k, -1, k).mean((1, 3))
        px *= k
    n = g.shape[0]
    c = (np.arange(n) + 0.5) * px - n * px / 2
    return g, c[None, :], -c[:, None], px


def regions(p, X, Y):
    """1 lit roof, 2 shade inside, 3 shade outside, 4 ground, 5 sunlit outside wall, 6 sunlit inside wall, 0 not used.
    p: rim centre, radius, rim-to-shadow shift, lean (base to rim), roof depth as a share of the wall."""
    cx, cy, r, ox, oy, lx, ly, f = p
    x, y = X - cx, Y - cy
    sx, sy = ox + lx, oy + ly
    rim = x * x + y * y < r * r
    roof = (x + f * lx) ** 2 + (y + f * ly) ** 2 < r * r
    lit = (x - f * ox) ** 2 + (y - f * oy) ** 2 < r * r
    away = x * sx + y * sy > 0
    shade = sweep(x + lx, y + ly, sx, sy)
    tank = sweep(x + lx, y + ly, lx, ly)
    out = np.where(np.minimum(shade, tank) < r + 10, 4, 0)
    out[shade < r] = 3
    wall = tank < r
    out[wall & ~away] = 5
    out[wall & away] = 3
    out[rim] = 2
    out[rim & ~roof & away] = 6
    out[rim & roof & lit] = 1
    return out


def sweep(x, y, vx, vy):
    """Distance to the line from (0, 0) to (vx, vy)."""
    t = np.clip((x * vx + y * vy) / max(vx * vx + vy * vy, 1e-9), 0, 1)
    return np.hypot(x - t * vx, y - t * vy)


def cost(p, g, X, Y, d, sun):
    if not (0 <= p[7] <= 1.05 and abs(p[2] - d / 2) < 4 and math.hypot(p[5], p[6]) < 8
            and math.hypot(p[3] - sun[0], p[4] - sun[1]) < 7):
        return 1e9
    k = regions(p, X, Y)
    s = n = 0
    mid = {}
    for i in (1, 4, 3, 2, 5, 6):
        v = g[k == i]
        if v.size > 20:
            mid[i] = np.median(v)
            if i == 3:
                mid[i] = min(mid[i], mid.get(4, 255) - 20)
            if i == 2:  # shade is nearer to the shadow outside than to the sunlit roof
                mid[i] = min(mid[i], (mid.get(1, 255) + mid.get(3, 60)) / 2)
            if i in (5, 6):  # a sunlit wall is not dark
                mid[i] = max(mid[i], mid.get(4, 0))
            s += np.minimum(np.abs(v - mid[i]), 70).sum()
            n += v.size
    return s / n + 0.03 * math.hypot(p[5], p[6])  # no steep lean unless the photo shows it


def fit(g, X, Y, d, sun):
    """Best picture. d: width in metres. sun: usual shadow shift on that photo."""
    X, Y = np.broadcast_arrays(X, Y)
    use = np.flatnonzero(np.hypot(X, Y).ravel() < d / 2 + 38)
    use = np.random.default_rng(0).permutation(use)
    G, X, Y = g.ravel(), X.ravel(), Y.ravel()

    def go(x, k, step, n):
        return minimize(lambda a: cost(a, G[k], X[k], Y[k], d, sun), x, method="Nelder-Mead",
                        options=dict(initial_simplex=simplex(list(x), step), xatol=0.01, fatol=0.002, maxiter=n))
    big = [3, 3, 1.5, 3, 3, 2, 2, 0.12]
    q = min((go([0, 0, d / 2, *sun, lx, 0.5, f], use[:5000], big, 220) for f in (0.05, 0.35, 0.7, 0.92) for lx in (-3, 3)),
            key=lambda q: q.fun)
    for _ in range(3):
        q = go(q.x, use[:20000], [b / 4 for b in big], 300)
    if q.x[7] < 0.2:  # nearly full tanks: the search stops early, so start again from full, with both leans
        for lx in (-3, 3):
            t = go([*q.x[:5], lx, 0.5, 0.01], use[:20000], [1, 1, 0.5, 1, 1, 1, 1, 0.03], 500)
            q = min(q, t, key=lambda a: a.fun)
    return np.array(q.x), q.fun


def simplex(p, step):
    return np.array([p] + [[v + (s if i == j else 0) for j, v in enumerate(p)] for i, s in enumerate(step)])


def edges(g, px, p):
    """Reading 2: width of the dark band inside over the width of the dark band outside, on nine parallel lines."""
    cx, cy, r, ox, oy, *_ = p
    L = math.hypot(ox, oy)
    ux, uy = ox / L, oy / L
    n = g.shape[0]
    s = np.arange(-r - 12, r + 45, 0.2)
    got = []
    for off in np.linspace(-0.4, 0.4, 9) * r:
        half = math.sqrt(r * r - off * off)
        x, y = cx + s * ux - off * uy, cy + s * uy + off * ux
        v = gaussian_filter(map_coordinates(g, [(-y + n * px / 2) / px - 0.5, (x + n * px / 2) / px - 0.5], order=1, mode="nearest"), 2)
        roof = np.median(v[np.abs(s) < half * 0.4])
        out = np.min(v[(s > half) & (s < half + 8)])
        ground = np.median(v[(s > half + L + 3) & (s < half + L + 10)])
        a = runs(s, v < (min(roof, ground) + out) / 2, half - 5, half + 8)
        b = runs(s, (v < (roof + out) / 2) & (s > -half), -half - 1, -half + 5)
        if a:
            got.append(b / a)
    return float(np.median(got)) if len(got) > 4 else float("nan")


def runs(s, dark, lo, hi):
    """Width of the longest dark band that starts between lo and hi. Gaps under 1 m are bridged."""
    best, i = 0.0, 0
    e = np.flatnonzero(np.diff(np.r_[0, dark.astype(int), 0]))
    bands = [[s[a], s[min(b, len(s) - 1)]] for a, b in zip(e[::2], e[1::2])]
    while i + 1 < len(bands):
        if bands[i + 1][0] - bands[i][1] < 1:
            bands[i][1] = bands.pop(i + 1)[1]
        else:
            i += 1
    for a, b in bands:
        if lo <= a <= hi:
            best = max(best, b - a)
    return best


def fake(d=70, f=0.4, o=(-16, 7), lean=(3, 1), px=0.6, noise=12, seed=0):
    n = round(150 / px)
    c = (np.arange(n) + 0.5) * px - 75
    X, Y = c[None, :], -c[:, None]
    k = regions([1.5, -2, d / 2, *o, *lean, f], X, Y)
    g = np.choose(k, [130, 200, 80, 50, 130, 195, 185]).astype(float)
    g = gaussian_filter(g, 0.8) + np.random.default_rng(seed).normal(0, noise, g.shape)
    return np.clip(g, 0, 255), X, Y, px


def check(job):
    f, lean = job
    g, X, Y, px = fake(f=f, lean=lean)
    p, _ = fit(g, X, Y, 71, (-13, 4))
    return f, lean, p[7], edges(g, px, p)


def demo(pool):
    for f, lean, one, two in pool.map(check, [(f, l) for f in (0.0, 0.05, 0.3, 0.7, 0.95) for l in ((3, 1), (-3, 1))]):
        print(f"made-up tank {f:.2f} lean {lean}: reading 1 {one:.3f}, reading 2 {two:.3f}")
        assert abs(one - f) < (0.04 if f != 0.05 else 0.06)
        assert abs(two - f) < (0.06 if f != 0.05 else 0.1)  # a shadow under 1 m wide cannot be seen in these photos


SUN = {"2017": (-14, 2), "2019": (-8, 5), "2021": (-19, 2), "2023": (-14, 2)}  # usual shift, first look at each photo


def read(job):
    t, year = job
    g, X, Y, px = grey(np.load(f"projects/E_oil_tanks/outputs/cache/naip/{t['osm']}_{year}.npy"), PX[year])
    p, v = fit(g, X, Y, float(t["diameter_m"]), SUN[year])
    return [int(t["order"]), year] + [f"{a:.4f}" for a in p] + [f"{v:.3f}", f"{edges(g, px, p):.4f}"]


if __name__ == "__main__":
    from multiprocessing import Pool
    with Pool(4) as pool:
        demo(pool)
        print("self-check passed")
        T = [t for t in csv.DictReader(open("projects/E_oil_tanks/outputs/tanks.csv")) if int(t["order"]) not in DROP]
        for year in [y for y in PX if y in sys.argv]:
            R = pool.map(read, [(t, year) for t in T], chunksize=2)
            with open(f"projects/E_oil_tanks/outputs/cache/shadows_{year}.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow("order year cx cy r ox oy lx ly f cost f2".split())
                w.writerows(R)
            print(year, len(R), "tanks read")
