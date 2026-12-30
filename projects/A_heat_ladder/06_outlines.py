"""Visible-light photos of furnace plants, and outlines drawn on them. No infrared or thermal band is ever fetched here.

    python projects/A_heat_ladder/06_outlines.py photo NAME LAT LON [HALF_M]            NAIP (US) or Sentinel-2 visible bands
    python projects/A_heat_ladder/06_outlines.py wms NAME LAT LON HALF_M URL LAYER      an open national photo service (WMS 1.3.0)
    python projects/A_heat_ladder/06_outlines.py view NAME [E0 N0 E1 N1]                picture with a metre grid and any outlines

Photos: outputs/cache/photos/NAME.tif, in the local UTM zone. Outlines: sites/bf/NAME.geojson, in the same UTM zone (field crs).
"""
import io
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import rasterio
from pyproj import Transformer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
PHOTOS = HERE / "outputs" / "cache" / "photos"
SITES = ROOT / "sites" / "bf"


def box(lat, lon, half):
    epsg = (32600 if lat >= 0 else 32700) + int((lon + 180) // 6) + 1
    e, n = Transformer.from_crs(4326, epsg, always_xy=True).transform(lon, lat)
    return epsg, round(e - half), round(n - half), round(e + half), round(n + half)


def save(name, a, epsg, x0, y1, cell, source):
    PHOTOS.mkdir(parents=True, exist_ok=True)
    with rasterio.open(PHOTOS / f"{name}.tif", "w", driver="GTiff", height=a.shape[1], width=a.shape[2], count=3, dtype="uint8",
                       crs=f"EPSG:{epsg}", transform=rasterio.transform.from_origin(x0, y1, cell, cell), compress="deflate") as d:
        d.write(a)
        d.update_tags(source=source)
    print("saved", PHOTOS / f"{name}.tif", a.shape, "|", source)


def photo(name, lat, lon, half=1500):
    import ee
    import common
    common.start()
    epsg, x0, y0, x1, y1 = box(lat, lon, half)
    region = ee.Geometry.Rectangle([x0, y0, x1, y1], f"EPSG:{epsg}", False)
    naip = ee.ImageCollection("USDA/NAIP/DOQQ").filterBounds(region).filterDate("2017-01-01", "2020-12-31")
    if naip.size().getInfo():
        im, cell = naip.sort("system:time_start").mosaic().select(["R", "G", "B"]).toByte(), 1
        source = "NAIP 2017 to 2020, newest on top, public domain"
    else:
        s2 = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(region).filterDate("2018-01-01", "2020-12-31")
              .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 10)).select(["B4", "B3", "B2"]))
        im, cell = s2.median().divide(12).clamp(0, 255).toByte(), 10
        source = "Sentinel-2 visible bands, median of clear images 2018 to 2020, Copernicus"
    n = round((x1 - x0) / cell)
    out = np.zeros((3, n, n), "uint8")
    step = 1500                                      # one request stays under the size limit
    for r in range(0, n, step):
        for c in range(0, n, step):
            h, w = min(step, n - r), min(step, n - c)
            raw = ee.data.computePixels({"expression": im.unmask(0), "fileFormat": "GEO_TIFF", "grid": {
                "dimensions": {"width": w, "height": h}, "crsCode": f"EPSG:{epsg}", "affineTransform": {
                    "scaleX": cell, "shearX": 0, "translateX": x0 + c * cell, "shearY": 0, "scaleY": -cell, "translateY": y1 - r * cell}}})
            with rasterio.open(io.BytesIO(raw)) as src:
                out[:, r:r + h, c:c + w] = src.read()
    save(name, out, epsg, x0, y1, cell, source)


def wms(name, lat, lon, half, url, layer):
    epsg, x0, y0, x1, y1 = box(lat, lon, half)
    n = min(2000, 2 * int(half))
    q = dict(SERVICE="WMS", VERSION="1.3.0", REQUEST="GetMap", LAYERS=layer, STYLES="", CRS=f"EPSG:{epsg}", BBOX=f"{x0},{y0},{x1},{y1}",
             WIDTH=n, HEIGHT=n, FORMAT="image/jpeg")
    req = urllib.request.Request(url + ("&" if "?" in url else "?") + urllib.parse.urlencode(q), headers={"User-Agent": "document-reader-script/1.0"})
    raw = urllib.request.urlopen(req, timeout=60).read()
    if raw[:2] != b"\xff\xd8":
        sys.exit("not a picture: " + raw[:400].decode("utf-8", "replace"))
    from PIL import Image
    save(name, np.asarray(Image.open(io.BytesIO(raw)).convert("RGB")).transpose(2, 0, 1), epsg, x0, y1, (x1 - x0) / n, f"{url} {layer}")


def view(name, window=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import shapely.geometry as sg
    with rasterio.open(PHOTOS / f"{name}.tif") as d:
        a, b = d.read().transpose(1, 2, 0), d.bounds
    x0, y0, x1, y1 = window or b
    fig, ax = plt.subplots(figsize=(12, 12 * (y1 - y0) / (x1 - x0)), layout="constrained")
    ax.imshow(a, extent=(b.left, b.right, b.bottom, b.top), interpolation="nearest")
    f = SITES / f"{name}.geojson"
    for q in json.loads(f.read_text(encoding="utf-8"))["features"] if f.exists() else []:
        g, p = sg.shape(q["geometry"]), q["properties"]
        color = {"furnace": "cyan", "pit": "yellow"}.get(p["kind"], "red")
        ax.plot(*g.exterior.xy, color=color, lw=1.5)
        if p["kind"] == "furnace":
            ax.annotate(str(p["unit"]), (g.bounds[2], g.bounds[3]), color="black", fontsize=13, bbox=dict(fc="cyan", ec="none", pad=2))
    ax.set(xlim=(x0, x1), ylim=(y0, y1), title=name)
    ax.ticklabel_format(useOffset=False, style="plain")
    ax.grid(color="white", alpha=0.35, lw=0.6)
    fig.savefig(PHOTOS / f"{name}_view.png", dpi=85)
    print("saved", PHOTOS / f"{name}_view.png")


if __name__ == "__main__":
    mode, name, *rest = sys.argv[1:]
    if mode == "view":
        view(name, [float(v) for v in rest] or None)
    elif mode == "wms":
        wms(name, *map(float, rest[:3]), *rest[3:])
    else:
        photo(name, *map(float, rest))
