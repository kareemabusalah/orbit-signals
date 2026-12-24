"""Positive control HA1: does short-wave infrared show Gary Works blast furnaces Nos. 6 and 8 idle and running?

The rules are in PROTOCOL.md (HA1 and the LOCK 3 text). They are fixed before any short-wave infrared
image of Gary Works is opened. This script refuses to run without outputs/cache/LOCK3.

How it works. A hot pixel is one where either index of Marchese et al. (2019), computed on radiance, is
above zero: (L2.2 - L1.6) / (L2.2 + L1.6) or (L1.6 - L0.8) / (L1.6 + L0.8). A scene is hot if one or
more pixels inside a furnace outline (grown by 20 m) are hot. The share of clear scenes that are hot is
compared across three windows: before, idle, after.

A self-check on made-up chips runs first. Downloads are cached in outputs/cache.

    python projects/A_heat_ladder/01_gary_check.py
"""
import csv
import datetime as dt
import io
import json
import math
import sys

sys.dont_write_bytecode = True
from pathlib import Path

import numpy as np
import shapely
from pyproj import Transformer
from shapely.geometry import Polygon

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
OUT = HERE / "outputs"
CACHE = OUT / "cache"
LOCK3 = CACHE / "LOCK3"
WINDOWS = HERE / "gary_windows.csv"
OUTLINES = ROOT / "sites" / "gary_outlines.gpkg"

CRS = "EPSG:26916"                               # outlines are drawn in this frame
BOX = [-87.38, 41.59, -87.28, 41.63]             # lon/lat rectangle where cloud over land is checked
S2_TILE, S2_ORBIT, L8_PATHS, L8_ROW = "16TDM", 126, [22, 23], 31
S2_BANDS, L8_BANDS = ["B12", "B11", "B8A"], ["B7", "B6", "B5"]       # 2.2, 1.6, 0.8 micrometres
GROW_M, EXCLUDE_M, CLEAR_SHARE, MIN_CLEAR = 20, 300, 0.80, 5
FURNACES = ["4", "6", "8", "14"]
N_SHUFFLE = 10000
TO_CRS = Transformer.from_crs("EPSG:4326", CRS, always_xy=True)


# ---------- pure functions (tested on made-up chips) ----------

def radiance(dn, gain, offset):
    """Radiance chips (L2.2, L1.6, L0.8) from raw values. L = dn * gain + offset per band; dn of 0 is no data.
    Sentinel-2: gain = SOLAR_IRRADIANCE_Bxx / 10000 (reflectance times irradiance). Landsat: RADIANCE_MULT / ADD."""
    return tuple(np.where(d > 0, d * g + o, np.nan) for d, g, o in zip(dn, gain, offset))


def indices(l22, l16, l08):
    """Marchese et al. (2019) eqs 1 and 2 on radiance. nan where undefined; nan is never hot."""
    with np.errstate(invalid="ignore", divide="ignore"):
        return (l22 - l16) / (l22 + l16), (l16 - l08) / (l16 + l08)


def assign(x, y, furnaces, others):
    """Name of the outline each pixel centre belongs to (or None).
    A centre counts if it is inside the outline grown by GROW_M. Where grown outlines overlap, the nearer original
    outline wins. A pixel nearer to an `others` outline than to any furnace outline is left out."""
    pts = shapely.points(x.ravel(), y.ravel())
    names = list(furnaces)
    d = np.array([shapely.distance(furnaces[n], pts) for n in names])
    near = d.min(0)
    keep = near <= GROW_M
    if others:
        keep &= ~(np.min([shapely.distance(g, pts) for g in others], axis=0) < near)
    lab = np.array(names + [None], dtype=object)[np.where(keep, d.argmin(0), len(names))]
    return lab.reshape(x.shape)


def outline_stats(label, ix_a, ix_b, name):
    """Pixels, hot pixels and strongest index inside one outline."""
    m = (label == name) & np.isfinite(ix_a) & np.isfinite(ix_b)
    hot = m & ((ix_a > 0) | (ix_b > 0))
    top = np.maximum(ix_a[m], ix_b[m]).max() if m.any() else float("nan")
    return dict(pixels=int(m.sum()), hot_pixels=int(hot.sum()), max_index=float(top), hot=bool(hot.any()))


