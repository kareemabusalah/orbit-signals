"""Shadow test: can the shadow a canyon wall casts on Lake Powell be read in free Sentinel-2 images?

The rules are in PROTOCOL.md ("The shadow test"). They were fixed before any test image was opened.

How it works. Every water pixel p has a "shadow ceiling" S(p): the height of the shadow plane above
it, found by walking from p toward the sun over the terrain and taking the highest value of terrain
height minus distance x tan(sun elevation). If the lake surface is below S(p), p is in shadow; if it
is above, p is sunlit. So the edge of the shadow on the water sits where S(p) equals the lake level,
and finding that edge in the image gives the level.

A self-check on made-up data runs first. Downloads are cached in outputs/cache.

    python projects/B_reservoir_shadows/01_spike.py terrain    picks the places, opens no test image
    python projects/B_reservoir_shadows/01_spike.py            runs the test
"""
import csv
import datetime as dt
import io
import json
import math
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ee
import numpy as np
import pvlib
import rasterio
from pyproj import Transformer
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import common  # noqa: E402

OUT = HERE / "outputs"
CACHE = OUT / "cache"
CACHE.mkdir(parents=True, exist_ok=True)

CRS, TILE, ORBIT = "EPSG:32612", "12SVG", 84
X_WEST, Y_NORTH, SIDE = 409760, 4200200, 10000    # 10 km squares that fill the image tile
MIN_LAKE_KM2 = 2
CLEAR_BOX = [465000, 4092000, 485000, 4107000]    # Padre Bay: where cloud over land is checked
BANDS = ["B2", "B3", "B4", "B8", "B11"]
WINDOW = ((12, 5), (1, 8))
FT = 0.3048
RAY_M = 1600                     # longest shadow followed
MARGIN = 40                      # metres of S kept beyond the highest and lowest lake level
GUARD, ZONE = 5, 35              # shaded zone S - z in (5, 35) m, sunlit zone in (-35, -5) m
WIDTH, SPACING, N_STRIPS = 100, 300, 10
TO_LONLAT = Transformer.from_crs(CRS, "EPSG:4326", always_xy=True)


def gauge():
    """Daily Lake Powell level in metres, US Bureau of Reclamation."""
    f = CACHE / "powell_gauge.csv"
    if not f.exists():
        urllib.request.urlretrieve("https://www.usbr.gov/uc/water/hydrodata/reservoir_data/919/csv/49.csv", f)
    with open(f) as fh:
        return {dt.date.fromisoformat(r["datetime"][:10]): float(r["pool elevation"]) * FT
                for r in csv.DictReader(fh) if r["pool elevation"]}


def fetch(image, name, x0, y1, size, scale):
    """Earth Engine image over a square as an array (bands, rows, cols), cached as GeoTIFF."""
    f = CACHE / f"{name}_{x0}_{y1}.tif"
    if not f.exists():
        n = size // scale
        step = n if scale == 10 else 500                  # small tiles for lidar: Earth Engine limits each request
        corners = [(r, c) for r in range(0, n, step) for c in range(0, n, step)]

        def one(rc):
            r, c = rc
            h, w = min(step, n - r), min(step, n - c)
            grid = {"dimensions": {"width": w, "height": h}, "crsCode": CRS,
                    "affineTransform": {"scaleX": scale, "shearX": 0, "translateX": x0 + c * scale,
                                        "shearY": 0, "scaleY": -scale, "translateY": y1 - r * scale}}
            raw = ee.data.computePixels({"expression": image, "fileFormat": "GEO_TIFF", "grid": grid})
            with rasterio.open(io.BytesIO(raw)) as src:
                return src.read()

        with ThreadPoolExecutor(12) as ex:
            parts = list(ex.map(one, corners))
        a = np.zeros((parts[0].shape[0], n, n), "float32")
        for (r, c), p in zip(corners, parts):
            a[:, r:r + p.shape[1], c:c + p.shape[2]] = p
        with rasterio.open(f, "w", driver="GTiff", height=n, width=n, count=len(a), dtype="float32", crs=CRS,
                           transform=rasterio.transform.from_origin(x0, y1, scale, scale), compress="deflate") as d:
            d.write(a)
    with rasterio.open(f) as src:
        return src.read()


def sun(when, x, y):
    """Apparent sun elevation and grid azimuth in degrees."""
    lon, lat = TO_LONLAT.transform(x, y)
    p = pvlib.solarposition.get_solarposition(when, lat, lon, altitude=1100).iloc[0]
    return float(p.apparent_elevation), float(p.azimuth) - (lon + 111) * math.sin(math.radians(lat))


