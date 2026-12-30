"""HA12: does the heat of a blast furnace go away when documents say it stopped for 90 days or more?

Rules: PROTOCOL.md, the HA12 line. A window is called idle if 10% or fewer of its clear images show heat in the furnace outline,
the limit fixed for HA1. The same is asked of the same calendar days in other years, when no stop is known (matched windows).

    python projects/A_heat_ladder/07_long_stops.py             self-check, windows, what the sample can show. No image.
    python projects/A_heat_ladder/07_long_stops.py gary        the new image code against the published Gary Works images
    python projects/A_heat_ladder/07_long_stops.py fetch NAME  one plant, needs outputs/cache/LOCK12
    python projects/A_heat_ladder/07_long_stops.py score       once, after every plant is in
"""
import csv
import datetime as dt
import importlib.util
import io
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import shapely
import shapely.geometry as sg

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
STOPS, SITES = HERE / "long_stops" / "stops.csv", ROOT / "sites" / "bf"
OUT, CACHE = HERE / "long_stops", HERE / "outputs" / "cache" / "long_stops"
LOCK = HERE / "outputs" / "cache" / "LOCK12"
FIRST, LAST = dt.date(2017, 1, 1), dt.date(2023, 12, 31)
MIN_DAYS, MAX_DAYS, MIN_CLEAR, IDLE_PCT, LAND_M, PIT_M = 90, 180, 5, 10, 3000, 100
MIN_STOPS, MIN_PLANTS = 20, 12
# Two places read as one, where it is not proven which of them is the furnace and documents say the other one was not working.
TOGETHER = {("GreatLakes", "B2"): ("A1", "B2"), ("Kokura", "2"): ("unknown_A", "unknown_B"), ("Kure", "2"): ("unknown_A", "unknown_B")}
S2, L8 = ("B12", "B11", "B8A"), ("B7", "B6", "B5")


def load(name):
    spec = importlib.util.spec_from_file_location(name[:-3], HERE / name)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


g1 = load("01_gary_check.py")


# ---------- windows ----------

def day(s):
    return dt.date.fromisoformat(s) if s else None


def shifted(d, year):
    """The same calendar day in another year (29 February becomes 28 February)."""
    return d.replace(year=year, day=28) if (d.month, d.day) == (2, 29) else d.replace(year=year)


def windows(rows):
    """One stop window per scored stop, and its matched windows: same furnace and calendar days, other years of 2017 to 2023,
    touching no day on which any listed stop may have been under way."""
    out = []
    for i, r in enumerate(x for x in rows if x["use"] == "score"):
        a = day(r["start_last"]) + dt.timedelta(1)
        b = min(a + dt.timedelta(MAX_DAYS - 1), (day(r["end_first"]) or dt.date.max) - dt.timedelta(1), LAST)
        n = (b - a).days + 1
        if n < MIN_DAYS:
            continue
        out.append(dict(stop=i, plant=r["plant"], furnace=r["furnace"], kind="stop", start=a, end=b))
        busy = [(day(x["start_first"]), day(x["end_last"]) or dt.date.max) for x in rows if (x["plant"], x["furnace"]) == (r["plant"], r["furnace"])]
        for y in range(FIRST.year, LAST.year + 1):
            s = shifted(a, y)
            e = s + dt.timedelta(n - 1)
            if y != a.year and s >= FIRST and e <= LAST and not any(s <= q and e >= p for p, q in busy):
                out.append(dict(stop=i, plant=r["plant"], furnace=r["furnace"], kind="matched", start=s, end=e))
    return out


