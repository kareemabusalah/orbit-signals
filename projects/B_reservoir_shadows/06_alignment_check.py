"""Picture for the alignment (task B3): does the lidar's sun-and-shade map sit on the shadows after the shift?

Shows the green image of two accepted squares, the best and the weakest match, with the outline of the lidar's
land shadows before the shift and after it. Nothing about lake level. Reads cached files only, downloads nothing.

    python projects/B_reservoir_shadows/06_alignment_check.py [alignment.csv [out.png]]

Defaults: outputs/alignment.csv -> outputs/alignment_check.png.
The rows may also be summer_alignment.csv (it carries the image id itself).
"""
import csv
import datetime as dt
import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from scipy import ndimage

HERE = Path(__file__).resolve().parent
OUT = HERE / "outputs"
CACHE = OUT / "cache"
INK, MUTED, GRID, BLUE, SURFACE = "#191919", "#666666", "#e3e3e3", "#257de0", "#ffffff"   # as in 02_spike_figure.py
WIN = 130                       # window, in 10 m pixels (1.3 km)
SUN_LEVEL = 0.1                 # the outline: lidar sunlight 0.1, the same cut-off the alignment check uses


def load(name):
    spec = importlib.util.spec_from_file_location(name[3:-3], HERE / name)   # "03_align.py" -> module "align"
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def die(msg):
    sys.exit("06_alignment_check: " + msg)


def pick(rows):
    """Accepted rows with the highest and the lowest correlation."""
    acc = [r for r in rows if r["accepted"].lower() == "true" and r["corr"] != ""]
    if not acc:
        die("no accepted rows in the alignment file")
    c = lambda r: float(r["corr"])
    return max(acc, key=c), min(acc, key=c)


def scene_info(row, scenes):
    """Image id and UTC time of a row."""
    if row.get("id"):
        return row["id"], row["time_utc"]
    for s in scenes:
        if s["date"] == row["date"]:
            return s["id"], s["time_utc"]
    die(f"scene {row['date']} not in series_scenes.csv")


