"""Alignment of Sentinel-2 images to the lidar, and the list of places and scenes for the winter series.

The rules are in PROTOCOL.md (the lock 1 text). WORKPLAN.md section 3 holds the method.

    python projects/B_reservoir_shadows/03_align.py places    strips, walls, scene list, cloud per square (no brightness, reads the gauge range only)
    python projects/B_reservoir_shadows/03_align.py summer    alignment of one June image per year (control)
    python projects/B_reservoir_shadows/03_align.py winter    all winter images (needs outputs/cache/LOCK1)
"""
import csv
import datetime as dt
import importlib.util
import json
import pickle
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True

import ee
import numpy as np
from scipy import ndimage
from scipy.cluster.hierarchy import fcluster, linkage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import common  # noqa: E402

spec = importlib.util.spec_from_file_location("spike", HERE / "01_spike.py")
sp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sp)

OUT, CACHE = sp.OUT, sp.CACHE
LO, HI = 1034.319416, 1144.775032        # lake range of the shadow test (gauge 3 scenes -/+ 40 m); typed from the places step
CEILING_FLOOR = 1105.775032              # the spike's rule: everything below this casts nothing
HALO = sp.RAY_M // 5                     # 320 cells of 5 m
SEEN = ["2017-12-09", "2023-01-07", "2024-12-07"]
REFERENCE = "2020-12-18"

STEP_M, REACH = 5, 30                                      # shift search: 5 m steps out to 30 m
Z_STEP, WIDTHS = 0.25, np.array([5, 10, 15, 20, 30, 40, 60.])


# ---- tested code from WORKPLAN.md, unchanged ------------------------------------------------------------------

def illumination(dem, S, elevation, azimuth):
    """Direct sunlight on each 5 m cell from the lidar: 0 in shadow. dem holds nan where there is no ground."""
    gy, gx = np.gradient(dem, 5)
    e, a = np.radians(elevation), np.radians(azimuth)
    c = np.sin(e) - np.cos(e) * (gx * np.sin(a) - gy * np.cos(a))     # row 0 is north, so north slope = -gy
    c = np.clip(c / np.sqrt(1 + gx ** 2 + gy ** 2), 0, None)
    return np.nan_to_num(np.where(S > dem, 0, c))


