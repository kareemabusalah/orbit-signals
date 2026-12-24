"""Lake level of each scene from the shadow edge, one edge per scene fitted to all walls together.

The rules are in PROTOCOL.md (the lock 1 text). WORKPLAN.md section 3 holds the method. The gauge is locked out.

    python projects/B_reservoir_shadows/04_levels.py summer    June images, with the winter shadow map (control)
    python projects/B_reservoir_shadows/04_levels.py winter    all winter scenes (needs the alignment gate)
"""
import csv
import datetime as dt
import importlib.util
import json
import pickle
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import ee
import numpy as np
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import common  # noqa: E402

spec = importlib.util.spec_from_file_location("spike", HERE / "01_spike.py")
sp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sp)


def _no_gauge():
    raise RuntimeError("the lake gauge is locked out of this script")


sp.gauge = _no_gauge

OUT, CACHE = sp.OUT, sp.CACHE
LO, HI = 1034.319416, 1144.775032        # lake range of the shadow test, typed from 03_align.py places (no gauge here)
CEILING_FLOOR = 1105.775032              # the spike's rule: everything below this casts nothing
REFERENCE_SUN = "2020-12-18"             # sun position of the summer control's shadow map
STEP_M, REACH = 5, 30
Z_STEP, WIDTHS = 0.25, np.array([5, 10, 15, 20, 30, 40, 60.])
Z = np.arange(LO + 15, HI - 15 + 0.01, Z_STEP)
N_WALLS = 11
DRAWS = np.array([np.bincount(r, minlength=N_WALLS) for r in np.random.default_rng(0).integers(0, N_WALLS, (2000, N_WALLS))], float)


# ---- tested code from WORKPLAN.md, unchanged ------------------------------------------------------------------

def wall_sums(strips, walls, n_walls, weight, Z, slope=True):
    """Per wall and per trial edge (level, ramp width): sums of ramp*ramp and ramp*brightness.
    strips is a list of (brightness, S). Each strip's own brightness and linear trend in S are taken out first."""
    rr, rb = np.zeros((n_walls, len(Z) * len(WIDTHS))), np.zeros((n_walls, len(Z) * len(WIDTHS)))
    for (b, S), w in zip(strips, walls):
        Q = np.linalg.qr(np.vander((S - S.mean()) / 50, 2 if slope else 1))[0]
        R = np.clip((S - Z[:, None, None]) / WIDTHS[None, :, None] + 0.5, 0, 1).reshape(-1, len(S))
        R, b = R - (R @ Q) @ Q.T, b - Q @ (Q.T @ b)
        rr[w] += weight[w] * (R * R).sum(1)
        rb[w] += weight[w] * (R @ b)
    return rr, rb


