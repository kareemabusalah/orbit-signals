"""Shadow test: can the shadow a canyon wall casts on Lake Powell be read in free Sentinel-2 images?

The rules are in PROTOCOL.md ("Shadow test"). They were fixed before any water pixel was read.

How it works. Every water pixel p has a "shadow ceiling" S(p): the height of the shadow plane above
it, found by walking from p toward the sun over the terrain and taking the highest value of
terrain height minus distance x tan(sun elevation). If the lake surface is below S(p), p is in
shadow; if it is above, p is sunlit. So the edge of the shadow on the water sits where S(p) equals
the lake level, and finding that edge in the image gives the level.

A self-check on made-up data runs first. Caches elevation and image chips in outputs/cache. Delete a file there to fetch it again.
Run: python projects/B_reservoir_shadows/01_spike.py
"""
import csv
import datetime as dt
import io
import json
import math
import sys
import urllib.request
from pathlib import Path

import ee
import numpy as np
import pvlib
import rasterio
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import common  # noqa: E402

CACHE, OUT = HERE / "outputs/cache", HERE / "outputs"
CACHE.mkdir(parents=True, exist_ok=True)

# Padre Bay and Gunsight Butte. UTM zone 12N, on the Sentinel-2 10 m grid.
CRS, X0, Y1, NX, NY = "EPSG:32612", 465000, 4107000, 2000, 1500
LAT, LON = 37.04, -111.28
FT = 0.3048
ORBIT, BANDS = 84, ["B2", "B3", "B4", "B8", "B11"]
WINDOW = ((12, 5), (1, 8))
RAY_M = 1600                     # longest shadow followed
MARGIN = 40                      # metres of S kept beyond the highest and lowest gauge level
GUARD, ZONE = 5, 35              # shaded zone S - z in (5, 35) m, sunlit zone in (-35, -5) m
WIDTH, SPACING, N_TRANSECTS = 100, 300, 10


def gauge():
    """Daily Lake Powell level in metres, US Bureau of Reclamation."""
    f = CACHE / "powell_gauge.csv"
    if not f.exists():
        urllib.request.urlretrieve("https://www.usbr.gov/uc/water/hydrodata/reservoir_data/919/csv/49.csv", f)
    return {dt.date.fromisoformat(r["datetime"][:10]): float(r["pool elevation"]) * FT
            for r in csv.DictReader(open(f)) if r["pool elevation"]}


def fetch(image, name, scale, nodata=None):
    """Earth Engine image over the study box as an array (bands, rows, cols), cached as GeoTIFF."""
    f = CACHE / f"{name}.tif"
    if not f.exists():
        k = 10 // scale
        parts = []
        for r in range(0, NY, 500):                       # three strips keep each request small
            grid = {"dimensions": {"width": NX * k, "height": 500 * k}, "crsCode": CRS,
                    "affineTransform": {"scaleX": scale, "shearX": 0, "translateX": X0,
                                        "shearY": 0, "scaleY": -scale, "translateY": Y1 - r * 10}}
            raw = ee.data.computePixels({"expression": image, "fileFormat": "GEO_TIFF", "grid": grid})
            with rasterio.open(io.BytesIO(raw)) as src:
                parts.append(src.read())
        a = np.concatenate(parts, axis=1)
        with rasterio.open(f, "w", driver="GTiff", height=a.shape[1], width=a.shape[2], count=a.shape[0], dtype=a.dtype,
                           crs=CRS, transform=rasterio.transform.from_origin(X0, Y1, scale, scale), compress="deflate") as d:
            d.write(a)
    with rasterio.open(f) as src:
        return src.read().astype("float32")


def sun(when):
    """Apparent sun elevation and grid azimuth (degrees) at the site."""
    p = pvlib.solarposition.get_solarposition(when, LAT, LON, altitude=1100).iloc[0]
    convergence = (LON + 111) * math.sin(math.radians(LAT))
    return float(p.apparent_elevation), float(p.azimuth) - convergence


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
        np.maximum(view, dem[r0 + dr:r1 + dr, c0 + dc:c1 + dc] - s * t, out=view)
    return best