def moved(a, dx, dy, how, halo):
    """5 m lidar map moved dx m east and dy m north (multiples of 5), averaged to the 10 m image grid."""
    i, j = halo + dy // 5, halo - dx // 5
    n = a.shape[0] - 2 * halo
    return how(a[i:i + n, j:j + n].reshape(n // 2, 2, n // 2, 2), axis=(1, 3))


def correlation(x, y, m):
    x, y = x[m] - x[m].mean(), y[m] - y[m].mean()
    return (x * y).sum() / np.sqrt((x * x).sum() * (y * y).sum())


def shift_grid(img, light, ground, halo, use):
    """Correlation of the image with the lidar sunlight map at every trial shift. Rows: dy. Columns: dx."""
    D = range(-REACH, REACH + 1, STEP_M)
    return np.array([[correlation(img, moved(light, dx, dy, np.mean, halo), moved(ground, dx, dy, np.all, halo) & use)
                      for dx in D] for dy in D])


def peak(G):
    """Sub-step maximum of a correlation grid: dx, dy, correlation, on_edge. Quadratic through the 3 x 3 top."""
    r, c = np.unravel_index(G.argmax(), G.shape)
    edge = r in (0, len(G) - 1) or c in (0, len(G) - 1)
    r, c = min(max(r, 1), len(G) - 2), min(max(c, 1), len(G) - 2)
    y, x = (v.ravel() for v in np.mgrid[-1:2, -1:2])
    k = np.linalg.lstsq(np.c_[np.ones(9), x, y, x * x, x * y, y * y], G[r - 1:r + 2, c - 1:c + 2].ravel(), rcond=None)[0]
    sx, sy = np.linalg.solve([[2 * k[3], k[4]], [k[4], 2 * k[5]]], [-k[1], -k[2]])
    return STEP_M * (c + sx) - REACH, STEP_M * (r + sy) - REACH, G.max(), edge


# ---- places, scenes, cloud -------------------------------------------------------------------------------------

def places():
    common.start()
    level = sp.gauge()                                     # the only use of the gauge: the range of lake levels (protocol rule 4)
    three, _ = sp.scenes(level)
    lo, hi = three[-1]["z"] - sp.MARGIN, three[0]["z"] + sp.MARGIN
    assert abs(lo - LO) < 1e-4 and abs(hi - HI) < 1e-4, (lo, hi)
    found = []
    for q in sp.lake_squares():
        got = sp.strips_in(q, three, level, lo, hi)
        found += got
        print(f"   square {q[0]} E, {q[1]} N: {len(got)} strips", flush=True)
    assert len(found) == 57, len(found)
    xy = np.array([[t["x"], t["y"]] for t in found])
    lab = fcluster(linkage(xy, "single"), 500, "distance")
    assert lab.max() == 11, lab.max()
    order = np.argsort(-np.bincount(lab)[1:], kind="stable")          # wall 0 is the biggest
    wall = np.argsort(order)[lab - 1]
    strips = [dict(square=t["square"], at=t["at"], x=t["x"], y=t["y"], wall=int(w)) for t, w in zip(found, wall)]
    with open(CACHE / "places.pkl", "wb") as f:
        pickle.dump(dict(strips=strips, lo=lo, hi=hi, n_walls=11), f)
    rows = []
    for w in range(11):
        s = [t for t in strips if t["wall"] == w]
        px = sum(len(t["at"]) for t in s)
        sq = sorted({t["square"] for t in s})
        rows.append([w, ";".join(f"{a}_{b}" for a, b in sq), len(s), px,
                     sum(t["x"] * len(t["at"]) for t in s) / px, sum(t["y"] * len(t["at"]) for t in s) / px])
    with open(OUT / "walls.csv", "w", newline="") as f:
        csv.writer(f).writerows([["id", "square", "strips", "pixels", "x", "y"]] + rows)
    print("walls (strips per wall):", [r[2] for r in rows])

    # scene list without the gauge: the spike's filter minus its gauge test
    raw = [r for r in json.loads((CACHE / "scenes.json").read_text()) if r.get("clear") is not None]
    full = max(r["n"] for r in raw)
    best = {}
    for r in raw:
        d = dt.datetime.fromtimestamp(r["t"] / 1000, dt.timezone.utc)
        inside = (d.month, d.day) >= sp.WINDOW[0] or (d.month, d.day) <= sp.WINDOW[1]
        if inside and r["n"] > 0.95 * full and r["clear"] > 0.95:
            r["when"] = d
            if d.date() not in best or r["clear"] > best[d.date()]["clear"]:
                best[d.date()] = r
    scene_list = [best[d] for d in sorted(best)]
    assert len(scene_list) == 43, len(scene_list)
    assert sum(f"{r['when']:%Y-%m-%d}" in SEEN for r in scene_list) == 3

    squares = sorted({t["square"] for t in strips})
    f = CACHE / "clear_land.json"
    got = json.loads(f.read_text()) if f.exists() else {}
    land = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("occurrence").unmask(0).lt(1)
    cs = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED")
    fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Rectangle([x, y - sp.SIDE, x + sp.SIDE, y], sp.CRS, False), {"k": f"{x}_{y}"})
                               for x, y in squares])
    for r in scene_list:
        if r["id"] not in got:
            im = ee.Image("COPERNICUS/S2_HARMONIZED/" + r["id"])
            q = im.linkCollection(cs, ["cs_cdf"]).select("cs_cdf").updateMask(land).gte(0.6)
            res = q.reduceRegions(fc, ee.Reducer.mean(), 100, sp.CRS).getInfo()["features"]
            got[r["id"]] = {g["properties"]["k"]: g["properties"].get("mean") for g in res}
            f.write_text(json.dumps(got))
    rows = []
    for r in scene_list:
        for x, y in squares:
            c = got[r["id"]][f"{x}_{y}"]
            rows.append([f"{r['when']:%Y-%m-%d}", r["id"], f"{r['when']:%Y-%m-%dT%H:%M:%S}", f"{r['when']:%Y-%m-%d}" in SEEN,
                         x, y, "" if c is None else round(c, 4), c is not None and c >= 0.95])
    with open(OUT / "series_scenes.csv", "w", newline="") as f:
        csv.writer(f).writerows([["date", "id", "time_utc", "seen", "square_x", "square_y", "clear_land", "use"]] + rows)
    print(f"57 strips, 11 walls, {len(scene_list)} scenes ({len(SEEN)} seen), {len(rows)} scene-square rows, "
          f"{sum(r[-1] for r in rows)} with use true")