def shadow_ceiling(dem, cell, elevation, azimuth):
    """S(p) for every cell: max over the ray toward the sun of terrain minus distance x tan(elevation)."""
    ux, uy, t = math.sin(math.radians(azimuth)), math.cos(math.radians(azimuth)), math.tan(math.radians(elevation))
    best = np.full(dem.shape, -np.inf, "float32")
    rows, cols = dem.shape
    for step in range(1, int(RAY_M / cell) + 1):
        s = step * cell
        dc, dr = round(s * ux / cell), round(-s * uy / cell)      # where the terrain sits, relative to p
        r0, r1, c0, c1 = max(0, -dr), min(rows, rows - dr), max(0, -dc), min(cols, cols - dc)
        if r1 <= r0 or c1 <= c0:                          # walked off the map
            break
        view = best[r0:r1, c0:c1]
        np.maximum(view, dem[r0 + dr:r1 + dr, c0 + dc:c1 + dc] - np.float32(s * t), out=view)
    return best


def scenes(level):
    """The clear winter scenes at the highest, most central and lowest lake level."""
    f = CACHE / "scenes.json"
    if not f.exists():
        land = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("occurrence").unmask(0).lt(1)
        box = ee.Geometry.Rectangle(CLEAR_BOX, CRS, False)
        col = (ee.ImageCollection("COPERNICUS/S2_HARMONIZED").filterBounds(box)
               .filter(ee.Filter.eq("SENSING_ORBIT_NUMBER", ORBIT)).filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
               .filter(ee.Filter.Or(ee.Filter.dayOfYear(335, 367), ee.Filter.dayOfYear(1, 12))))
        cs = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED")

        def clear(im):                                    # share of clear LAND: the mask can flag shaded water
            q = im.linkCollection(cs, ["cs_cdf"]).select("cs_cdf").updateMask(land)
            v = q.gte(0.6).reduceRegion(ee.Reducer.mean(), box, 100, maxPixels=1e9).get("cs_cdf")
            n = q.reduceRegion(ee.Reducer.count(), box, 100, maxPixels=1e9).get("cs_cdf")
            return ee.Feature(None, {"id": im.id(), "t": im.date().millis(), "tile": im.get("MGRS_TILE"), "clear": v, "n": n})

        f.write_text(json.dumps([x["properties"] for x in col.map(clear).getInfo()["features"]]))
    rows = [r for r in json.loads(f.read_text()) if r.get("clear") is not None]
    full = max(r["n"] for r in rows)
    best = {}
    for r in rows:                                        # one tile per date, the one that covers the box
        d = dt.datetime.fromtimestamp(r["t"] / 1000, dt.timezone.utc)
        inside = (d.month, d.day) >= WINDOW[0] or (d.month, d.day) <= WINDOW[1]
        if inside and r["n"] > 0.95 * full and r["clear"] > 0.95 and d.date() in level:
            r.update(when=d, z=level[d.date()])
            if d.date() not in best or r["clear"] > best[d.date()]["clear"]:
                best[d.date()] = r
    ok = sorted(best.values(), key=lambda r: r["z"])
    low, high = ok[0], ok[-1]
    mid = min(ok[1:-1], key=lambda r: abs(r["z"] - (low["z"] + high["z"]) / 2))
    return [high, mid, low], len(ok)


def summer_scene(level, z):
    """The clear June to mid-July scene whose lake level is closest to z. No shadow reaches the test zones then."""
    f = CACHE / "summer.json"
    if not f.exists():
        x, y = (CLEAR_BOX[0] + CLEAR_BOX[2]) / 2, (CLEAR_BOX[1] + CLEAR_BOX[3]) / 2
        col = (ee.ImageCollection("COPERNICUS/S2_HARMONIZED").filterBounds(ee.Geometry.Point(TO_LONLAT.transform(x, y)))
               .filter(ee.Filter.eq("SENSING_ORBIT_NUMBER", ORBIT)).filter(ee.Filter.eq("MGRS_TILE", TILE))
               .filter(ee.Filter.dayOfYear(152, 197)).filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 2)))
        f.write_text(json.dumps({"id": col.aggregate_array("system:index").getInfo(), "t": col.aggregate_array("system:time_start").getInfo()}))
    j = json.loads(f.read_text())
    days = [(i, dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc)) for i, t in zip(j["id"], j["t"])]
    i, d = min((x for x in days if x[1].date() in level), key=lambda x: abs(level[x[1].date()] - z))
    return {"id": i, "when": d, "z": level[d.date()]}


