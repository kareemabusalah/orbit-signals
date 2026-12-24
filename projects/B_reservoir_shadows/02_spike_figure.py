"""Figure for the shadow test: the shadow in three images, and the brightness drop at the lake level.

Uses the files cached by 01_spike.py. Run that first.
Run: python projects/B_reservoir_shadows/02_spike_figure.py
"""
import importlib.util
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("spike", HERE / "01_spike.py")
sp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sp)

INK, MUTED, GRID, BLUE, SURFACE = "#191919", "#666666", "#e3e3e3", "#257de0", "#ffffff"
SQUARE, HALF = (499760, 4110200), 45          # square and half-width of the chip in 10 m pixels


def ceiling_map(scene, square):
    x0, y1 = square
    n, halo = sp.SIDE // 10, sp.RAY_M // 10
    dem = sp.fetch(None, "dem_5m", x0 - sp.RAY_M, y1 + sp.RAY_M, sp.SIDE + 2 * sp.RAY_M, 5)[0]
    dem[dem < sp.gauge_high + 1] = -9999
    e, a = sp.sun(scene["when"], x0 + sp.SIDE / 2, y1 - sp.SIDE / 2)
    S = sp.shadow_ceiling(dem, 5, e, a).reshape(n + 2 * halo, 2, n + 2 * halo, 2).mean((1, 3))
    return S[halo:halo + n, halo:halo + n]


def main():
    result = json.loads((sp.OUT / "spike_result.json").read_text())
    three, _ = sp.scenes(sp.gauge())
    sp.gauge_high = three[0]["z"]
    here = [t for t in result["strips"] if SQUARE[0] <= t["x"] < SQUARE[0] + sp.SIDE and SQUARE[1] - sp.SIDE <= t["y"] < SQUARE[1]]
    t = here[0]
    r, c = int((SQUARE[1] - t["y"]) / 10), int((t["x"] - SQUARE[0]) / 10)
    win = (slice(max(0, r - HALF), r + HALF), slice(max(0, c - HALF), c + HALF))

    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": GRID, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE})
    fig, ax = plt.subplots(2, 3, figsize=(11, 7.6), gridspec_kw={"height_ratios": [1.25, 1], "hspace": 0.14, "wspace": 0.08})
    x = np.array(result["bins"])
    for i, (scene, s) in enumerate(zip(three, result["scenes"])):
        green = sp.fetch(None, scene["id"], *SQUARE, sp.SIDE, 10)[1][win]
        S = ceiling_map(scene, SQUARE)[win]
        lon, lat = sp.TO_LONLAT.transform(t["x"], t["y"])
        a = ax[0, i]
        low, high = np.percentile(green, [1, 45])
        a.imshow(green, cmap="gray", vmin=low, vmax=high * 1.08, interpolation="nearest")
        a.contour(np.where(np.isfinite(S), S, -9999), [s["gauge_m"]], colors=BLUE, linewidths=1.8)
        a.set(xticks=[], yticks=[])
        a.set_title(f"{scene['when']:%d %b %Y}\nlake at {s['gauge_m']:.1f} m", loc="left", fontsize=11, color=INK)
        for side in a.spines.values():
            side.set_visible(False)
        if i == 0:
            a.plot([6, 26], [2 * HALF - 7] * 2, color="white", lw=2.5)
            a.text(6, 2 * HALF - 10, "200 m", color="white", fontsize=9)

        b = ax[1, i]
        y = np.array([np.nan if v is None else v for v in s["profile"]]) * 1000
        b.axvline(s["gauge_m"], color=INK, lw=1.2)
        b.axvline(s["level_from_shadow"], color=BLUE, lw=2, ls=(0, (4, 2)))
        b.plot(x, y, "o", ms=4, color=MUTED, mec=SURFACE, mew=0.5)
        b.set(ylim=(-4.5, 4.5), xlim=(x[0] - 2, x[-1] + 2))
        b.grid(axis="y", color=GRID, lw=0.8)
        b.set_axisbelow(True)
        for side in ("top", "right", "left"):
            b.spines[side].set_visible(False)
        b.tick_params(length=0)
        lines = sorted((s["gauge_m"], s["level_from_shadow"]))
        right = s["gauge_m"] < x.mean()
        b.text(lines[1] + 4 if right else lines[0] - 4, 4.1, f"official {s['gauge_m']:.1f} m\nfrom shadow {s['level_from_shadow']:.1f} m",
               ha="left" if right else "right", va="top", fontsize=9.5, color=INK)
        if i:
            b.set_yticklabels([])
        else:
            b.set_ylabel("green brightness of the water\n(reflectance x 1000, relative)")
        b.text(x[0], -4.2, "sunlit water", fontsize=9, color=MUTED, va="bottom")
        b.text(x[-1], -4.2, "shaded water", fontsize=9, color=MUTED, va="bottom", ha="right")
    fig.suptitle("The shadow on Lake Powell moves with the water level, and free images can see it", x=0.125, ha="left", fontsize=14, fontweight="bold", color=INK)
    fig.text(0.125, 0.925, f"Top: Sentinel-2 green band near {lat:.3f}, {lon:.3f}. The blue line is where terrain and sun say the shadow should end at the official level.\n"
             "Bottom: all ten test places. Water darkens where the shadow starts. Dashed: level read from that drop alone. Black: official level.",
             ha="left", va="top", fontsize=9.5, color=MUTED)
    fig.subplots_adjust(top=0.80, bottom=0.115, left=0.125, right=0.98)
    fig.text(0.55, 0.05, "lake level at which the shadow edge would sit on that patch of water (m)", ha="center", fontsize=9.5, color=MUTED)
    fig.text(0.125, 0.012, "Contains modified Copernicus Sentinel data. Terrain: USGS 3DEP lidar. Lake level: US Bureau of Reclamation.", fontsize=8, color=MUTED)
    fig.savefig(sp.OUT / "shadow_test.png", dpi=130)
    print("saved", sp.OUT / "shadow_test.png")


if __name__ == "__main__":
    main()