def load_places():
    return pickle.loads((CACHE / "places.pkl").read_bytes())


# ---- alignment ---------------------------------------------------------------------------------------------------

def terrain(square):
    """The spike's 5 m lidar chip: raw with nan holes (for sunlight), and masked (for the shadow ceiling)."""
    x0, y1 = square
    dem = sp.fetch(None, "dem_5m", x0 - sp.RAY_M, y1 + sp.RAY_M, sp.SIDE + 2 * sp.RAY_M, 5)[0]
    hole = dem < 0
    raw = np.where(hole, np.nan, dem).astype("float32")
    masked = dem.copy()
    masked[hole | (dem < CEILING_FLOOR)] = -9999
    return raw, masked


def align_core(img, raw, S5, elevation, azimuth, halo):
    """Shifts of one image from the lidar sunlight pattern: all land, and the two halves of a 1 km checkerboard."""
    light = illumination(raw, S5, elevation, azimuth)
    with np.errstate(invalid="ignore"):
        ground = ndimage.binary_erosion(raw > 1135, iterations=6)
    n = img.shape[0]
    r, c = np.mgrid[0:n, 0:n] // 100
    half = (r + c) % 2 == 0
    out = {}
    for name, use in (("", np.ones((n, n), bool)), ("_a", half), ("_b", ~half)):
        dx, dy, corr, edge = peak(shift_grid(img, light, ground, halo, use))
        out["dx" + name], out["dy" + name] = dx, dy
        if not name:
            out["corr"], out["edge"] = corr, edge
    out["accepted"] = bool(not out["edge"] and out["corr"] >= 0.30
                           and abs(out["dx_a"] - out["dx_b"]) <= 3 and abs(out["dy_a"] - out["dy_b"]) <= 3)
    out["light10"] = moved(light, 0, 0, np.mean, halo)
    out["ground10"] = moved(ground, 0, 0, np.all, halo)
    return out


def align(img, terr, when, square):
    """img: green band on the 10 m grid of the square. terr: terrain(square). when: UTC time of the image."""
    raw, masked = terr
    x0, y1 = square
    e, a = sp.sun(when, x0 + sp.SIDE / 2, y1 - sp.SIDE / 2)
    S5 = sp.shadow_ceiling(masked, 5, e, a)
    out = align_core(img, raw, S5, e, a, HALO)
    out["sun_el"], out["sun_az"] = e, a
    return out


def image_shift(ref, img, use):
    """Shift of img relative to ref (image to image): ref moved by -30..30 m (cubic), best correlation, sub-step peak."""
    D = range(-REACH, REACH + 1, STEP_M)
    G = np.array([[correlation(img, ndimage.shift(ref, (-dy / 10, dx / 10), order=3, mode="nearest"), use)
                   for dx in D] for dy in D])
    return peak(G)


def b3(scene_id, square):
    x0, y1 = square
    im = ee.Image("COPERNICUS/S2_HARMONIZED/" + scene_id).select("B3").toFloat().divide(10000)
    return sp.fetch(im, "b3_" + scene_id, x0, y1, sp.SIDE, 10)[0]


def read_csv(name):
    with open(OUT / name) as f:
        return list(csv.DictReader(f))


def half_m(rows, sun_az):
    """Root mean square over accepted rows of ((A - B) / 2) . u, u the unit vector toward the sun."""
    v = []
    for r, az in zip(rows, sun_az):
        if r["accepted"]:
            u = np.array([np.sin(np.radians(az)), np.cos(np.radians(az))])
            v.append(((np.array([r["dx_a"] - r["dx_b"], r["dy_a"] - r["dy_b"]]) / 2) @ u))
    return float(np.sqrt(np.mean(np.square(v)))) if v else float("nan")


# ---- summer control ----------------------------------------------------------------------------------------------

