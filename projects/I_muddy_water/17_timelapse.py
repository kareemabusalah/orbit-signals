"""Summer pictures 2017 to 2026 of one built and one dropped site, for the front page.  python projects/I_muddy_water/17_timelapse.py fetch|draw

Chosen by eye: the built one is the campus that lost the most open land, the dropped one is large and cloud-free. They illustrate, they prove nothing.
"""
import io
import importlib.util
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("predict", HERE / "15_predict.py")
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)
CACHE, HALF, YEARS = P.m.OUT / "cache" / "timelapse", 1900, range(2017, 2027)       # 2016 has too few clear days in Ohio
SITES = {2: ("Data center built", "New Albany, Ohio"), 20119: ("Planned, not built", "Archbald, Pennsylvania")}


def picture(pt, year):
    import ee
    c = gpd.GeoSeries([pt], crs=4326)
    crs = c.estimate_utm_crs()
    q, n = c.to_crs(crs).iloc[0], 2 * HALF // 10
    box = ee.Geometry.Rectangle([q.x - HALF, q.y - HALF, q.x + HALF, q.y + HALF], str(crs), False)
    clear = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED")
    im = (ee.ImageCollection("COPERNICUS/S2_HARMONIZED").filterBounds(box).filterDate(f"{year}-05-20", f"{year}-09-20").linkCollection(clear, ["cs_cdf"])
          .map(lambda i: i.updateMask(i.select("cs_cdf").gte(0.65))).select(["B4", "B3", "B2"]).median().unmask(0).toUint16())
    ask = {"expression": im, "fileFormat": "NPY", "grid": {"dimensions": {"width": n, "height": n}, "crsCode": str(crs),
           "affineTransform": {"scaleX": 10, "shearX": 0, "translateX": q.x - HALF, "shearY": 0, "scaleY": -10, "translateY": q.y + HALF}}}
    a = np.load(io.BytesIO(P.m.p3.patient(lambda: ee.data.computePixels(ask))))
    return np.stack([a[b] for b in ("B4", "B3", "B2")], -1)


def fetch():
    import common
    common.start()
    CACHE.mkdir(parents=True, exist_ok=True)
    g = {2: P.sites("us"), 20119: gpd.read_file(P.m.OUT / "planned.geojson")}
    jobs = [(i, y) for i in SITES for y in YEARS if not (CACHE / f"{i}_{y}.npy").exists()]
    with ThreadPoolExecutor(5) as ex:
        list(ex.map(lambda j: np.save(CACHE / f"{j[0]}_{j[1]}.npy", picture(g[j[0]].set_index("id").geometry[j[0]].centroid, j[1])), jobs))
    for i in SITES:
        print(i, {y: round(float((np.load(CACHE / f"{i}_{y}.npy")[..., 0] == 0).mean()), 2) for y in YEARS}, "share without a clear view")