def panel_data(row, scenes, al, sp):
    """Green image, lidar outline maps (before, after) for one row, from cached files."""
    q = (int(row["square_x"]), int(row["square_y"]))
    sid, tu = scene_info(row, scenes)
    f_img = CACHE / f"b3_{sid}_{q[0]}_{q[1]}.tif"
    f_dem = CACHE / f"dem_5m_{q[0] - sp.RAY_M}_{q[1] + sp.RAY_M}.tif"
    for f in (f_img, f_dem):
        if not f.exists():
            die(f"cached file missing, nothing is downloaded: {f}")
    with rasterio.open(f_img) as s:
        img = s.read(1)
    raw, masked = al.terrain(q)                              # reads the cached lidar chip
    when = dt.datetime.fromisoformat(tu).replace(tzinfo=dt.timezone.utc)
    e, a = sp.sun(when, q[0] + sp.SIDE / 2, q[1] - sp.SIDE / 2)
    light = al.illumination(raw, sp.shadow_ceiling(masked, 5, e, a), e, a)
    with np.errstate(invalid="ignore"):
        ground = ndimage.binary_erosion(raw > 1135, iterations=6)
    l10 = al.moved(light, 0, 0, np.mean, al.HALO)
    g10 = al.moved(ground, 0, 0, np.all, al.HALO).astype(float)
    dx, dy = float(row["dx"]), float(row["dy"])
    mv = lambda m: ndimage.shift(m, (-dy / 10, dx / 10), order=1, mode="nearest")   # same direction as the alignment
    maps = []
    for lm, gm in ((l10, g10), (mv(l10), mv(g10))):
        maps.append(np.where(gm > 0.99, lm, np.nan))
    # window with the most shadow structure on land
    x = np.nan_to_num(l10 * (g10 > 0.99))
    sd = ndimage.uniform_filter(x * x, WIN) - ndimage.uniform_filter(x, WIN) ** 2
    r, c = np.unravel_index(sd.argmax(), sd.shape)
    r0 = int(np.clip(r - WIN // 2, 0, img.shape[0] - WIN))
    c0 = int(np.clip(c - WIN // 2, 0, img.shape[1] - WIN))
    w = (slice(r0, r0 + WIN), slice(c0, c0 + WIN))
    return img[w], [m[w] for m in maps], (dx, dy, float(row["corr"]), q, e)


def draw(rows, scenes, out):
    al, sp = load("03_align.py"), load("01_spike.py")
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "figure.facecolor": SURFACE})
    fig, ax = plt.subplots(2, 2, figsize=(9.2, 9.6), gridspec_kw={"hspace": 0.16, "wspace": 0.04})
    names = ("Highest match", "Lowest accepted match")
    for i, (row, name) in enumerate(zip(pick(rows), names)):
        img, maps, (dx, dy, corr, q, el) = panel_data(row, scenes, al, sp)
        lo, hi = np.nanpercentile(img, [2, 98])
        for j, (m, tag) in enumerate(zip(maps, ("Before the shift", f"After the shift ({dx:+.1f} m east, {dy:+.1f} m north)"))):
            a = ax[i, j]
            a.imshow(img, cmap="gray", vmin=lo, vmax=hi, interpolation="nearest")
            a.contour(np.nan_to_num(m, nan=0), [SUN_LEVEL], colors=BLUE, linewidths=1.0)   # unmasked land only, edge of land adds no line
            a.set(xticks=[], yticks=[])
            for s in a.spines.values():
                s.set_visible(False)
            a.set_title(tag, loc="left", fontsize=10, color=MUTED)
            if j == 0:
                a.text(0, 1.085, f"{name}: {row['date']}, square {q[0]} E {q[1]} N, correlation {corr:.2f}, sun {el:.0f} degrees high",
                       transform=a.transAxes, fontsize=11, fontweight="bold", color=INK, va="bottom")
                a.add_patch(plt.Rectangle((2, WIN - 17), 28, 15, color="black", alpha=0.6, lw=0))
                a.plot([6, 6 + 20], [WIN - 6] * 2, color="white", lw=2.5)
                a.text(6, WIN - 8, "200 m", color="white", fontsize=9)
                a.set_xlim(-0.5, WIN - 0.5)
                a.set_ylim(WIN - 0.5, -0.5)
    fig.suptitle("Lidar shadow outlines on the Sentinel-2 green band, before and after the shift", x=0.07, y=0.99, ha="left", fontsize=14,
                 fontweight="bold", color=INK)
    fig.text(0.07, 0.955, "Blue lines: where the lidar says sunlit land ends and shaded land begins, at that minute. Land only.\nAfter the shift they should lie on the dark edges.",
             fontsize=9.5, color=MUTED, ha="left", va="top")
    fig.subplots_adjust(top=0.83, bottom=0.05, left=0.07, right=0.97)
    fig.text(0.07, 0.012, "Contains modified Copernicus Sentinel data. Terrain: USGS 3DEP lidar.", fontsize=8, color=MUTED)
    fig.savefig(out, dpi=130)
    print("saved", out)


def check():
    r = [dict(accepted="True", corr=c, date=str(i)) for i, c in enumerate(("0.5", "0.9", "0.3"))] + [dict(accepted="False", corr="0.99", date="x")]
    hi, lo = pick(r)
    assert hi["corr"] == "0.9" and lo["corr"] == "0.3"
    print("06_alignment_check self-check passed")


def main():
    check()
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "alignment.csv"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT / "alignment_check.png"
    if not src.exists():
        die(f"{src} is missing. Run 03_align.py winter first.")
    with open(src) as f:
        rows = list(csv.DictReader(f))
    sf = OUT / "series_scenes.csv"
    scenes = []
    if sf.exists():
        with open(sf) as f:
            scenes = list(csv.DictReader(f))
    draw(rows, scenes, out)


if __name__ == "__main__":
    main()