def summer_images():
    """One image per year, the one nearest 21 June (the earlier if tied)."""
    j = json.loads((CACHE / "summer.json").read_text())
    days = sorted((dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc), i) for i, t in zip(j["id"], j["t"]))
    pick = {}
    for d, i in days:
        gap = abs((d.date() - dt.date(d.year, 6, 21)).days)
        if d.year not in pick or gap < pick[d.year][0]:
            pick[d.year] = (gap, d, i)
    return [(d, i) for _, d, i in (pick[y] for y in sorted(pick))]


def summer():
    common.start()
    P = load_places()
    squares = sorted({t["square"] for t in P["strips"]})
    imgs = summer_images()
    assert len(imgs) == 11, len(imgs)
    terr = {q: terrain(q) for q in squares}
    rows, az, t0 = [], [], time.time()
    for d, i in imgs:
        for q in squares:
            r = align(b3(i, q), terr[q], d, q)
            rows.append([f"{d:%Y-%m-%d}", i, f"{d:%Y-%m-%dT%H:%M:%S}", q[0], q[1]] +
                        [round(float(r[k]), 3) for k in ("dx", "dy", "corr", "dx_a", "dy_a", "dx_b", "dy_b")] + [r["accepted"]])
            az.append(r["sun_az"])
            print(rows[-1], flush=True)
    with open(OUT / "summer_alignment.csv", "w", newline="") as f:
        csv.writer(f).writerows([["date", "id", "time_utc", "square_x", "square_y", "dx", "dy", "corr",
                                  "dx_a", "dy_a", "dx_b", "dy_b", "accepted"]] + rows)
    dd = [dict(dx_a=r[8], dy_a=r[9], dx_b=r[10], dy_b=r[11], accepted=r[12]) for r in rows]
    print(f"summer alignment: {len(rows)} rows, {sum(r[12] for r in rows)} accepted, half_m = {half_m(dd, az):.2f}; "
          f"{(time.time() - t0) / len(rows):.0f} s per image-square")


# ---- winter series (needs LOCK1) ---------------------------------------------------------------------------------

def winter():
    if not (CACHE / "LOCK1").exists():
        sys.exit("outputs/cache/LOCK1 is missing: lock 1 has not been done.")
    common.start()
    sc = read_csv("series_scenes.csv")
    squares = sorted({(int(r["square_x"]), int(r["square_y"])) for r in sc})
    terr = {q: terrain(q) for q in squares}

    def one(r):
        q = (int(r["square_x"]), int(r["square_y"]))
        key = (r["date"], *q)
        when = dt.datetime.fromisoformat(r["time_utc"]).replace(tzinfo=dt.timezone.utc)
        img = b3(r["id"], q)
        a = align(img, terr[q], when, q)
        a["light10"] = a["light10"] > 0.1                 # keep only what the image check needs
        print(key, round(a["dx"], 2), round(a["dy"], 2), round(float(a["corr"]), 3), a["accepted"], flush=True)
        return key, a

    with ThreadPoolExecutor(4) as ex:                     # only for speed: every square is worked out on its own
        res = dict(ex.map(one, [r for r in sc if r["use"] == "True"]))
    ref_id = next(r["id"] for r in sc if r["date"] == REFERENCE)
    rows, u_rows = [], []
    for r in sc:
        q = (int(r["square_x"]), int(r["square_y"]))
        key, rk = (r["date"], *q), (REFERENCE, *q)
        a = res.get(key)
        row = dict(date=r["date"], square_x=q[0], square_y=q[1], use=r["use"] == "True", dx="", dy="", corr="",
                   dx_a="", dy_a="", dx_b="", dy_b="", accepted=False, dx_img="", dy_img="")
        if a:
            row.update({k: round(float(a[k]), 3) for k in ("dx", "dy", "corr", "dx_a", "dy_a", "dx_b", "dy_b")}, accepted=a["accepted"])
            if rk in res and key != rk:
                b = res[rk]
                m = (a["ground10"] & b["ground10"] & a["light10"] & b["light10"])
                m = ndimage.binary_erosion(m, iterations=3)
                dxi, dyi, _, _ = image_shift(b3(ref_id, q), b3(r["id"], q), m)
                row.update(dx_img=round(float(dxi), 3), dy_img=round(float(dyi), 3))
            elif key == rk:
                row.update(dx_img=0.0, dy_img=0.0)
        rows.append(row)
        u_rows.append(np.radians(a["sun_az"]) if a else np.nan)
    cols = ["date", "square_x", "square_y", "use", "dx", "dy", "corr", "dx_a", "dy_a", "dx_b", "dy_b", "accepted", "dx_img", "dy_img"]
    with open(OUT / "alignment.csv", "w", newline="") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        w.writerows(rows)
    az = [np.degrees(x) for x in u_rows]
    acc = [r for r in rows if r["accepted"]]
    h = half_m(rows, az)
    cross = []
    for r, a in zip(rows, az):
        rr_ = next((x for x in rows if x["date"] == REFERENCE and (x["square_x"], x["square_y"]) == (r["square_x"], r["square_y"])), None)
        if r["accepted"] and r["date"] != REFERENCE and rr_ and rr_["accepted"] and r["dx_img"] != "":
            u = np.array([np.sin(np.radians(a)), np.cos(np.radians(a))])
            d = np.array([r["dx"] - rr_["dx"] - r["dx_img"], r["dy"] - rr_["dy"] - r["dy_img"]])
            cross.append(float(d @ u))
    cross_m = float(np.sqrt(np.mean(np.square(cross)))) if cross else float("nan")
    use_rows = [r for r in rows if r["use"]]
    share = len(acc) / len(use_rows)
    summary = dict(half_m=h, cross_m=cross_m, s_align_m=max(h, cross_m / np.sqrt(2)), accepted_share=share,
                   rows=len(rows), rows_use=len(use_rows), accepted=len(acc), cross_rows=len(cross),
                   gate=bool(share >= 0.80 and cross_m <= 2.0))
    (OUT / "alignment_summary.json").write_text(json.dumps(summary, indent=1))
    print(summary)