def score_furnace(t):
    """t = {window: (clear scenes, hot scenes)}. Idle share <= 10%, before and after >= 50%. Integers, no rounding."""
    if min(n for n, _ in t.values()) < MIN_CLEAR:
        return "not scored"
    ok = t["idle"][1] * 10 <= t["idle"][0] and all(t[w][1] * 2 >= t[w][0] for w in ("before", "after"))
    return "pass" if ok else "fail"


def ha1(a, b):
    """Pass only if both pass. A fail anywhere fails it. Otherwise (a window with under 5 scenes) not decided."""
    if "fail" in (a, b):
        return "fail"
    return "pass" if a == b == "pass" else "not decided"


def drop(label, hot):
    """Mean of before and after hot share, minus idle hot share. label 0 before, 1 idle, 2 after."""
    s = [hot[label == k].mean() for k in range(3)]
    return (s[0] + s[2]) / 2 - s[1]


def shuffle_share(label, hot, n=N_SHUFFLE, seed=0):
    """Share of label shuffles whose drop is at least the real drop."""
    label, hot = np.asarray(label), np.asarray(hot, float)
    if len(set(label)) < 3:
        return float("nan")
    rng = np.random.default_rng(seed)
    real = drop(label, hot)
    perm = label[rng.random((n, len(label))).argsort(1)]
    s = [(hot * (perm == k)).sum(1) / (perm == k).sum(1) for k in range(3)]
    return float(np.mean((s[0] + s[2]) / 2 - s[1] >= real - 1e-12))


def window_of(day, rows):
    """Window name of a date for one furnace, or None (days between windows count for neither)."""
    for r in rows:
        if r["start"] <= day <= r["end"]:
            return r["window"]


# ---------- Earth Engine (runs only after LOCK3) ----------

def poly_ee(g):
    import ee
    return ee.Geometry.Polygon([list(g.exterior.coords)], CRS, False)


def land_region(furnaces, others):
    import ee
    box = ee.Geometry.Rectangle(BOX, "EPSG:4326", False)
    drop_ = ee.FeatureCollection([ee.Feature(poly_ee(g).buffer(EXCLUDE_M)) for g in [*furnaces.values(), *others]]).union(1).geometry()
    land = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("occurrence").unmask(0).lt(1)
    return box.difference(drop_, 1), land, box


def list_scenes(start, end, furnaces, others):
    """Clear scenes (80% or more of the surrounding land clear) with what is needed to make radiance. One per date, Sentinel-2 first."""
    import ee
    f = CACHE / f"scenes_{start}_{end}.json"
    if not f.exists():
        region, land, box = land_region(furnaces, others)
        dates = (str(start), str(end + dt.timedelta(1)))
        cs = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED")

        def share(clear):                                  # mean over ALL land: ground the image does not cover counts as not clear
            return clear.unmask(0).updateMask(land).reduceRegion(ee.Reducer.mean(), region, 100, maxPixels=1e9).values().get(0)

        def s2(im):
            c = share(im.linkCollection(cs, ["cs_cdf"]).select("cs_cdf").gte(0.6))
            return ee.Feature(None, {"id": im.id(), "t": im.date().millis(), "sensor": "S2", "clear": c,
                                     **{b: im.get("SOLAR_IRRADIANCE_" + b) for b in S2_BANDS}})

        def l8(im):
            qa = im.select("QA_PIXEL")                     # bits 1 to 4 zero; bit 0 (fill) is also required zero: ponytail note in report
            c = share(qa.bitwiseAnd(30).eq(0).And(qa.bitwiseAnd(1).eq(0)))
            return ee.Feature(None, {"id": im.id(), "t": im.date().millis(), "sensor": "L8", "clear": c,
                                     **{f"{k}{b[1:]}": im.get(f"RADIANCE_{k.upper()}_BAND_{b[1:]}") for b in L8_BANDS for k in ("mult", "add")}})

        a = (ee.ImageCollection("COPERNICUS/S2_HARMONIZED").filterBounds(box).filterDate(*dates)
             .filter(ee.Filter.eq("SENSING_ORBIT_NUMBER", S2_ORBIT)).filter(ee.Filter.eq("MGRS_TILE", S2_TILE)))
        b = (ee.ImageCollection("LANDSAT/LC08/C02/T1").filterBounds(box).filterDate(*dates)
             .filter(ee.Filter.inList("WRS_PATH", L8_PATHS)).filter(ee.Filter.eq("WRS_ROW", L8_ROW)))
        got = [x["properties"] for c in (a.map(s2), b.map(l8)) for x in c.getInfo()["features"]]
        f.write_text(json.dumps(got))
    best = {}
    for r in json.loads(f.read_text()):
        if r["clear"] is None or r["clear"] < CLEAR_SHARE:
            continue
        d = dt.datetime.fromtimestamp(r["t"] / 1000, dt.timezone.utc).date()
        r["date"] = d
        if d not in best or (r["sensor"] == "S2" and best[d]["sensor"] != "S2"):
            best[d] = r
    return best