def lake_squares():
    """North-west corners of the 10 km squares of the tile that hold enough permanent lake."""
    f = CACHE / "squares.json"
    if not f.exists():
        lake = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("occurrence").gte(95).multiply(ee.Image.pixelArea()).unmask(0)
        fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Rectangle([x, y - SIDE, x + SIDE, y], CRS, False), {"x": x, "y": y})
                                   for x in range(X_WEST, X_WEST + 10 * SIDE, SIDE) for y in range(Y_NORTH, Y_NORTH - 11 * SIDE, -SIDE)])
        got = lake.reduceRegions(fc, ee.Reducer.sum(), 60).getInfo()["features"]
        f.write_text(json.dumps([(g["properties"]["x"], g["properties"]["y"], g["properties"]["sum"] / 1e6) for g in got]))
    return [(x, y) for x, y, km2 in json.loads(f.read_text()) if km2 >= MIN_LAKE_KM2]


def strips_in(square, three, level, lo, hi):
    """Qualifying strips in one square, from terrain and the water mask alone. Opens no test image."""
    x0, y1 = square
    n, halo = SIDE // 10, RAY_M // 10
    inner = (slice(halo, halo + n), slice(halo, halo + n))

    def to10(a, how):
        return how(a.reshape(n + 2 * halo, 2, n + 2 * halo, 2), axis=(1, 3))[inner]

    lidar = (ee.ImageCollection("USGS/3DEP/1m").select("elevation").mosaic().setDefaultProjection(CRS, None, 1).toFloat()
             .reduceResolution(ee.Reducer.mean(), maxPixels=100).reproject(CRS, None, 5).unmask(-9999))
    dem = fetch(lidar, "dem_5m", x0 - RAY_M, y1 + RAY_M, SIDE + 2 * RAY_M, 5)[0]
    hole = dem < 0
    low = (dem < three[0]["z"] + 1) & ~hole               # lake surface and drawdown zone: casts nothing
    dem[low | hole] = -9999

    # Water near the lowest level on record is water in every test image too. Shaded rock can pass a
    # water index, so the long-term water map and the lidar must agree, and shores are trimmed by 20 m.
    d0 = min((d for d in level if d.year >= 2016), key=lambda d: level[d])
    near = (ee.ImageCollection("COPERNICUS/S2_HARMONIZED").filter(ee.Filter.eq("MGRS_TILE", TILE))
            .filterDate((d0 - dt.timedelta(20)).isoformat(), (d0 + dt.timedelta(20)).isoformat())
            .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 5)).select(BANDS).median().toFloat().divide(10000))
    im = fetch(near, f"lowwater_{d0}", x0, y1, SIDE, 10)
    occurrence = fetch(ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("occurrence").unmask(0).toFloat(), "occurrence", x0, y1, SIDE, 10)[0]
    with np.errstate(invalid="ignore", divide="ignore"):
        wet = (im[1] - im[4]) / (im[1] + im[4]) > 0.2
    water = ndimage.binary_erosion(wet & (occurrence >= 95) & to10(low, np.all), iterations=2)

    S = []
    for r in three:
        e, a = sun(r["when"], x0 + SIDE / 2, y1 - SIDE / 2)
        S.append(to10(shadow_ceiling(dem, 5, e, a), np.mean))
        if hole.any():                                    # a cliff could be missing where the ray crosses a hole
            water &= to10(shadow_ceiling(np.where(hole, 1e6, -9999).astype("float32"), 5, e, a), np.max) < 0

    a = math.radians(a)
    yy, xx = np.mgrid[0:n, 0:n] * 10.0
    strip = np.floor((xx * math.cos(a) + yy * math.sin(a)) / WIDTH).astype(int)      # position along the wall
    lab, _ = ndimage.label(water & (S[0] > lo - 15) & (S[0] < hi + 15))
    key = lab.astype(np.int64) * 100000 + strip
    at = np.flatnonzero(lab)
    at = at[np.argsort(key.flat[at], kind="stable")]
    bins = np.arange(lo, hi + 1, 10)
    found = []
    for i in np.split(at, np.flatnonzero(np.diff(key.flat[at])) + 1):
        # water at every height from lo to hi, in every scene, with no gaps
        if len(i) >= 60 and min(np.histogram(s.flat[i], bins)[0].min() for s in S) >= 3:
            y, x = np.unravel_index(i, lab.shape)
            found.append(dict(square=square, at=i, S=[s.flat[i] for s in S], x=x0 + x.mean() * 10, y=y1 - y.mean() * 10))
    return found