def font(size, bold=False):
    import matplotlib
    from PIL import ImageFont
    return ImageFont.truetype(str(Path(matplotlib.get_data_path()) / "fonts/ttf" / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")), size)


def draw():
    """One animation for the top of the page. Every year of a site gets the same brightness."""
    from PIL import Image, ImageDraw
    S, GAP, TOP, LOW = 480, 16, 64, 52
    ink, soft, colour = "#0b0b0b", "#52514e", {2: "#eb6834", 20119: "#257de0"}
    look = {}
    for i in SITES:
        a = np.stack([np.load(CACHE / f"{i}_{y}.npy").astype(float) for y in YEARS])
        lo = np.percentile(a, 1, (0, 1, 2))
        hi = np.percentile(a, 97, (0, 1, 2)) * 1.05
        a = np.clip((a - lo) / (hi - lo), 0, 1) ** 0.7 * 255
        look[i] = [Image.fromarray(f.astype(np.uint8)).resize((S, S), Image.LANCZOS) for f in a]
    frames = []
    for k, y in enumerate(YEARS):
        f = Image.new("RGB", (2 * S + GAP, TOP + S + LOW), "white")
        d = ImageDraw.Draw(f)
        for j, (i, (title, place)) in enumerate(SITES.items()):
            x = j * (S + GAP)
            f.paste(look[i][k], (x, TOP))
            d.rectangle([x, 6, x + 8, 50], fill=colour[i])
            d.text((x + 18, 3), title, font=font(21, True), fill=ink)
            d.text((x + 18, 31), place, font=font(15), fill=soft)
            d.rectangle([x + 14, TOP + S - 26, x + 14 + S * 1000 / (2 * HALF), TOP + S - 21], fill="white")
            d.text((x + 14, TOP + S - 48), "1 km", font=font(15, True), fill="white", stroke_width=2, stroke_fill="black")
        w = 2 * S + GAP
        d.rectangle([0, TOP + S + 24, w - 90, TOP + S + 30], fill="#e8e7e3")
        d.rectangle([0, TOP + S + 24, (w - 90) * (k + 1) / len(YEARS), TOP + S + 30], fill=soft)
        d.text((w, TOP + S + 10), str(y), font=font(26, True), fill=ink, anchor="ra")
        frames.append(f)
    mix = Image.new("RGB", (480, 300 * len(frames[::2]) + 120))   # one palette for all frames, with room for the two label colours
    for k, f in enumerate(frames[::2]):
        mix.paste(f.resize((480, 300)), (0, 300 * k))
    for k, c in enumerate(colour.values()):
        mix.paste(c, (240 * k, mix.height - 120, 240 * k + 240, mix.height))
    pal = mix.quantize(200)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    q[0].save(P.m.OUT / "timelapse.gif", save_all=True, append_images=q[1:], duration=[1200] + [450] * (len(q) - 2) + [2600], loop=0, optimize=True)
    frames[-1].save(CACHE / "last.png"), frames[0].save(CACHE / "first.png")
    print((P.m.OUT / "timelapse.gif").stat().st_size // 1024, "KB")


def summary():
    """Two pictures with the main numbers, all from 16_impact.py."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Rectangle
    ink, soft = "#0b0b0b", "#52514e"
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 5.6), facecolor="white", gridspec_kw=dict(wspace=0.08))
    share = [(3, "#fbe3d8", "10%"), (2, "#f6c3ab", "14%"), (1, "#ef9468", "23%"), (0.5, "#c9481a", "50%")]
    for r, c, _ in share:
        a.add_patch(Circle((0, 0), r, facecolor=c, edgecolor="white", lw=2))
    for y, s, c, z in ((0, "50%", "white", 15), (0.75, "23%", ink, 15), (1.5, "14%", ink, 15), (2.5, "10%", ink, 15)):
        a.text(0, y, s, ha="center", va="center", fontsize=z if y else 16, color=c, weight="bold")
    for r, s in ((0.5, "500 m"), (1, "1 km"), (2, "2 km"), (3, "3 km")):
        a.text(0, -r + 0.07, s, ha="center", va="bottom", fontsize=9, color="white" if r == 0.5 else soft)
    a.text(0, -3.42, "Further out, 3 to 6 km: 8%", ha="center", fontsize=11, color=soft)
    a.set_title("Share of open land built on or cleared\naround a new data center", fontsize=14, color=ink, weight="bold")
    a.set_xlim(-3.3, 3.3), a.set_ylim(-3.6, 3.15)
    big, small = 55 ** 0.5, 5.3 ** 0.5
    b.add_patch(Rectangle((0, 0), big, big, facecolor="#ef9468"))
    b.add_patch(Rectangle((0.35, 0.35), small, small, facecolor="#3a3936"))
    b.text(0.35 + small / 2, 0.35 + small / 2, "5 ha\nof roof", ha="center", va="center", fontsize=12, color="white", weight="bold")
    b.text(big / 2, big * 0.68, "55 hectares\nof extra open land gone\nwithin 1 km", ha="center", va="center", fontsize=14, color=ink, weight="bold")
    b.text(big / 2, -0.42, "About 100 American football fields", ha="center", va="top", fontsize=11, color=soft)
    b.set_title("The roof is the small part\n(drawn to scale)", fontsize=14, color=ink, weight="bold")
    b.set_xlim(-0.55, big + 0.55), b.set_ylim(-1.1, big + 0.25)
    for x in (a, b):
        x.set_aspect("equal"), x.axis("off")
    fig.savefig(P.m.OUT / "summary.png", dpi=150, bbox_inches="tight", pad_inches=0.15)


if __name__ == "__main__":
    fetch() if sys.argv[1] == "fetch" else (draw(), summary())