def image_of(scene):
    import ee
    if scene["sensor"] == "S2":
        return ee.Image("COPERNICUS/S2_HARMONIZED/" + scene["id"]), S2_BANDS
    return ee.Image("LANDSAT/LC08/C02/T1/" + scene["id"]), L8_BANDS


def gain_offset(scene):
    if scene["sensor"] == "S2":
        return [scene[b] / 10000 for b in S2_BANDS], [0, 0, 0]
    return [scene[f"mult{b[1:]}"] for b in L8_BANDS], [scene[f"add{b[1:]}"] for b in L8_BANDS]


def chip(scene, name, geoms, what="dn"):
    """Pixels covering geoms (EPSG:26916) on the image's OWN grid, no resampling. Returns (bands, rows, cols), x, y in EPSG:26916, grid.
    what 'dn': the three raw bands. what 'clear': the cloud flag at the same grid (exploratory)."""
    import ee
    import rasterio
    im, bands = image_of(scene)
    p = im.select(bands[0]).projection().getInfo()
    sx, _, tx, _, sy, ty = p["transform"]
    back = Transformer.from_crs(CRS, p["crs"], always_xy=True)
    x0, y0, x1, y1 = shapely.union_all(geoms).buffer(GROW_M * 3).bounds
    cx, cy = zip(*[back.transform(a, b) for a, b in ((x0, y0), (x0, y1), (x1, y0), (x1, y1))])
    c0, c1 = math.floor((min(cx) - tx) / sx), math.ceil((max(cx) - tx) / sx)
    r0, r1 = math.floor((max(cy) - ty) / sy), math.ceil((min(cy) - ty) / sy)
    f = CACHE / f"{what}_{scene['id'].replace('/', '_')}_{name}.npz"
    if not f.exists():
        if what == "dn":
            expr = im.select(bands).toFloat()
        elif scene["sensor"] == "S2":
            cs = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED")
            expr = im.linkCollection(cs, ["cs_cdf"]).select("cs_cdf").gte(0.6).toFloat()
        else:
            qa = im.select("QA_PIXEL")
            expr = qa.bitwiseAnd(31).eq(0).toFloat()
        grid = {"dimensions": {"width": c1 - c0, "height": r1 - r0}, "crsCode": p["crs"],
                "affineTransform": {"scaleX": sx, "shearX": 0, "translateX": tx + c0 * sx, "shearY": 0, "scaleY": sy, "translateY": ty + r0 * sy}}
        raw = ee.data.computePixels({"expression": expr, "fileFormat": "GEO_TIFF", "grid": grid})
        with rasterio.open(io.BytesIO(raw)) as src:
            np.savez_compressed(f, a=src.read())
    a = np.load(f)["a"]
    cols, rows = np.meshgrid(np.arange(c0, c1) + 0.5, np.arange(r0, r1) + 0.5)
    x, y = Transformer.from_crs(p["crs"], CRS, always_xy=True).transform(tx + cols * sx, ty + rows * sy)
    return a, x, y, (p["crs"], tx + c0 * sx, ty + r0 * sy, sx, sy)


def run_scene(scene, plant, others, roofs):
    """Rows for one scene: one per furnace outline and one per roof."""
    g, o = gain_offset(scene)
    base = dict(date=str(scene["date"]), sensor=scene["sensor"], scene_id=scene["id"], clear_share=scene["clear"])
    rows, keep = [], {}
    a, x, y, grid = chip(scene, "plant", [*plant.values(), *others])
    ia, ib = indices(*radiance(a, g, o))
    lab = assign(x, y, plant, others)
    cl = chip(scene, "plant", [*plant.values(), *others], "clear")[0][0]
    for n in plant:
        s = outline_stats(lab, ia, ib, n)
        m = lab == n
        rows.append(dict(base, outline=n, furnace_clear=float(cl[m].mean()) if m.any() else float("nan"), **s))
    keep["plant"] = (a, x, y, grid, lab, ia, ib)
    for n, geom in roofs.items():
        a, x, y, _ = chip(scene, n, [geom])
        ia, ib = indices(*radiance(a, g, o))
        rows.append(dict(base, outline=n, furnace_clear=float("nan"), **outline_stats(assign(x, y, {n: geom}, []), ia, ib, n)))
    return rows, keep