def scenes(level):
    """All clear scenes in the window, then the ones at the highest, lowest and most central level."""
    f = CACHE / "scenes.json"
    if not f.exists():
        land = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("occurrence").unmask(0).lt(1)
        box = ee.Geometry.Rectangle([X0, Y1 - NY * 10, X0 + NX * 10, Y1], CRS, False)
        col = (ee.ImageCollection("COPERNICUS/S2_HARMONIZED").filterBounds(box)
               .filter(ee.Filter.eq("SENSING_ORBIT_NUMBER", ORBIT)).filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 20))
               .filter(ee.Filter.Or(ee.Filter.dayOfYear(335, 367), ee.Filter.dayOfYear(1, 12))))
        cs = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED")

        def clear(im):                                    # share of clear LAND: the mask can flag shaded water
            q = im.linkCollection(cs, ["cs_cdf"]).select("cs_cdf")
            v = q.gte(0.6).updateMask(land).reduceRegion(ee.Reducer.mean(), box, 100, maxPixels=1e9).get("cs_cdf")
            n = q.updateMask(land).reduceRegion(ee.Reducer.count(), box, 100, maxPixels=1e9).get("cs_cdf")
            return ee.Feature(None, {"id": im.id(), "t": im.date().millis(), "tile": im.get("MGRS_TILE"), "clear": v, "n": n})

        json.dump([x["properties"] for x in col.map(clear).getInfo()["features"]], open(f, "w"))
    rows = [r for r in json.load(open(f)) if r.get("clear") is not None]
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
        col = (ee.ImageCollection("COPERNICUS/S2_HARMONIZED").filterBounds(ee.Geometry.Point([LON, LAT]))
               .filter(ee.Filter.eq("SENSING_ORBIT_NUMBER", ORBIT)).filter(ee.Filter.eq("MGRS_TILE", "12SVG"))
               .filter(ee.Filter.dayOfYear(152, 197)).filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 2)))
        json.dump({"id": col.aggregate_array("system:index").getInfo(), "t": col.aggregate_array("system:time_start").getInfo()}, open(f, "w"))
    j = json.load(open(f))
    days = [(i, dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc)) for i, t in zip(j["id"], j["t"])]
    i, d = min((x for x in days if x[1].date() in level), key=lambda x: abs(level[x[1].date()] - z))
    return {"id": i, "when": d, "z": level[d.date()]}


def image(r):
    return fetch(ee.Image("COPERNICUS/S2_HARMONIZED/" + r["id"]).select(BANDS).toFloat().divide(10000), r["id"], 10)


def always_water(level, low_ground):
    """Water near the lowest level on record (so in every other scene too), away from shore.

    Shaded rock can pass a water index, so the long-term water map and the lidar must agree.
    """
    d0 = min((d for d in level if d.year >= 2016), key=lambda d: level[d])
    col = (ee.ImageCollection("COPERNICUS/S2_HARMONIZED").filterBounds(ee.Geometry.Point([LON, LAT]))
           .filterDate((d0 - dt.timedelta(20)).isoformat(), (d0 + dt.timedelta(20)).isoformat())
           .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 5)).select(BANDS))
    im = fetch(col.median().toFloat().divide(10000), f"lowwater_{d0}", 10)
    ndwi = (im[1] - im[4]) / (im[1] + im[4])
    occurrence = fetch(ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("occurrence").unmask(0).toFloat(), "jrc_occurrence", 10)[0]
    return ndimage.binary_erosion((ndwi > 0.2) & (occurrence >= 95) & low_ground, iterations=2), d0


def profile(b, S, sel, edges):
    """Mean brightness in bins of S."""
    i = np.digitize(S[sel], edges) - 1
    ok = (i >= 0) & (i < len(edges) - 1)
    n = np.bincount(i[ok], minlength=len(edges) - 1)
    return np.bincount(i[ok], b[sel][ok], len(edges) - 1) / np.where(n, n, np.nan), n


def fit_edge(b, n, mid):
    """Least-squares ramp from sunlit to shaded. Searches the whole range; knows nothing of the gauge."""
    ok = n > 0
    best = (np.inf,)
    for z in np.arange(mid[ok].min() + 10, mid[ok].max() - 10, 0.25):
        for w in (2, 5, 10, 15, 20, 25):
            x = np.clip((mid[ok] - z) / w + 0.5, 0, 1)
            A = np.c_[np.ones_like(x), x]
            c, *_ = np.linalg.lstsq(A * np.sqrt(n[ok])[:, None], b[ok] * np.sqrt(n[ok]), rcond=None)
            e = float((n[ok] * (b[ok] - A @ c) ** 2).sum())
            if e < best[0] and c[1] < 0:                  # shaded water must be darker
                best = (e, z, w, c[0], c[1])
    return best