def read_stops():
    with open(STOPS, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        d = [day(r[k]) or dt.date.max for k in ("start_first", "start_last", "end_first", "end_last")]
        assert d[0] <= d[1] and d[2] <= d[3] and d[0] <= d[3], r
    return rows


def units(w):
    return TOGETHER.get((w["plant"], w["furnace"]), (w["furnace"],))


def located(win):
    """Windows whose furnace has an outline under its own number. The others are left out and counted."""
    own = {p: outlines(p)[0] if (SITES / f"{p}.geojson").exists() else {} for p in {w["plant"] for w in win}}
    return [w for w in win if all(u in own[w["plant"]] for u in units(w))]


# ---------- score ----------

def called_idle(clear, hot):
    """None if there are too few clear images. Integers, no rounding."""
    return None if clear < MIN_CLEAR else hot * 100 <= clear * IDLE_PCT


def score(win, seed=0, redraws=2000):
    """win: windows with plant, stop, kind, clear, hot. Three marks and the minimum size."""
    stops = {}
    for w in win:
        c = called_idle(w["clear"], w["hot"])
        if c is not None:
            stops.setdefault((w["plant"], w["stop"]), dict(stop=[], matched=[]))[w["kind"]].append(c)
    rows = [(p, s["stop"][0], float(np.mean(s["matched"]))) for (p, _), s in stops.items() if s["stop"] and s["matched"]]
    if not rows:
        return dict(stops=0, plants=0, verdict="not decided")
    plants = sorted({r[0] for r in rows})
    found, called = np.mean([r[1] for r in rows]), np.mean([r[2] for r in rows])
    f, m, n = (np.array([sum(v(r) for r in rows if r[0] == p) for p in plants], float) for v in (lambda r: r[1], lambda r: r[2], lambda r: 1))
    k = np.random.default_rng(seed).integers(0, len(plants), (redraws, len(plants)))
    gap = (f[k].sum(1) - m[k].sum(1)) / n[k].sum(1)
    lo, hi = np.percentile(gap, [2.5, 97.5])
    ok = [found >= 0.70, called <= 0.30, lo > 0.20]
    enough = len(rows) >= MIN_STOPS and len(plants) >= MIN_PLANTS
    return dict(stops=len(rows), plants=len(plants), found=float(found), called=float(called), gap=float(found - called), low=float(lo), high=float(hi),
                marks=[bool(x) for x in ok], verdict="not decided" if not enough else "pass" if all(ok) else "fail")


# ---------- images ----------

def outlines(name):
    """{unit: outline, own slag pits added}, outlines of other hot places, EPSG code.
    A pit belongs to a furnace within PIT_M of it if every other furnace is at least twice as far. Other pits are nobody's."""
    d = json.loads((SITES / f"{name}.geojson").read_text(encoding="utf-8"))
    f = [(q["properties"]["kind"], str(q["properties"]["unit"]), sg.shape(q["geometry"])) for q in d["features"]]
    is_pit = lambda k, u: (k == "pit" or "pit" in u.lower()) and "unclear" not in u.lower()      # owner unclear: nobody's
    pit = [g for k, u, g in f if k != "furnace" and is_pit(k, u)]
    rest = [g for k, u, g in f if k != "furnace" and not is_pit(k, u)]
    alone = {u: g for k, u, g in f if k == "furnace"}
    own = dict(alone)
    for g in pit:
        (near, u), (second, _) = (sorted((g.distance(a), n) for n, a in alone.items()) + [(1e9, "")])[:2]
        if near <= PIT_M and second >= 2 * near and second > near:
            own[u] = own[u].union(g)
        else:
            rest.append(g)
    return own, rest, int(d["crs_epsg"])


def listing(own, others, epsg, start, end):
    """Every image of start to end with the share of land around the plant that is clear, and its own pixel grid."""
    import ee
    crs = f"EPSG:{epsg}"
    c = shapely.union_all(list(own.values())).centroid
    region = ee.Geometry.Rectangle([c.x - LAND_M, c.y - LAND_M, c.x + LAND_M, c.y + LAND_M], crs, False)
    hot = ee.FeatureCollection([ee.Feature(ee.Geometry.Rectangle(list(g.bounds), crs, False).buffer(g1.EXCLUDE_M, 10)) for g in [*own.values(), *others]])
    land = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("occurrence").unmask(0).lt(1).And(ee.Image(0).paint(hot, 1).Not())
    core = ee.Geometry.Rectangle(list(shapely.union_all(list(own.values())).bounds), crs, False)
    cs = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED")

    def share(clear):                                 # over all land: ground the image does not cover counts as not clear
        return clear.unmask(0).updateMask(land).reduceRegion(ee.Reducer.mean(), region, 100, maxPixels=1e9).values().get(0)

    def s2(im):
        return ee.Feature(None, {"id": ee.String("COPERNICUS/S2_HARMONIZED/").cat(im.id()), "t": im.date().millis(), "sensor": "S2",
                                 "clear": share(im.linkCollection(cs, ["cs_cdf"]).select("cs_cdf").gte(0.6)), "crs": im.select("B12").projection().crs(),
                                 **{f"g{i}": ee.Number(im.get("SOLAR_IRRADIANCE_" + b)).divide(10000) for i, b in enumerate(S2)}, "o0": 0, "o1": 0, "o2": 0, "x": 0, "y": 0})

    def l89(im):
        qa = im.select("QA_PIXEL")
        return ee.Feature(None, {"id": ee.String("LANDSAT/").cat(im.getString("SPACECRAFT_ID").replace("LANDSAT_", "LC0")).cat("/C02/T1/").cat(im.id()),
                                 "t": im.date().millis(), "sensor": "L8", "clear": share(qa.bitwiseAnd(31).eq(0)), "crs": im.select("B7").projection().crs(),
                                 "grid": im.select("B7").projection().transform(),
                                 **{f"g{i}": im.get("RADIANCE_MULT_BAND_" + b[1:]) for i, b in enumerate(L8)}, **{f"o{i}": im.get("RADIANCE_ADD_BAND_" + b[1:]) for i, b in enumerate(L8)}})

    d = (str(start), str(end + dt.timedelta(1)))
    a = ee.ImageCollection("COPERNICUS/S2_HARMONIZED").filterBounds(core).filterDate(*d).map(s2)
    b = ee.ImageCollection("LANDSAT/LC08/C02/T1").merge(ee.ImageCollection("LANDSAT/LC09/C02/T1")).filterBounds(core).filterDate(*d).map(l89)
    out = [x["properties"] for q in (a, b) for x in q.getInfo()["features"]]
    for r in out:
        r["id"] = re.sub(r"/[12]_(LC0)", r"/\1", r["id"])      # merging the two Landsat lists put a number in front
        if "grid" in r:                               # upper left corner of the Landsat grid, from the projection text
            r["x"], r["y"] = (float(re.search(rf'"elt_{i}_2",\s*([-0-9.Ee]+)', r["grid"])[1]) for i in (0, 1))
    return out


def best_per_day(rows):
    """One clear image a day: 80% of the land clear, Sentinel-2 before Landsat, then the clearest."""
    best = {}
    for r in rows:
        r["date"] = dt.datetime.fromtimestamp(r["t"] / 1000, dt.timezone.utc).date()
        if r.get("clear") is not None and r["clear"] >= g1.CLEAR_SHARE:
            key = (r["sensor"] == "S2", r["clear"])
            if r["date"] not in best or key > best[r["date"]][0]:
                best[r["date"]] = (key, r)
    return {d: r for d, (_, r) in best.items()}


def read_image(r, own, others, epsg):
    """Pixels, hot pixels and strongest index of each outline in one image, on the image's own grid. None if a part is missing."""
    import ee
    import rasterio
    from pyproj import Transformer
    cell = 20 if r["sensor"] == "S2" else 30
    to = Transformer.from_crs(epsg, r["crs"], always_xy=True)
    x0, y0, x1, y1 = shapely.union_all(list(own.values())).buffer(60).bounds
    cx, cy = to.transform([x0, x0, x1, x1], [y0, y1, y0, y1])
    c0, c1 = int((min(cx) - r["x"]) // cell), int((max(cx) - r["x"]) // cell) + 1
    r0, r1 = int((r["y"] - max(cy)) // cell), int((r["y"] - min(cy)) // cell) + 1
    left, top = r["x"] + c0 * cell, r["y"] - r0 * cell
    im = ee.Image(r["id"]).select(list(S2 if r["sensor"] == "S2" else L8)).unmask(0).toFloat()
    raw = ee.data.computePixels({"expression": im, "fileFormat": "GEO_TIFF", "grid": {
        "dimensions": {"width": c1 - c0, "height": r1 - r0}, "crsCode": r["crs"],
        "affineTransform": {"scaleX": cell, "shearX": 0, "translateX": left, "shearY": 0, "scaleY": -cell, "translateY": top}}})
    with rasterio.open(io.BytesIO(raw)) as src:
        a = src.read()
    q, p = np.meshgrid(np.arange(c1 - c0) + 0.5, np.arange(r1 - r0) + 0.5)
    x, y = Transformer.from_crs(r["crs"], epsg, always_xy=True).transform(left + q * cell, top - p * cell)
    ia, ib = g1.indices(*g1.radiance(a, [r[f"g{i}"] for i in range(3)], [r[f"o{i}"] for i in range(3)]))
    lab = g1.assign(x, y, own, others)
    got = {u: g1.outline_stats(lab, ia, ib, u) for u in own}
    if any(got[u]["pixels"] < 0.95 * (lab == u).sum() or not got[u]["pixels"] for u in own):
        return None
    return [dict(date=str(r["date"]), sensor=r["sensor"], image=r["id"].split("/")[-1], clear=round(r["clear"], 3), furnace=u,
                 pixels=s["pixels"], hot_pixels=s["hot_pixels"], top=round(s["max_index"], 4), hot=int(s["hot"])) for u, s in got.items()]


def spans(win):
    """Windows of one plant joined into separate stretches of days."""
    out = []
    for a, b in sorted((w["start"], w["end"]) for w in win):
        if out and a <= out[-1][1] + dt.timedelta(1):
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def images_of(own, others, epsg, stretches):
    with ThreadPoolExecutor(6) as ex:
        rows = [r for part in ex.map(lambda s: listing(own, others, epsg, *s), stretches) for r in part]
        best = best_per_day(rows)
        got = list(ex.map(lambda d: read_image(best[d], own, others, epsg), sorted(best)))
    return len(rows), [x for g in got if g for x in g], sum(g is None for g in got)


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def fetch(name):
    if not LOCK.exists():
        sys.exit(f"REFUSED: {LOCK} does not exist. The rules are not locked, so no image is opened.")
    f = CACHE / f"{name}.csv"
    if f.exists():
        return print(name, "is already in")
    import common
    common.start()
    own, others, epsg = outlines(name)
    n, rows, bad = images_of(own, others, epsg, spans([w for w in located(windows(read_stops())) if w["plant"] == name]))
    write(f, rows)
    print(f"{name}: {n} images listed, {len(rows) // len(own)} clear and read, {bad} without full cover")   # no result is printed here


def gary():
    """The published Gary images, read again with this file's own listing and pixel code. Both must agree image by image."""
    import geopandas as gpd
    import common
    common.start()
    old = {(r["outline"], r["scene_id"].split("/")[-1]): r for r in csv.DictReader(open(HERE / "outputs" / "gary_scenes.csv")) if not r["outline"].startswith("roof")}
    lay = {k: gpd.read_file(ROOT / "sites" / "gary_outlines.gpkg", layer=k).to_crs(26916) for k in ("furnaces", "other_hot")}
    own = {str(r.unit).strip().lstrip("No. "): r.geometry for r in lay["furnaces"].itertuples()}
    _, rows, _ = images_of(own, list(lay["other_hot"].geometry), 26916, [(dt.date(2020, 1, 1), dt.date(2020, 6, 30))])
    both = [(r, old[r["furnace"], r["image"]]) for r in rows if (r["furnace"], r["image"]) in old]
    same = sum(r["pixels"] == int(o["pixels"]) and r["hot_pixels"] == int(o["hot_pixels"]) for r, o in both)
    print(f"Gary, January to June 2020: {len(both)} outline-images in both, {same} with the same pixel and hot-pixel counts")


def tally(win, rows):
    for w in win:
        days = {}
        for r in rows[w["plant"]]:
            if r["furnace"] in units(w) and w["start"] <= dt.date.fromisoformat(r["date"]) <= w["end"]:
                days[r["date"]] = max(days.get(r["date"], 0), int(r["hot"]))
        w.update(clear=len(days), hot=sum(days.values()))
    return win


def real():
    win = located(windows(read_stops()))
    plants = sorted({w["plant"] for w in win})
    rows = {p: list(csv.DictReader(open(CACHE / f"{p}.csv", encoding="utf-8"))) for p in plants}
    own = {p: outlines(p)[0] for p in plants}
    res = dict(HA12=score(tally(win, rows)))
    # any furnace of the plant hot: what one gets without telling furnaces apart
    whole = {p: [dict(r, furnace="all") for r in rows[p]] for p in plants}
    res["whole plant instead of furnace"] = score(tally([dict(w, furnace="all") for w in win], whole))
    # other furnaces of the same plant in the same stop window, with no listed stop there: they should not be called idle
    busy = [(r["plant"], r["furnace"], day(r["start_first"]), day(r["end_last"]) or dt.date.max) for r in read_stops()]
    near = [dict(w, furnace=u) for w in win if w["kind"] == "stop" for u in own[w["plant"]] if u != w["furnace"] and not any(p == w["plant"] and u in g for (p, _), g in TOGETHER.items())
            and not any((p, f) == (w["plant"], u) and w["start"] <= b and w["end"] >= a for p, f, a, b in busy)]
    c = [called_idle(w["clear"], w["hot"]) for w in tally(near, rows)]
    c = [x for x in c if x is not None]
    res["neighbour furnaces in the stop windows"] = dict(windows=len(c), called_idle=float(np.mean(c)) if c else None)
    for title, keep in (("restarted later", lambda s: s["end_first"]), ("never restarted", lambda s: not s["end_first"])):
        ids = {i for i, s in enumerate(x for x in read_stops() if x["use"] == "score") if keep(s)}
        res[title] = score([w for w in win if w["stop"] in ids])
    write(OUT / "windows.csv", [dict(w, idle=called_idle(w["clear"], w["hot"])) for w in win + near])
    (OUT / "result.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


# ---------- made-up data ----------

def made_up(win, rng, usable=1.0, wrong=0.1, per_year=45, hidden=0.3, real_stops=True):
    """Hits and clear counts for the real windows. Hit rate of a running furnace 15% to 75%, moving from window to window."""
    plants = sorted({w["plant"] for w in win})
    keep = {p for p in plants if rng.random() < usable}
    rate = {(w["plant"], w["furnace"]): rng.uniform(0.15, 0.75) for w in win}
    bad = {w["stop"] for w in win if rng.random() < wrong and w["kind"] == "stop"}
    out = []
    for w in (w for w in win if w["plant"] in keep):
        days = (w["end"] - w["start"]).days + 1
        n = rng.poisson(per_year * days / 365)
        h = rate[w["plant"], w["furnace"]]
        p = rng.beta(8 * h, 8 * (1 - h))
        if w["kind"] == "stop" and real_stops and w["stop"] not in bad:
            p = 0.02
        elif rng.random() < hidden * days / 365:          # a stop of 20 to 70 days nobody wrote about
            p *= 1 - rng.uniform(20, 70) / days
        out.append(dict(w, clear=n, hot=rng.binomial(n, p)))
    return out


def simulate(win, runs=300):
    print(f"\nMade-up furnaces, real windows, {runs} runs a row:")
    for title, kw in (("base case", {}), ("half as many clear images", dict(per_year=22)), ("1 date in 4 wrong", dict(wrong=0.25)),
                      ("1 plant in 7 too cloudy", dict(usable=0.86)), ("no real stops", dict(real_stops=False))):
        r = [score(made_up(win, np.random.default_rng(s), **kw), redraws=400) for s in range(runs)]
        ok = [x for x in r if x["verdict"] != "not decided"]
        med = lambda k: np.median([x[k] for x in r if x["stops"]])
        print(f"  {title:26s} stops {med('stops'):3.0f}  found {med('found'):4.0%}  called idle {med('called'):4.0%}  gap {med('low'):4.0%} to {med('high'):4.0%}"
              f"  enough data {len(ok) / runs:4.0%}  pass {sum(x['verdict'] == 'pass' for x in r) / runs:4.0%}")


def check():
    assert called_idle(4, 0) is None and called_idle(5, 0) and not called_idle(5, 1) and called_idle(10, 1) and not called_idle(19, 2)
    row = lambda *a, use="score": dict(zip(("plant", "furnace", "start_first", "start_last", "end_first", "end_last"), a), use=use, note="")
    w = windows([row("P", "1", "2020-03-01", "2020-03-31", "2020-08-01", "2020-08-10"), row("P", "1", "2018-05-01", "2018-05-01", "2018-05-20", "2018-06-01", use="block")])
    assert (w[0]["start"], w[0]["end"]) == (dt.date(2020, 4, 1), dt.date(2020, 7, 31))
    assert [x["start"].year for x in w[1:]] == [2017, 2019, 2021, 2022, 2023]          # 2018 is blocked
    w = windows([row("P", "1", "2021-09-01", "2021-09-30", "", "")])
    assert (w[0]["end"] - w[0]["start"]).days == 179 and [x["start"].year for x in w[1:]] == [2017, 2018, 2019, 2020]   # none after a closure
    assert not windows([row("P", "1", "2020-03-01", "2020-03-31", "2020-06-01", "2020-06-10")])                          # 61 days
    make = lambda stop, matched, n=24: [dict(plant=str(i // 2), stop=i, kind=k, clear=20, hot=h) for i in range(n) for k, h in (("stop", stop), ("matched", matched))]
    assert score(make(0, 12))["verdict"] == "pass"
    assert score(make(0, 0))["verdict"] == "fail" and score(make(12, 12))["verdict"] == "fail"      # always idle, never idle
    assert score(make(0, 12, 19))["verdict"] == "not decided"
    d = lambda sensor, clear: dict(t=1.6e12, sensor=sensor, clear=clear)
    assert list(best_per_day([d("L8", 0.99), d("S2", 0.85), d("S2", 0.9), d("S2", 0.7)]).values())[0]["clear"] == 0.9
    print("self-check passed")


if __name__ == "__main__":
    check()
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "gary":
        gary()
    elif mode == "fetch":
        fetch(sys.argv[2])
    elif mode == "score":
        real()
    else:
        win = windows(read_stops())
        s = [w for w in win if w["kind"] == "stop"]
        print(len(s), "stops of 90 days or more at", len({w["plant"] for w in s}), "plants;", len(win) - len(s), "matched windows;",
              "stops without one:", [f"{w['plant']} {w['furnace']}" for w in s if not any(x["stop"] == w["stop"] and x["kind"] == "matched" for x in win)])
        for w in s:
            print(f"  {w['plant']:14s}{w['furnace']:5s}{w['start']} to {w['end']}  matched {sum(x['stop'] == w['stop'] for x in win) - 1}{'' if located([w]) else '  LEFT OUT, not located'}")
        win = located(win)
        print(len({w["stop"] for w in win}), "stops at", len({w["plant"] for w in win}), "plants have a located furnace")
        simulate(win)
