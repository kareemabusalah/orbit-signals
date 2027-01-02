"""Summer pictures 2017 to 2026 of one site beside its greenness by year, for the front page.  python projects/I_muddy_water/17_timelapse.py fetch|draw

The campus that lost the most open land of all in the study. It illustrates, it proves nothing.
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
CACHE, HALF, YEARS = P.m.OUT / "cache" / "timelapse", 6200, range(2017, 2027)       # 2016 has too few clear days in Ohio
SITE, NAME = 2, "New Albany, Ohio"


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
    pt = P.sites("us").set_index("id").geometry[SITE].centroid
    with ThreadPoolExecutor(5) as ex:
        list(ex.map(lambda y: np.save(CACHE / f"{SITE}_{HALF}_{y}.npy", picture(pt, y)), [y for y in YEARS if not (CACHE / f"{SITE}_{HALF}_{y}.npy").exists()]))


def greenness():
    """Mean summer NDVI (Landsat, 30 m) within 1 km of the middle of the site and 3 to 6 km away; a summer seen on under half of the land is left out."""
    m = P.m
    v = m.load(SITE, *m.roofs())[0]
    g = P.sites("us")
    crs, T, _ = m.grid(g.geometry[g.id == SITE].iloc[0])
    c = gpd.GeoSeries([g.geometry[g.id == SITE].iloc[0].centroid], crs=4326).to_crs(crs).iloc[0]
    yy, xx = np.indices(v[0].shape)
    d = np.hypot(T.c + (xx + 0.5) * m.PX - c.x, T.f - (yy + 0.5) * m.PX - c.y)
    out = {}
    for k, where in (("near", d < 1000), ("far", (d > 3000) & (d < 6000))):
        out[k] = {y: float(np.nanmean(v[y - m.YEARS[0]][where])) for y in YEARS if np.isfinite(v[y - m.YEARS[0]][d < 1000]).mean() > 0.5}
    return out


def font(size, bold=False):
    import matplotlib
    from PIL import ImageFont
    return ImageFont.truetype(str(Path(matplotlib.get_data_path()) / "fonts/ttf" / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")), size)


def draw():
    """One animation for the top of the page: the picture and the graph move together. Same brightness in every year."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from PIL import Image, ImageDraw
    S, GAP, TOP, LOW = 480, 20, 64, 52
    ink, soft, red = "#0b0b0b", "#52514e", "#e5342b"
    a = np.stack([np.load(CACHE / f"{SITE}_{HALF}_{y}.npy").astype(float) for y in YEARS])
    lo = np.percentile(a, 1, (0, 1, 2))
    a = np.clip((a - lo) / (np.percentile(a, 97, (0, 1, 2)) * 1.05 - lo), 0, 1) ** 0.7 * 255
    q, frames = greenness(), []
    print({k: {y: round(x, 2) for y, x in z.items()} for k, z in q.items()})

    def graph(now):
        fig, ax = plt.subplots(figsize=(S / 100, S / 100), dpi=100, facecolor="white")
        for k, c, w, name in (("far", "#8b8a85", 2, "3 to 6 km away"), ("near", red, 3, "Within 1 km")):
            z = {y: x for y, x in q[k].items() if y <= now}
            ax.plot(list(z), list(z.values()), color=c, lw=w, marker="o", ms=5 if k == "far" else 7, zorder=3)
            y = max(z)
            ax.text(y + 0.35, z[y] + (0.028 if k == "far" else -0.03 if now == YEARS[0] else 0), name + "\n" + f"{z[y]:.2f}", color=ink, fontsize=10.5, weight="bold" if k == "near" else "normal", va="bottom" if k == "far" else "top" if now == YEARS[0] else "center")
        ax.set_xlim(YEARS[0] - 0.3, YEARS[-1] + 4.4), ax.set_ylim(0.17, 0.9)
        ax.set_xticks([2017, 2020, 2023, 2026]), ax.set_yticks([0.2, 0.4, 0.6, 0.8])
        ax.tick_params(length=0, colors=soft, labelsize=11), ax.grid(axis="y", color="#e8e7e3", lw=0.8)
        for s in ax.spines.values():
            s.set_visible(False)
        fig.subplots_adjust(0.09, 0.08, 1, 0.99)
        fig.canvas.draw()
        im = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy())
        plt.close(fig)
        return im

    for k, y in enumerate(YEARS):
        w = 2 * S + GAP
        f = Image.new("RGB", (w, TOP + S + LOW), "white")
        d = ImageDraw.Draw(f)
        f.paste(Image.fromarray(a[k].astype(np.uint8)).resize((S, S), Image.LANCZOS), (0, TOP)), f.paste(graph(y), (S + GAP, TOP))
        for x, title, place in ((0, "A data center campus is built", NAME + ". Red circle: 1 km around the data center"), (S + GAP, "The land loses its green", "Greenness in summer (NDVI, higher is greener)")):
            d.text((x, 3), title, font=font(21, True), fill=ink)
            d.text((x, 31), place, font=font(15), fill=soft)
        big, r, m = Image.new("L", (4 * S, 4 * S), 0), 4 * S * 1000 / (2 * HALF), 2 * S
        ImageDraw.Draw(big).ellipse([m - r, m - r, m + r, m + r], outline=255, width=14)
        f.paste(red, (0, TOP), big.resize((S, S), Image.LANCZOS))
        d.rectangle([14, TOP + S - 26, 14 + S * 2000 / (2 * HALF), TOP + S - 21], fill="white")
        d.text((14, TOP + S - 48), "2 km", font=font(15, True), fill="white", stroke_width=2, stroke_fill="black")
        d.rectangle([0, TOP + S + 24, w - 90, TOP + S + 30], fill="#e8e7e3")
        d.rectangle([0, TOP + S + 24, (w - 90) * (k + 1) / len(YEARS), TOP + S + 30], fill=soft)
        d.text((w, TOP + S + 10), str(y), font=font(26, True), fill=ink, anchor="ra")
        frames.append(f)
    mix = Image.new("RGB", (480, 300 * len(frames[::2]) + 120), red)   # one palette for all frames, with room for the line colour
    for k, f in enumerate(frames[::2]):
        mix.paste(f.resize((480, 300)), (0, 300 * k))
    pal = mix.quantize(220)
    z = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    z[0].save(P.m.OUT / "timelapse.gif", save_all=True, append_images=z[1:], duration=[1400] + [650] * (len(z) - 2) + [3500], loop=0, optimize=True)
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