def edge_level(rr, rb, counts, Z):
    """Least-squares edge for each row of wall counts: level, brightness step, index of the best trial."""
    a, b = counts @ rr, counts @ rb
    gain = np.where(b < 0, b * b / np.maximum(a, 1e-12), 0)    # shaded water must be darker
    i = gain.argmax(1)
    k = np.arange(len(i))
    return Z[i // len(WIDTHS)], b[k, i] / np.maximum(a[k, i], 1e-12), i


# ---- places, shadow map, brightness ------------------------------------------------------------------------------

def load_places():
    return pickle.loads((CACHE / "places.pkl").read_bytes())


def read_csv(name):
    with open(OUT / name) as f:
        return list(csv.DictReader(f))


def masked_terrain(square):
    x0, y1 = square
    dem = sp.fetch(None, "dem_5m", x0 - sp.RAY_M, y1 + sp.RAY_M, sp.SIDE + 2 * sp.RAY_M, 5)[0]
    dem[(dem < 0) | (dem < CEILING_FLOOR)] = -9999
    return dem


def moved_S(S5, dx, dy):
    """S5 as the image sees it: the value at image position X is S(X - shift). Averaged to 10 m, any nan spoils its pixel."""
    S = np.where(S5 < LO - 200, np.nan, S5)
    if dx or dy:
        S = ndimage.shift(S, (-dy / 5, dx / 5), order=1, cval=np.nan)
    h = sp.RAY_M // 10
    n = sp.SIDE // 10
    return S.reshape(S.shape[0] // 2, 2, S.shape[1] // 2, 2).mean((1, 3))[h:h + n, h:h + n]


def square_S(square, when, dx, dy, dem=None):
    """Flat 10 m map of the shadow ceiling of one square, moved by the square's shift."""
    x0, y1 = square
    e, a = sp.sun(when, x0 + sp.SIDE / 2, y1 - sp.SIDE / 2)
    S5 = sp.shadow_ceiling(masked_terrain(square) if dem is None else dem, 5, e, a)
    return moved_S(S5, dx, dy).ravel(), e


def prepare(places, S_of, bright_of, squares, zero=False):
    """Kept strips of one scene: (brightness, S, wall, square). S_of and bright_of give the flat 10 m maps of a square."""
    kept = []
    bins = np.arange(LO, HI + 1, 10)
    for t in places["strips"]:
        if t["square"] not in squares:
            continue
        S = S_of(t["square"])[t["at"]]
        b = bright_of(t["square"])[t["at"]]
        k = np.isfinite(S) & (S >= LO) & (S <= HI)
        S, b = S[k], b[k]
        if len(S) and np.histogram(S, bins)[0].min() >= 3:
            kept.append((b.astype(float), S.astype(float), t["wall"], t["square"]))
    return kept


def fit_scene(kept, s_align, sun_h, slope=True, cap=True):
    """Level, noise and 2000 redrawn levels for one scene."""
    walls = [k[2] for k in kept]
    n_w = np.bincount(walls, minlength=N_WALLS)
    avail = n_w > 0
    weight = np.minimum(1, 5 / np.maximum(n_w, 1)) if cap else np.ones(N_WALLS)
    out = dict(walls=int(avail.sum()), strips=len(kept), level=np.nan, step=np.nan, noise=np.nan, ramp=np.nan,
               draws=np.full(len(DRAWS), np.nan), align_m=np.nan, edge=True)
    if not kept:
        return out
    rr, rb = wall_sums([(k[0], k[1]) for k in kept], walls, N_WALLS, weight, Z, slope)
    lvl, step, i = edge_level(rr, rb, avail[None, :].astype(float), Z)
    cb = DRAWS * avail[None, :]
    ok = (cb > 0).sum(1) >= 3
    Lb = edge_level(rr, rb, cb, Z)[0]
    Lb[~ok] = np.nan
    with np.errstate(invalid="ignore", divide="ignore"):
        noise = np.nanstd(((cb @ rb[:, i[0]]) / (cb @ rr[:, i[0]]))[ok]) if ok.any() else np.nan
    wt = np.array([weight[w] for w in walls])
    v = np.array([wt[[k[3] == q for k in kept]].sum() for q in {k[3] for k in kept}]) / wt.sum()
    out.update(level=float(lvl[0]), step=float(step[0]), noise=float(noise), ramp=float(WIDTHS[i[0] % len(WIDTHS)]),
               draws=Lb, align_m=float(s_align * np.tan(np.radians(sun_h)) * np.sqrt((v ** 2).sum())),
               edge=bool(i[0] // len(WIDTHS) in (0, len(Z) - 1)), i=int(i[0]), rr=rr, rb=rb, avail=avail)
    return out


def usable(f):
    """(usable, reason) by the protocol rule."""
    if f["walls"] < 6:
        return False, f"{f['walls']} walls (need 6)"
    if not f["step"] < 0:
        return False, "step not negative"
    if not -f["step"] >= 5 * f["noise"]:
        return False, f"step {-f['step']:.4f} under 5 x noise {f['noise']:.4f}"
    if f["edge"]:
        return False, "level at the end of the search range"
    return True, ""


def error_bars(fits, s_align):
    """walls_m and sigma_abs for each usable scene: spread of redrawn levels, and spread after removing each draw's mean level."""
    us = [k for k, f in fits.items() if f["usable"]]
    if not us:
        return {}
    L = np.array([fits[k]["draws"] for k in us])
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            mean = np.nanmean(L, 0)
            walls_m = np.nanstd(L - mean, 1)
            abs_m = np.nanstd(L, 1)
    return {k: (float(w), float(a)) for k, w, a in zip(us, walls_m, abs_m)}


# ---- scenes ------------------------------------------------------------------------------------------------------

def b3_flat(scene_id, square):
    x0, y1 = square
    im = ee.Image("COPERNICUS/S2_HARMONIZED/" + scene_id).select("B3").toFloat().divide(10000)
    return sp.fetch(im, "b3_" + scene_id, x0, y1, sp.SIDE, 10)[0].ravel()


def when_of(text):
    return dt.datetime.fromisoformat(text).replace(tzinfo=dt.timezone.utc)


def run(mode):
    common.start()
    P = load_places()
    sc = read_csv("series_scenes.csv")
    times = {r["date"]: r["time_utc"] for r in sc}
    if mode == "summer":
        rows = read_csv("summer_alignment.csv")
        dd, az = [], []
        for r in rows:
            e, a = sp.sun(when_of(r["time_utc"]), float(r["square_x"]) + sp.SIDE / 2, float(r["square_y"]) - sp.SIDE / 2)
            az.append(a)
        v = []
        for r, a in zip(rows, az):
            if r["accepted"] == "True":
                u = np.array([np.sin(np.radians(a)), np.cos(np.radians(a))])
                v.append(((np.array([float(r["dx_a"]) - float(r["dx_b"]), float(r["dy_a"]) - float(r["dy_b"])]) / 2) @ u))
        s_align = float(np.sqrt(np.mean(np.square(v))))
        out_name, loo_name = "summer_levels.csv", None
        S_when = {r["date"]: when_of(times[REFERENCE_SUN]) for r in rows}
        scene_ids = {r["date"]: r["id"] for r in rows}
    else:
        summ = json.loads((OUT / "alignment_summary.json").read_text())
        if not summ["gate"]:
            sys.exit("the alignment gate is false: the winter levels are not run.")
        s_align = summ["s_align_m"]
        rows = read_csv("alignment.csv")
        out_name, loo_name = "levels.csv", "levels_loo.csv"
        S_when = {d: when_of(t) for d, t in times.items()}
        scene_ids = {r["date"]: r["id"] for r in sc}
    seen = {r["date"]: r["seen"] for r in sc}
    dates = sorted({r["date"] for r in rows})
    dem = {}
    fits, kept_all = {}, {}
    for d in dates:
        acc = {(int(r["square_x"]), int(r["square_y"])): (float(r["dx"]), float(r["dy"])) for r in rows
               if r["date"] == d and r["accepted"] == "True"}
        for q in acc:
            dem.setdefault(q, masked_terrain(q))
        variants = {}
        for name, zero in (("", False), ("zero", True)):
            Sm, el = {}, {}
            for q, (dx, dy) in acc.items():
                Sm[q], el[q] = square_S(q, S_when[d], 0 if zero else dx, 0 if zero else dy, dem[q])
            bright = {q: b3_flat(scene_ids[d], q) for q in acc}
            variants[name] = prepare(P, Sm.__getitem__, bright.__getitem__, set(acc))
        sun_h = float(np.mean(list(el.values()))) if el else 0.0
        f = fit_scene(variants[""], s_align, sun_h)
        f["usable"], f["reason"] = usable(f) if variants[""] else (False, "no accepted squares")
        f["no_align"] = fit_scene(variants["zero"], s_align, sun_h)["level"]
        f["no_slope"] = fit_scene(variants[""], s_align, sun_h, slope=False)["level"]
        f["no_cap"] = fit_scene(variants[""], s_align, sun_h, cap=False)["level"]
        f["kept"] = variants[""]
        fits[d] = f
        print(d, f["walls"], "walls", f["strips"], "strips", "usable" if f["usable"] else "not: " + f["reason"], flush=True)
    bars = error_bars(fits, s_align)
    cols = ["date", "seen", "usable", "reason", "walls", "strips", "level_m", "sigma_m", "sigma_abs_m", "walls_m", "align_m",
            "ramp_m", "step", "step_ratio", "level_no_align", "level_no_slope", "level_no_cap"]
    table, loo = [], []
    for d in dates:
        f = fits[d]
        wm, am = bars.get(d, (np.nan, np.nan))
        sig = np.sqrt(wm ** 2 + f["align_m"] ** 2) if d in bars else np.nan
        sabs = am if d in bars else np.nan
        ratio = -f["step"] / f["noise"] if f["noise"] else np.nan
        table.append([d, seen.get(d, False), f["usable"], f["reason"] + ("; ramp 60 m" if f["ramp"] == 60 else ""), f["walls"], f["strips"],
                      f["level"], sig, sabs, wm, f["align_m"], f["ramp"], f["step"], ratio, f["no_align"], f["no_slope"], f["no_cap"]])
        if f["usable"]:
            for w in range(N_WALLS):
                c = f["avail"].astype(float).copy()
                c[w] = 0
                loo.append([d, w, float(edge_level(f["rr"], f["rb"], c[None, :], Z)[0][0])])

    def fmt(v):
        return f"{v:.4f}" if isinstance(v, (float, np.floating)) else v
    with open(OUT / out_name, "w", newline="") as fh:
        csv.writer(fh).writerows([cols] + [[fmt(v) for v in r] for r in table])
    if loo_name:
        with open(OUT / loo_name, "w", newline="") as fh:
            csv.writer(fh).writerows([["date", "wall_left_out", "level_m"]] + [[d, w, f"{v:.4f}"] for d, w, v in loo])
    print(f"{mode}: {len(dates)} scenes, {sum(r[2] for r in table)} usable, s_align_m {s_align:.2f}")


# ---- self-check on made-up data ----------------------------------------------------------------------------------

def check():
    # a made-up S map that rises evenly, moved by (7, -4) and read at the moved position, must give the original S
    n = sp.SIDE // 5 + 2 * sp.RAY_M // 5
    row, col = np.mgrid[0:n, 0:n]
    f = lambda x, y: 1100 + 0.01 * x + 0.01 * y                 # east x, north y, in metres from the corner of the map
    S5 = f(col * 5.0, -row * 5.0)
    dx, dy = 7, -4
    h = sp.RAY_M // 10
    r10, c10 = np.mgrid[0:sp.SIDE // 10, 0:sp.SIDE // 10]
    x, y = (c10 + h) * 10 + 2.5, -((r10 + h) * 10 + 2.5)        # centre of each 10 m pixel, on the 5 m grid of the map
    assert np.abs(moved_S(S5, 0, 0) - f(x, y)).max() < 0.01
    assert np.abs(moved_S(S5, dx, dy) - f(x - dx, y - dy)).max() < 0.5
    assert np.abs(moved_S(S5, -dx, -dy) - f(x + dx, y + dy)).max() < 0.5

    # real strip layout, S from the lidar at one winter sun position, made-up brightness
    P = load_places()
    squares = sorted({t["square"] for t in P["strips"]})
    when = when_of(next(r["time_utc"] for r in read_csv("series_scenes.csv") if r["date"] == REFERENCE_SUN))
    dem = {q: masked_terrain(q) for q in squares}
    S, el = {}, []
    for q in squares:
        S[q], e = square_S(q, when, 0, 0, dem[q])
        el.append(e)
    sun_h = float(np.mean(el))

    def run_fake(truth, seed, step=-0.003):
        rng = np.random.default_rng(seed)
        bright = {}
        for q in squares:
            bright[q] = np.zeros(sp.SIDE * sp.SIDE // 100)
        for t in P["strips"]:
            s = S[t["square"]][t["at"]]
            ramp = np.clip((s - truth) / 22 + 0.5, 0, 1)
            trend = rng.normal(0, 0.002) * (s - np.nanmean(s)) / 50
            bright[t["square"]][t["at"]] = rng.uniform(0.03, 0.08) + trend + step * ramp + rng.normal(0, 0.0012, len(s))
        kept = prepare(P, S.__getitem__, bright.__getitem__, set(squares))
        f = fit_scene(kept, 0.0, sun_h)
        f["usable"], f["reason"] = usable(f) if kept else (False, "none")
        return f
    for truth in (1075.0, 1090.0, 1105.0):
        f = run_fake(truth, 0)
        assert abs(f["level"] - truth) < 1.0, (truth, f["level"])
        print(f"   made-up truth {truth:.0f}: found {f['level']:.2f}, {f['walls']} walls, usable {f['usable']}")
    n_use = sum(run_fake(1090.0, s, step=0.0)["usable"] for s in range(20))
    assert n_use <= 1, n_use
    print(f"04_levels self-check passed: sign of the shift, three truths within 1 m, {n_use} of 20 no-step scenes usable")


if __name__ == "__main__":
    check()
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode in ("summer", "winter"):
        run(mode)
    else:
        print("mode: summer or winter")