def choose_strips(three, level):
    lo, hi = three[-1]["z"] - MARGIN, three[0]["z"] + MARGIN
    squares = lake_squares()
    found = []
    for q in squares:
        got = strips_in(q, three, level, lo, hi)
        found += got
        print(f"   square {q[0]} E, {q[1]} N: {len(got)} strips", flush=True)
    found.sort(key=lambda t: -len(t["at"]))
    chosen = []
    for t in found:
        if len(chosen) < N_STRIPS and all(math.hypot(t["x"] - u["x"], t["y"] - u["y"]) >= SPACING for u in chosen):
            chosen.append(t)
    print(f"{len(squares)} squares with lake; {len(found)} strips qualify on terrain and water alone; {len(chosen)} used:")
    for t in chosen:
        lon, lat = TO_LONLAT.transform(t["x"], t["y"])
        print(f"   {len(t['at']) / 100:.1f} ha at {lat:.4f}, {lon:.4f}")
    return chosen, len(found), lo, hi


def brightness(scene, strips):
    """Per strip: array (band, pixel) of top-of-atmosphere reflectance."""
    im = ee.Image("COPERNICUS/S2_HARMONIZED/" + scene["id"]).select(BANDS).toFloat().divide(10000)
    maps = {q: fetch(im, scene["id"], *q, SIDE, 10).reshape(len(BANDS), -1) for q in {t["square"] for t in strips}}
    return [maps[t["square"]][:, t["at"]] for t in strips]


def contrast(values, offsets):
    """Sunlit minus shaded brightness per strip, its noise after averaging, and the same test inside sunlit water."""
    real, fake = [], []
    half = (GUARD + ZONE) / 2
    for b, d in zip(values, offsets):
        zone = [b[(d > p) & (d < q)] for p, q in ((GUARD, ZONE), (-ZONE, -GUARD), (-half, -GUARD), (-ZONE, -half))]
        if min(map(len, zone)) >= 5:
            dark, lit, near, far = (z.mean() for z in zone)
            real.append(lit - dark)
            fake.append(far - near)

    def summary(d):
        noise = np.std(d, ddof=1) / math.sqrt(len(d))
        return dict(difference=float(np.mean(d)), noise=float(noise), ratio=float(np.mean(d) / noise), n=len(d))
    return summary(real), summary(fake)


def profile(b, S, edges):
    """Mean brightness in bins of S, and the pixel count."""
    i = np.digitize(S, edges) - 1
    ok = (i >= 0) & (i < len(edges) - 1)
    n = np.bincount(i[ok], minlength=len(edges) - 1)
    return np.bincount(i[ok], b[ok], len(edges) - 1) / np.where(n, n, np.nan), n


def fit_edge(b, n, mid):
    """Least-squares ramp from sunlit to shaded. Searches the whole range and knows nothing of the gauge."""
    ok = n > 0
    best = None
    for z in np.arange(mid[ok].min() + 10, mid[ok].max() - 10, 0.25):
        for w in (2, 5, 10, 15, 20, 25):
            x = np.clip((mid[ok] - z) / w + 0.5, 0, 1)
            A = np.c_[np.ones_like(x), x]
            c, *_ = np.linalg.lstsq(A * np.sqrt(n[ok])[:, None], b[ok] * np.sqrt(n[ok]), rcond=None)
            e = float((n[ok] * (b[ok] - A @ c) ** 2).sum())
            if c[1] < 0 and (best is None or e < best["error"]):      # shaded water must be darker
                best = dict(error=e, z=float(z), ramp=float(w), step=float(c[1]))
    return best


def check():
    """Made-up walls and a made-up lake, where the answer is known."""
    dem = np.full((200, 200), -9999, "float32")
    dem[150:155] = 300                                    # wall running east-west, sun due south
    S = shadow_ceiling(dem, 5, 30, 180)
    assert abs(S[110, 100] - (300 - 40 * 5 * math.tan(math.radians(30)))) < 0.01
    assert S[180, 100] < 0                                # the sunny side is never shaded
    assert np.allclose(shadow_ceiling(dem.T, 5, 30, 90).T, S)   # same wall turned, sun due east
    rng = np.random.default_rng(0)
    for truth in (120.0, 150.0):                          # shaded water 0.004 darker, noise 0.002 per pixel
        b = 0.05 - 0.004 * (S > truth) + rng.normal(0, 0.002, S.shape)
        edges = np.arange(90, 191, 2.0)
        keep = (S > 90) & (S < 190)
        found = fit_edge(*profile(b[keep], S[keep], edges), (edges[:-1] + edges[1:]) / 2)["z"]
        assert abs(found - truth) < 3, (found, truth)
    print("self-check passed: shadow direction, length and edge finding are right on made-up data")