# ---- self-check on made-up data ----------------------------------------------------------------------------------

def check():
    halo, n5 = 40, 480                                    # small made-up ground: 400 cells of 5 m = 200 pixels of 10 m
    rng = np.random.default_rng(0)
    field = ndimage.gaussian_filter(rng.normal(size=(n5, n5)), 6)
    dem = 1400 + 40 * field / field.std()
    assert dem.min() > 1135

    def scene(terr, e, a, dx, dy):
        light = illumination(terr, sp.shadow_ceiling(terr.astype("float32"), 5, e, a), e, a)
        shifted = ndimage.shift(light, (-dy / 5, dx / 5), order=1, mode="nearest")
        n = n5 - 2 * halo
        img = shifted[halo:halo + n, halo:halo + n].reshape(n // 2, 2, n // 2, 2).mean((1, 3))
        img = img + np.random.default_rng(1).normal(0, 0.01, img.shape)
        return align_core(img, terr.astype("float32"), sp.shadow_ceiling(terr.astype("float32"), 5, e, a), e, a, halo)

    for dx, dy in ((7, -4), (-11, 9)):
        r = scene(dem, 30, 160, dx, dy)
        assert abs(r["dx"] - dx) < 0.5 and abs(r["dy"] - dy) < 0.5, (dx, dy, r["dx"], r["dy"])
    r = scene(np.rot90(dem), 30, 160 - 90, 4, 7)          # same terrain turned a quarter (anticlockwise): (7, -4) becomes (4, 7)
    assert abs(r["dx"] - 4) < 0.5 and abs(r["dy"] - 7) < 0.5, (r["dx"], r["dy"])
    ref = ndimage.gaussian_filter(rng.normal(size=(200, 200)), 3)
    ref /= ref.std()
    img = ndimage.shift(ref, (4 / 10, 7 / 10), order=3, mode="nearest")      # content moved 7 m east, 4 m south
    m = ndimage.binary_erosion(np.ones((200, 200), bool), iterations=10)
    dx, dy, _, _ = image_shift(ref, img, m)
    assert abs(dx - 7) < 0.5 and abs(dy + 4) < 0.5, (dx, dy)
    print("03_align self-check passed: shifts of (7,-4), (-11,9) and the turned case come back within 0.5 m; image to image too")


if __name__ == "__main__":
    check()
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    {"places": places, "summer": summer, "winter": winter}.get(mode, lambda: print("mode: places, summer or winter"))()
