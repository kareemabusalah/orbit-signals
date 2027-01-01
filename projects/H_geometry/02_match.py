"""Where do raw frames really lie? Compare each frame, placed with its own camera file, with shaded lidar terrain.
Usage: 02_match.py check | chips | practice | test.   Every offset is in metres on the ground: how far the frame's picture lies from the lidar (east, north)."""
import glob
import importlib.util
import os
import re
import sys

import numpy as np
from scipy import ndimage
from scipy.signal import fftconvolve

s = importlib.util.spec_from_file_location("frames", "projects/H_geometry/01_frames.py")
F = importlib.util.module_from_spec(s)
s.loader.exec_module(F)
ZONE, STEP, HALF, EDGE = 32613, 3.0, 100, 50         # metres per cell; a chip is 2 * HALF cells wide, plus EDGE cells so that hills outside can cast shade
REACH = 12                                           # cells searched each way: 36 m
# Lidar is NAD83(2011) and NAVD88, the camera file wants ITRF and height above the ellipsoid. From PROJ (EPSG 6349 to 6319 to 7912, epoch 2026.9) at the Organ Mountains.
EAST, NORTH, UP = -1.34, 0.36, -23.36 - 1.00


def chips():
    """Steep places inside all four frames, at least 900 m apart: {name: [x, y]} and their heights at 3 m from the 1 m lidar."""
    import ee
    from planet import Planet
    from pyproj import Transformer
    from shapely.geometry import Point, shape
    from shapely.ops import transform
    from concurrent.futures import ThreadPoolExecutor
    import common
    common.start()
    path = f"{F.CACHE}/chips.npz"
    if os.path.exists(path):
        return
    utm = Transformer.from_crs(4326, ZONE, always_xy=True).transform
    a = None
    for i in F.PRACTICE + F.TEST:
        b = transform(utm, shape(Planet().data.get_item("PSScene", i)["geometry"]))
        a = b if a is None else a.intersection(b)
    a, r, P = a.buffer(-700), np.random.default_rng(1), []
    x0, y0, x1, y1 = a.bounds
    for p in r.uniform((x0, y0), (x1, y1), (20000, 2)):
        if a.contains(Point(p)) and all(np.hypot(*(p - q)) > 900 for q in P):
            P.append(p)
    lidar = ee.ImageCollection("USGS/3DEP/1m").select("elevation").map(lambda i: i.resample("bilinear")).mosaic()      # smoothing after the mosaic would lose the grid
    slope = ee.Terrain.slope(ee.ImageCollection("USGS/3DEP/10m_collection").select("elevation").mosaic().setDefaultProjection(f"EPSG:{ZONE}", None, 10))
    pts = ee.FeatureCollection([ee.Feature(ee.Geometry.Point(list(map(float, p)), f"EPSG:{ZONE}").buffer(300), {"k": k}) for k, p in enumerate(P)])
    S = {f["properties"]["k"]: f["properties"].get("mean") or 0 for f in slope.reduceRegions(pts, ee.Reducer.mean(), 20).getInfo()["features"]}
    keep = sorted((k for k in S if S[k] > 8), key=lambda k: -S[k])[:140]
    n = 2 * (HALF + EDGE)

    def one(k):
        x, y = np.round(P[k] / STEP) * STEP
        g = {"dimensions": {"width": n, "height": n}, "affineTransform": {"scaleX": STEP, "shearX": 0, "translateX": x - n / 2 * STEP, "shearY": 0, "scaleY": -STEP, "translateY": y + n / 2 * STEP}, "crsCode": f"EPSG:{ZONE}"}
        z = ee.data.computePixels({"expression": lidar.unmask(-9999).toFloat(), "fileFormat": "NUMPY_NDARRAY", "grid": g})["elevation"]
        return x, y, S[k], z.astype("f4")
    with ThreadPoolExecutor(4) as ex:
        R = [q for q in ex.map(one, keep) if q[3].min() > 0]
    np.savez_compressed(path, xy=np.array([q[:2] for q in R]), slope=np.array([q[2] for q in R]), z=np.stack([q[3] for q in R]))
    print(len(R), "chips, slopes", round(min(q[2] for q in R), 1), "to", round(max(q[2] for q in R), 1), "degrees")


def shade(z, elevation, azimuth):
    """Sunlight on the terrain: slope facing the sun, zero where another hill stands in the way. Row 0 is north."""
    e, a = np.radians([elevation, azimuth])
    dy, dx = np.gradient(z, STEP)
    light = (-dx * np.sin(a) * np.cos(e) + dy * np.cos(a) * np.cos(e) + np.sin(e)) / np.sqrt(1 + dx ** 2 + dy ** 2)
    rows, cols = np.mgrid[:z.shape[0], :z.shape[1]].astype(float)
    dark = np.zeros(z.shape, bool)
    for k in range(1, EDGE):
        ahead = ndimage.map_coordinates(z, [rows - k * np.cos(a), cols + k * np.sin(a)], order=1, mode="nearest")
        dark |= ahead > z + k * STEP * np.tan(e) + 1
    return np.where(dark, 0, np.clip(light, 0, None))


def sharpen(x):
    return ndimage.gaussian_filter(x, 1) - ndimage.gaussian_filter(x, 12)