def main():
    check()
    common.start()
    level = gauge()
    three, n_clear = scenes(level)
    print(f"{n_clear} clear winter scenes. The three the rule picks:")
    for r in three:
        print(f"   {r['when']:%Y-%m-%d %H:%M}  gauge {r['z']:.2f} m ({r['z'] / FT:.1f} ft)  clear land {r['clear']:.0%}")
    strips, n_found, lo, hi = choose_strips(three, level)
    if "terrain" in sys.argv:
        return
    if len(strips) < 5:
        print("RESULT: fewer than 5 strips. The test cannot be scored.")
        return

    edges = np.arange(lo, hi + 1, 2.0)
    mid = (edges[:-1] + edges[1:]) / 2
    s = []
    for i, r in enumerate(three):
        b = brightness(r, strips)
        row = {"date": f"{r['when']:%Y-%m-%d}", "gauge_m": r["z"], "contrast": {}, "inside_sunlit": {}}
        for k, name in enumerate(BANDS[:4]):
            row["contrast"][name], row["inside_sunlit"][name] = contrast([x[k] for x in b], [t["S"][i] - r["z"] for t in strips])
        green, S = [], []
        for x, t in zip(b, strips):                       # remove each strip's own brightness level
            keep = (t["S"][i] > lo) & (t["S"][i] < hi)
            green.append(x[1][keep] - np.median(x[1][keep]))
            S.append(t["S"][i][keep])
        p, n = profile(np.concatenate(green), np.concatenate(S), edges)
        e = fit_edge(p, n, mid)
        row.update(level_from_shadow=e["z"], ramp_m=e["ramp"], step=e["step"], profile=[None if np.isnan(v) else float(v) for v in p])
        s.append(row)
        print(f"\n{row['date']}  gauge {r['z']:.1f} m, from shadow {e['z']:.1f} m (off by {e['z'] - r['z']:+.1f})")
        for name, c in row["contrast"].items():
            f = row["inside_sunlit"][name]
            print(f"   {name:3s} sunlit minus shaded {c['difference']:+.4f}, noise {c['noise']:.4f}, ratio {c['ratio']:+.1f} (n={c['n']})"
                  f"   control inside sunlit water {f['difference']:+.4f}, ratio {f['ratio']:+.1f}")

    summer = summer_scene(level, three[1]["z"])
    c, _ = contrast([x[1] for x in brightness(summer, strips)], [t["S"][1] - three[1]["z"] for t in strips])
    print(f"\nsummer control {summer['when']:%Y-%m-%d}, same places, no shadow there: green {c['difference']:+.4f}, ratio {c['ratio']:+.1f}")

    clear5 = sum(max(x["contrast"]["B3"]["ratio"], x["contrast"]["B2"]["ratio"]) >= 5 for x in s)
    right = 0
    print("\nchange between scenes (m):")
    for i, j in ((0, 1), (0, 2), (1, 2)):
        g, f = s[j]["gauge_m"] - s[i]["gauge_m"], s[j]["level_from_shadow"] - s[i]["level_from_shadow"]
        right += np.sign(g) == np.sign(f)
        print(f"   {s[i]['date']} to {s[j]['date']}: gauge {g:+.1f}, shadow {f:+.1f}")
    passed = bool(clear5 >= 2 and right == 3)
    (OUT / "spike_result.json").write_text(json.dumps(dict(
        passed=passed, scenes_with_ratio_5=int(clear5), pairs_right=int(right), strips_found=n_found,
        strips=[dict(x=t["x"], y=t["y"], pixels=len(t["at"])) for t in strips],
        summer_control=dict(date=f"{summer['when']:%Y-%m-%d}", **c), bins=mid.tolist(), scenes=s), indent=1))
    print(f"\nHB1: contrast at least 5x noise in {clear5} of 3 scenes (need 2); right direction in {right} of 3 pairs (need 3)"
          f"  ->  {'PASS' if passed else 'FAIL'}")


if __name__ == "__main__":
    main()