def verify(scene, keep, plant):
    """No. 14's hot-pixel count here against an Earth Engine reduceRegion count on the same grid and the same pixels."""
    import ee
    a, x, y, (crs, tx, ty, sx, sy), lab, ia, ib = keep["plant"]
    m = (lab == "14") & np.isfinite(ia) & np.isfinite(ib)
    mine = int((m & ((ia > 0) | (ib > 0))).sum())
    im, bands = image_of(scene)
    g, o = gain_offset(scene)
    L = [im.select(b).toFloat().multiply(gg).add(oo) for b, gg, oo in zip(bands, g, o)]
    ee_a, ee_b = L[0].subtract(L[1]).divide(L[0].add(L[1])), L[1].subtract(L[2]).divide(L[1].add(L[2]))
    hot = ee_a.gt(0).Or(ee_b.gt(0)).updateMask(im.select(bands[0]).gt(0))
    pts = [[tx + (j + 0.5) * sx, ty + (i + 0.5) * sy] for i, j in zip(*np.nonzero(m))]    # tx, ty: the chip's own corner
    theirs = hot.reduceRegion(ee.Reducer.sum(), ee.Geometry.MultiPoint(pts, crs), crs=crs, crsTransform=[sx, 0, tx, 0, sy, ty], maxPixels=1e9).values().get(0).getInfo()
    return dict(scene=scene["id"], mine=mine, earth_engine=int(theirs or 0), equal=mine == int(theirs or 0))


# ---------- the run ----------

def read_inputs():
    import geopandas as gpd
    win = {}
    with open(WINDOWS) as fh:
        for r in csv.DictReader(fh):
            win.setdefault(r["furnace"].strip().lstrip("No. "), []).append(
                dict(window=r["window"], start=dt.date.fromisoformat(r["start"]), end=dt.date.fromisoformat(r["end"])))
    lay = {k: gpd.read_file(OUTLINES, layer=k).to_crs(CRS) for k in ("furnaces", "other_hot", "roofs")}
    plant = {str(r.unit).strip().lstrip("No. "): r.geometry for r in lay["furnaces"].itertuples()}
    assert sorted(plant, key=int) == sorted(FURNACES, key=int), plant.keys()
    roofs = {f"roof_{i}": r.geometry for i, r in enumerate(lay["roofs"].itertuples())}
    assert len(roofs) == 10, len(roofs)
    return win, plant, list(lay["other_hot"].geometry), roofs


def tally(rows, win, furnace, keep=lambda r: True):
    """{window: (clear scenes, hot scenes)} for one outline using one furnace's windows."""
    t = {w: [0, 0] for w in ("before", "idle", "after")}
    for r in rows:
        w = window_of(dt.date.fromisoformat(r["date"]), win[furnace]) if keep(r) else None
        if w:
            t[w][0] += 1
            t[w][1] += r["hot"]
    return {w: tuple(v) for w, v in t.items()}