def offset(picture, truth):
    """(east, north, match, second best): how far to the east and north the picture lies from the truth, in metres. Both 2 * HALF cells wide."""
    p, t = sharpen(picture)[REACH:-REACH, REACH:-REACH], sharpen(truth)
    p = p - p.mean()
    top = fftconvolve(t, p[::-1, ::-1], mode="valid")
    k = np.ones_like(p)
    var = fftconvolve(t ** 2, k, mode="valid") - fftconvolve(t, k, mode="valid") ** 2 / p.size
    c = top / np.sqrt(np.clip(var, 1e-12, None) * (p ** 2).sum())
    i, j = np.unravel_index(c.argmax(), c.shape)
    if not (0 < i < c.shape[0] - 1 and 0 < j < c.shape[1] - 1):
        return np.nan, np.nan, c.max(), 1.0
    di = (c[i - 1, j] - c[i + 1, j]) / (2 * (c[i - 1, j] - 2 * c[i, j] + c[i + 1, j]))
    dj = (c[i, j - 1] - c[i, j + 1]) / (2 * (c[i, j - 1] - 2 * c[i, j] + c[i, j + 1]))
    rest = c.copy()
    rest[max(i - 4, 0):i + 5, max(j - 4, 0):j + 5] = -1
    return -(j + dj - REACH) * STEP, (i + di - REACH) * STEP, c[i, j], rest.max()    # the matching truth lies at the opposite shift


def frame(scene):
    """(picture function, sun height, sun direction). The function gives the frame's brightness at ground points, through its own camera file."""
    import rasterio
    from pyproj import Transformer
    from rasterio.transform import RPCTransformer
    d = f"{F.CACHE}/{scene}"
    tif = [f for f in glob.glob(f"{d}/**/*.tif", recursive=True) if "udm" not in f][0]
    with rasterio.open(tif) as src:
        img, rpc = src.read(2).astype("f4"), src.rpcs                      # green
    text = open(glob.glob(f"{d}/*metadata.xml")[0], encoding="utf-8").read()
    sun = [float(re.search(rf"illumination{k}Angle[^>]*>\s*([-+.\deE]+)", text)[1]) for k in ("Elevation", "Azimuth")]
    cam, back = RPCTransformer(rpc), Transformer.from_crs(ZONE, 4326, always_xy=True)

    def where(x, y, z):
        lon, lat = back.transform(np.ravel(x) + EAST, np.ravel(y) + NORTH)
        r, c = cam.rowcol(lon, lat, zs=np.ravel(z) + UP, op=lambda v: v)
        return np.array(r).reshape(np.shape(x)), np.array(c).reshape(np.shape(x))

    def look(x, y, z):
        return ndimage.map_coordinates(img, np.array(where(x, y, z)) - .5, order=1, mode="constant", cval=np.nan)
    look.where = where
    return look, *sun


def measure(scene, turn=0):
    """One row per chip: x, y, height, east, north, match, second. turn = 180 puts the sun on the wrong side (control)."""
    C = np.load(f"{F.CACHE}/chips.npz")
    look, e, a = frame(scene)
    g = (np.arange(2 * (HALF + EDGE)) - (HALF + EDGE) + .5) * STEP
    cut = slice(EDGE, -EDGE)
    out = []
    for (x, y), z in zip(C["xy"], C["z"]):
        X, Y = np.meshgrid(x + g, y - g)
        pic = look(X[cut, cut], Y[cut, cut], z[cut, cut])
        if np.isnan(pic).any():
            continue
        out.append((x, y, z[cut, cut].mean(), *offset(pic, shade(z, e, a + turn)[cut, cut])))
    return np.array(out)


def check():
    """Made-up hills lit by the same sun, moved by a known amount, with patches of other rock and noise."""
    r = np.random.default_rng(0)
    n = 2 * (HALF + EDGE)
    z = sum(ndimage.gaussian_filter(r.normal(size=(n, n)), k) * k * w for k, w in ((40, 60), (15, 25), (5, 8)))
    t = shade(z, 35, 160)
    cut = slice(EDGE, -EDGE)
    miss = []
    for e, north in ((0, 0), (7.4, -3.1), (-11, 16)):
        rock = ndimage.gaussian_filter(r.normal(size=(n, n)), 8) * 2
        pic = ndimage.shift(t * (1 + .5 * rock), (-north / STEP, e / STEP), order=1) + r.normal(0, .05, (n, n))
        got = offset(pic[cut, cut], t[cut, cut])
        miss.append(np.hypot(got[0] - e, got[1] - north))
    assert max(miss) < .7, miss
    flat = shade(np.zeros((n, n)), 35, 160)
    assert np.allclose(flat, np.sin(np.radians(35)))
    ramp = shade(np.tile(np.arange(n) * 1.0, (n, 1)), 35, 90)      # ground rising to the east, sun in the east: darker than flat ground
    assert ramp.mean() < flat.mean()
    print("check passed, largest miss", round(max(miss), 2), "m")


if __name__ == "__main__":
    act = sys.argv[1]
    if act == "check":
        check()
    if act == "chips":
        chips()
    if act in ("practice", "test"):
        for s in {"practice": F.PRACTICE, "test": F.TEST}[act]:
            np.save(f"{F.CACHE}/{s}.npy", measure(s))
            np.save(f"{F.CACHE}/{s}_wrong_sun.npy", measure(s, 180))
            print(s, "done")