def contrast(b, S, masks):
    """Sunlit minus shaded brightness per transect, its noise after averaging, and the same test inside sunlit water."""
    real, fake = [], []
    half = (GUARD + ZONE) / 2
    for m in masks:
        zone = [b[m & (S > a) & (S < c)] for a, c in ((GUARD, ZONE), (-ZONE, -GUARD), (-half, -GUARD), (-ZONE, -half))]
        if min(map(len, zone)) >= 5:
            dark, lit, near, far = (z.mean() for z in zone)
            real.append(lit - dark)
            fake.append(far - near)

    def summary(d):
        noise = np.std(d, ddof=1) / math.sqrt(len(d))
        return dict(difference=float(np.mean(d)), noise=float(noise), ratio=float(np.mean(d) / noise), n=len(d))
    return summary(real), summary(fake)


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
        prof, n = profile(b, S, (S > 90) & (S < 190), edges)
        found = fit_edge(prof, n, (edges[:-1] + edges[1:]) / 2)[1]
        assert abs(found - truth) < 3, (found, truth)
    print("self-check passed: shadow direction, length and edge finding are right on made-up data")


def main():
    common.start()
    level = gauge()
    three, n_clear = scenes(level)
    print(f"{n_clear} clear winter scenes. The three the rule picks:")
    for r in three:
        r["e"], r["a"] = sun(r["when"])
        print(f"  {r['when']:%Y-%m-%d %H:%M}  gauge {r['z']:.2f} m ({r['z'] / FT:.1f} ft)  sun {r['e']:.2f} up, {r['a']:.1f} round  clear land {r['clear']:.0%}")

    zlo, zhi = three[-1]["z"], three[0]["z"]
    dem = fetch(ee.ImageCollection("USGS/3DEP/1m").select("elevation").mosaic().setDefaultProjection(CRS, None, 1).toFloat()
                .reduceResolution(ee.Reducer.mean(), maxPixels=100).reproject(CRS, None, 5).unmask(-9999), "dem_5m", 5)[0]
    gaps = (dem < 0).mean()
    low = dem < zhi + 1                                   # lake surface and drawdown zone: casts nothing
    dem = np.where(low, -9999, dem).astype("float32")
    water, d0 = always_water(level, low.reshape(NY, 2, NX, 2).all((1, 3)))
    print(f"always-water mask from {d0} ({level[d0] / FT:.1f} ft): {water.sum() / 1e4:.1f} km2;  gaps in the lidar: {gaps:.1%}")
    for r in three:
        S = shadow_ceiling(dem, 5, r["e"], r["a"])
        r["S"] = S.reshape(NY, 2, NX, 2).mean((1, 3))
        r["b"] = image(r)

    # Transects: strips along the sun direction, chosen from terrain and the water mask alone.
    a = math.radians(np.mean([r["a"] for r in three]))
    yy, xx = np.mgrid[0:NY, 0:NX] * 10.0
    across = xx * math.cos(a) + yy * math.sin(a)          # position along the wall (perpendicular to the sun)
    strip = np.floor(across / WIDTH).astype(int)
    lo, hi = zlo - MARGIN, zhi + MARGIN
    lab, _ = ndimage.label(water & (three[0]["S"] > lo - 15) & (three[0]["S"] < hi + 15))
    cand = []
    key = lab.astype(np.int64) * 100000 + strip
    bins = np.arange(lo, hi + 1, 10)
    for k in np.unique(key[lab > 0]):
        m = key == k
        if m.sum() < 60:
            continue
        cover = [np.histogram(r["S"][m], bins)[0].min() for r in three]
        if min(cover) >= 3:                               # water at every level, in every scene, no gaps
            r_, c_ = np.nonzero(m)
            cand.append((int(m.sum()), k, r_.mean() * 10, c_.mean() * 10, m))
    cand.sort(key=lambda t: -t[0])
    chosen = []
    for t in cand:
        if all(math.hypot(t[2] - u[2], t[3] - u[3]) >= SPACING for u in chosen):
            chosen.append(t)
        if len(chosen) == N_TRANSECTS:
            break
    print(f"strips that qualify on terrain and water alone: {len(cand)};  used: {len(chosen)}")
    np.savez_compressed(CACHE / "spike_state.npz", water=water, dem=dem[::4, ::4], **{f"S{i}": r["S"] for i, r in enumerate(three)},
                        chosen=np.array([(t[2], t[3], t[0]) for t in chosen]), masks=np.array([np.packbits(t[4]) for t in chosen]))
    if len(chosen) < 5:
        print("RESULT: fewer than 5 transects. The test cannot be scored at this site.")
        return

    masks = [t[4] for t in chosen]
    edges = np.arange(lo, hi + 1, 2.0)
    mid = (edges[:-1] + edges[1:]) / 2
    res = {"scenes": []}
    for r in three:
        row = {"date": f"{r['when']:%Y-%m-%d}", "gauge_m": r["z"], "contrast": {}, "inside_sunlit": {}}
        for i, name in enumerate(BANDS[:4]):
            row["contrast"][name], row["inside_sunlit"][name] = contrast(r["b"][i], r["S"] - r["z"], masks)
        allm = np.any(masks, axis=0)
        b3 = r["b"][1].copy()
        for m in masks:                                   # remove each strip's own brightness level
            q = m & (r["S"] > lo) & (r["S"] < hi)
            b3[q] -= np.median(b3[q])
        p, n = profile(b3, r["S"], allm, edges)
        e = fit_edge(p, n, mid)
        row.update(level_from_shadow=float(e[1]), ramp_m=float(e[2]), step=float(e[4]), profile=[None if np.isnan(x) else float(x) for x in p])
        res["scenes"].append(row)
        print(f"\n{row['date']}  gauge {r['z']:.1f} m, from shadow {e[1]:.1f} m (off by {e[1] - r['z']:+.1f})")
        for k, c in row["contrast"].items():
            f = row["inside_sunlit"][k]
            print(f"   {k:3s} sunlit minus shaded {c['difference']:+.4f}, noise {c['noise']:.4f}, ratio {c['ratio']:+.1f} (n={c['n']})"
                  f"   control inside sunlit water {f['difference']:+.4f}, ratio {f['ratio']:+.1f}")

    summer = summer_scene(level, three[1]["z"])
    c, _ = contrast(image(summer)[1], three[1]["S"] - three[1]["z"], masks)
    res["summer_control"] = dict(date=f"{summer['when']:%Y-%m-%d}", **c)
    print(f"\nsummer control {summer['when']:%Y-%m-%d}, same places, no shadow there: B3 {c['difference']:+.4f}, ratio {c['ratio']:+.1f}")

    s = res["scenes"]
    clear5 = sum(max(x["contrast"]["B3"]["ratio"], x["contrast"]["B2"]["ratio"]) >= 5 for x in s)
    pairs = [(i, j) for i in range(3) for j in range(i + 1, 3)]
    right = sum(np.sign(s[i]["level_from_shadow"] - s[j]["level_from_shadow"]) == np.sign(s[i]["gauge_m"] - s[j]["gauge_m"]) for i, j in pairs)
    print("\nchange between scenes (m):")
    for i, j in pairs:
        print(f"   {s[i]['date']} to {s[j]['date']}: gauge {s[j]['gauge_m'] - s[i]['gauge_m']:+.1f}, shadow {s[j]['level_from_shadow'] - s[i]['level_from_shadow']:+.1f}")
    res.update(scenes_with_ratio_5=int(clear5), pairs_right=int(right), passed=bool(clear5 >= 2 and right == 3),
               bins=mid.tolist(), n_candidates=len(cand))
    json.dump(res, open(OUT / "spike_result.json", "w"), indent=1)
    print(f"\nGATE HB1: contrast at least 5x noise in {clear5} of 3 scenes (need 2); right direction in {right} of 3 pairs (need 3)"
          f"  ->  {'PASS' if res['passed'] else 'FAIL'}")


if __name__ == "__main__":
    check()
    main()