def main():
    check()
    if not LOCK3.exists():
        sys.exit(f"REFUSED: {LOCK3} does not exist. The rules are not locked, so no image of Gary Works is opened.")
    import common
    common.start()
    CACHE.mkdir(parents=True, exist_ok=True)
    win, plant, others, roofs = read_inputs()
    lo, hi = min(w["start"] for v in win.values() for w in v), max(w["end"] for v in win.values() for w in v)
    scenes = list_scenes(lo, hi, plant, others)
    days = {d: window_of(d, win[f]) for d in scenes for f in ("6", "8")}
    print("clear scenes per window (before the images are read):")
    for f in ("6", "8"):
        for w in ("before", "idle", "after"):
            n = sum(window_of(d, win[f]) == w for d in scenes)
            print(f"   No. {f} {w:6s}: {n} clear scenes" + (f", at most {n // 10} hot scene(s) allowed in idle" if w == "idle" else "")
                  + ("   (under 5: not scored)" if n < MIN_CLEAR else ""))

    rows, ver = [], None
    for d in sorted(scenes):
        r, keep = run_scene(scenes[d], plant, others, roofs)
        rows += r
        if ver is None and scenes[d]["sensor"] == "S2":
            ver = verify(scenes[d], keep, plant)
            print("check against Earth Engine reduceRegion:", ver)
    cols = ["outline", "date", "sensor", "scene_id", "clear_share", "pixels", "hot_pixels", "max_index", "hot", "furnace_clear"]
    OUT.mkdir(exist_ok=True)
    with open(OUT / "gary_scenes.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        w.writerows({c: r[c] for c in cols} for r in rows)

    def by(name, f, **kw):
        return tally([r for r in rows if r["outline"] == name], win, f, **kw)

    res = dict(verification=ver, furnaces={}, controls={}, exploratory={})
    for f in ("6", "8"):
        t = by(f, f)
        res["furnaces"][f] = dict(windows=t, share={w: (h / n if n else None) for w, (n, h) in t.items()}, result=score_furnace(t))
    res["HA1"] = ha1(res["furnaces"]["6"]["result"], res["furnaces"]["8"]["result"])

    for f in ("6", "8"):                                    # controls, in No. 6's and No. 8's windows
        res["controls"][f"No.14 in No.{f} windows"] = by("14", f)
        res["controls"][f"No.4 in No.{f} windows"] = by("4", f)
    roof = [r for r in rows if r["outline"].startswith("roof_")]
    res["controls"]["roof_hot_share"] = float(np.mean([r["hot"] for r in roof])) if roof else None
    for f in ("6", "8"):
        mine = [r for r in rows if r["outline"] == f and window_of(dt.date.fromisoformat(r["date"]), win[f])]
        lab = [("before", "idle", "after").index(window_of(dt.date.fromisoformat(r["date"]), win[f])) for r in mine]
        res["controls"][f"shuffle_share_No.{f}"] = shuffle_share(lab, [r["hot"] for r in mine])

    for f in ("6", "8"):                                    # exploratory
        res["exploratory"][f"S2_only_No.{f}"] = score_furnace(by(f, f, keep=lambda r: r["sensor"] == "S2"))
        idle_start = next(w["start"] for w in win[f] if w["window"] == "idle")
        res["exploratory"][f"first7_left_out_No.{f}"] = score_furnace(
            by(f, f, keep=lambda r: not idle_start <= dt.date.fromisoformat(r["date"]) < idle_start + dt.timedelta(7)))
        cl = {w: [r["furnace_clear"] for r in rows if r["outline"] == f and window_of(dt.date.fromisoformat(r["date"]), win[f]) == w
                  and np.isfinite(r["furnace_clear"])] for w in ("before", "idle", "after")}
        res["exploratory"][f"furnace_clear_No.{f}"] = {w: (float(np.mean(v)) if v else None) for w, v in cl.items()}
    (OUT / "gary_result.json").write_text(json.dumps(res, indent=1, default=str))
    for f in ("6", "8"):
        print(f"No. {f}: {res['furnaces'][f]['windows']} -> {res['furnaces'][f]['result']}")
    print("HA1:", res["HA1"].upper())


# ---------- self-check on made-up chips ----------

def check():
    """Made-up chips where the answer is known. Irradiance values are typical of Sentinel-2 bands B12, B11, B8A."""
    E = np.array([87.75, 247.55, 953.93])
    gain, off = list(E / 10000), [0, 0, 0]
    n = 40                                                # 20 m pixels, 800 m square, centres at 10, 30, ...
    x, y = np.meshgrid(np.arange(n) * 20 + 10.0, np.arange(n) * 20 + 10.0)

    def chip_of(refl):                                    # refl: reflectance per band, scalar or chip -> raw values
        return [np.full((n, n), 1.0) * r * 10000 for r in refl]

    def hot_of(dn):
        return (lambda i: (i[0] > 0) | (i[1] > 0))(indices(*radiance(dn, gain, off)))

    # a plain sunlit roof (reflectance dips toward 2.2 um) and flashing metal (equal reflectance in all bands) are not hot
    assert not hot_of(chip_of([0.22, 0.26, 0.28])).any()
    assert not hot_of(chip_of([0.60, 0.60, 0.60])).any()
    # heat in one pixel makes exactly that pixel hot, in either index
    dn = chip_of([0.22, 0.26, 0.28])
    dn[0][5, 7] += 6000                                   # heat at 2.2 um only (first index)
    h = hot_of(dn)
    assert h.sum() == 1 and h[5, 7]
    dn = chip_of([0.22, 0.26, 0.28])
    dn[1][9, 9] += 10000                                  # heat at 1.6 um above the 0.8 um radiance (second index)
    h = hot_of(dn)
    assert h.sum() == 1 and h[9, 9]
    assert np.isnan(indices(*radiance([np.zeros(1)] * 3, gain, off))[0]).all()      # no data is never hot
    # Landsat conversion: DN * mult + add
    assert np.allclose(radiance([np.array([1000.0])] * 3, [0.01] * 3, [-1.0] * 3), 9.0)

    # outline 400 to 440 m east, 400 to 440 m north; pixels 10 m outside count, 30 m outside do not
    sq = Polygon([(400, 400), (440, 400), (440, 440), (400, 440)])
    lab = assign(x, y, {"a": sq}, [])
    assert lab[(x == 450) & (y == 410)][0] == "a"         # 10 m east of the edge
    assert lab[(x == 470) & (y == 410)][0] is None        # 30 m east of the edge
    dn = chip_of([0.22, 0.26, 0.28])
    dn[0][np.nonzero((x == 470) & (y == 410))] += 6000
    ia, ib = indices(*radiance(dn, gain, off))
    s = outline_stats(lab, ia, ib, "a")
    assert s["hot_pixels"] == 0 and not s["hot"] and s["pixels"] > 0
    dn[0][np.nonzero((x == 450) & (y == 410))] += 6000
    s = outline_stats(lab, *indices(*radiance(dn, gain, off)), "a")
    assert s["hot_pixels"] == 1 and s["hot"]
    # overlapping grown outlines: the nearer original outline wins; a nearer other_hot outline takes the pixel away
    sq2 = Polygon([(460, 400), (500, 400), (500, 440), (460, 440)])
    lab = assign(x, y, {"a": sq, "b": sq2}, [])
    assert lab[(x == 450) & (y == 410)][0] == "a" and lab[(x == 470) & (y == 410)][0] == "b"
    pit = Polygon([(445, 400), (455, 400), (455, 440), (445, 440)])
    lab = assign(x, y, {"a": sq}, [pit])
    assert lab[(x == 450) & (y == 410)][0] is None and lab[(x == 430) & (y == 410)][0] == "a"

    # scoring: pass, fail, not scored
    assert score_furnace({"before": (8, 6), "idle": (6, 0), "after": (7, 4)}) == "pass"
    assert score_furnace({"before": (8, 6), "idle": (6, 1), "after": (7, 4)}) == "fail"      # 1 of 6 is over 10%
    assert score_furnace({"before": (8, 3), "idle": (6, 0), "after": (7, 4)}) == "fail"      # 3 of 8 is under 50%
    assert score_furnace({"before": (8, 6), "idle": (4, 0), "after": (7, 4)}) == "not scored"
    assert score_furnace({"before": (10, 5), "idle": (10, 1), "after": (6, 3)}) == "pass"    # exactly 50% and 10%
    assert ha1("pass", "pass") == "pass" and ha1("pass", "fail") == "fail"
    assert ha1("not scored", "fail") == "fail" and ha1("not scored", "pass") == "not decided"
    # shuffled dates: a perfect pattern is rarely matched by chance, a flat pattern always is
    lab = [0] * 6 + [1] * 6 + [2] * 6
    assert shuffle_share(lab, [1] * 6 + [0] * 6 + [1] * 6) < 0.01
    assert shuffle_share(lab, [1, 0] * 9) > 0.5
    d = dt.date
    rows = [dict(window="before", start=d(2020, 1, 1), end=d(2020, 3, 31)), dict(window="idle", start=d(2020, 5, 1), end=d(2020, 6, 30))]
    assert window_of(d(2020, 4, 15), rows) is None and window_of(d(2020, 5, 1), rows) == "idle"
    print("self-check passed: roofs and flashing metal are cold, one hot pixel is one pixel, outlines grow 20 m, scoring is right")


if __name__ == "__main__":
    main()
