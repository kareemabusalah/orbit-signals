"""Figure for the lake series (task B4): shadow levels against the gauge, and the errors.

Reads outputs/score_table.csv, outputs/score.json (both from 05_score.py) and the gauge file 05_score.py
cached in outputs/cache/powell_gauge_<date>.csv. Writes outputs/series.png. Downloads nothing.

    python projects/B_reservoir_shadows/07_series_figure.py [outputs_folder]

Top: gauge line and shadow levels with 1-sigma bars, the mean error taken off. Bottom: the errors left after that.
Seen scenes are hollow. Unusable scenes are ticks on the axis.
"""
import csv
import datetime as dt
import glob
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np

OUT = Path(__file__).resolve().parent / "outputs"
INK, MUTED, GRID, BLUE, SURFACE = "#191919", "#666666", "#e3e3e3", "#257de0", "#ffffff"   # as in 02_spike_figure.py
FT, NAVD_OFFSET = 0.3048, 0.888                                                           # as in 05_score.py
DECIDES = "unseen (decides)"


def die(msg):
    sys.exit("07_series_figure: " + msg)


def read(out):
    need = [out / "score_table.csv", out / "score.json"]
    g = sorted(glob.glob(str(out / "cache" / "powell_gauge_*.csv")))
    if not g or not all(f.exists() for f in need):
        die("missing score_table.csv, score.json or cache/powell_gauge_*.csv in " + str(out) + ". Run 05_score.py first.")
    tab = []
    with open(need[0]) as f:
        for r in csv.DictReader(f):
            v = lambda k: float(r[k]) if r[k] not in ("", "nan") else np.nan
            tab.append(dict(date=dt.date.fromisoformat(r["date"]), seen=r["seen"] == "True", usable=r["usable"] == "True",
                            gauge=v("gauge_m"), level=v("level_m"), error=v("error_m"), sigma=v("sigma_m")))
    with open(g[-1]) as f:
        line = [(dt.date.fromisoformat(r["datetime"][:10]), float(r["pool elevation"]) * FT + NAVD_OFFSET)
                for r in csv.DictReader(f) if r["pool elevation"]]
    return tab, json.loads(need[1].read_text()), sorted(line)


def draw(tab, score, line, out):
    dec = score[DECIDES]
    mean = dec.get("side", {}).get("mean_error_with_offset")      # from score.json; mean error of the unseen usable scenes
    if mean is None:
        die("score.json has no mean error for the unseen scenes (fewer than 3 usable).")
    d = np.array([r["date"] for r in tab])
    use = np.array([r["usable"] for r in tab])
    seen = np.array([r["seen"] for r in tab])
    level = np.array([r["level"] for r in tab]) - mean
    gauge = np.array([r["gauge"] for r in tab])
    resid = np.array([r["error"] for r in tab]) - mean
    sig = np.array([r["sigma"] for r in tab])
    t0, t1 = d.min() - dt.timedelta(days=60), d.max() + dt.timedelta(days=60)
    gx = [a for a, _ in line if t0 <= a <= t1]
    gy = [b for a, b in line if t0 <= a <= t1]

    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": GRID, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE})
    fig, (a, b) = plt.subplots(2, 1, figsize=(11, 8), sharex=True, gridspec_kw={"height_ratios": [1.6, 1], "hspace": 0.12})

    def marks(ax, y, bars):
        for sel, hollow in ((use & ~seen, False), (use & seen, True)):
            ax.errorbar(d[sel], y[sel], yerr=bars[sel], fmt="o", ms=5.5, color=BLUE, mfc=SURFACE if hollow else BLUE, mew=1.4,
                        elinewidth=1.2, capsize=0, zorder=3)
        ax.plot(d[~use], np.zeros((~use).sum()), "|", ms=11, mew=1.4, color=MUTED, transform=ax.get_xaxis_transform(), clip_on=False, zorder=4)

    a.plot(gx, gy, color=INK, lw=1.4, zorder=2)
    marks(a, level, sig)
    a.set_ylabel("lake level (m, lidar heights)")
    b.axhline(0, color=INK, lw=1)
    marks(b, resid, sig)
    b.set_ylabel("error of the shadow level (m)")
    for ax in (a, b):
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.tick_params(length=0)
    b.set_xlim(t0, t1)
    b.xaxis.set_major_locator(mdates.YearLocator())
    b.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    s = dec["score"]
    hb3 = s["hb3"] if isinstance(s["hb3"], str) else ("pass" if s["hb3"] else "fail")
    fig.suptitle("Shadow levels of Lake Powell against the official gauge, winter scenes", x=0.08, y=0.985, ha="left", fontsize=14, fontweight="bold")
    fig.text(0.08, 0.945, f"Top: black is the official gauge. Blue dots are shadow levels with the mean error of {mean:+.2f} m taken off (mean over the unseen usable scenes). Bars are 1 sigma.\n"
             f"Bottom: what is left. Unseen scenes: {s['usable']} usable of {s['listed']}; level change error {s['hb3_rmse_m']:.2f} m ({hb3}).",
             fontsize=9.5, color=MUTED, ha="left", va="top")
    fig.subplots_adjust(top=0.86, bottom=0.14, left=0.08, right=0.98)
    h = [plt.Line2D([], [], color=INK, lw=1.4, label="official gauge"),
         plt.Line2D([], [], marker="o", ls="", color=BLUE, label="shadow level, unseen scene"),
         plt.Line2D([], [], marker="o", ls="", color=BLUE, mfc=SURFACE, mew=1.4, label="shadow level, seen before"),
         plt.Line2D([], [], marker="|", ls="", color=MUTED, ms=11, mew=1.4, label="scene not usable")]
    fig.legend(handles=h, loc="lower left", bbox_to_anchor=(0.08, 0.035), ncol=4, frameon=False, fontsize=9.5)
    fig.text(0.08, 0.008, "Contains modified Copernicus Sentinel data. Terrain: USGS 3DEP lidar. Lake level: US Bureau of Reclamation.", fontsize=8, color=MUTED)
    fig.savefig(out, dpi=130)
    print("saved", out)


def check():
    try:
        read(Path("."))
    except SystemExit as e:
        assert "Run 05_score.py first" in str(e)
    print("07_series_figure self-check passed")


if __name__ == "__main__":
    check()
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    tab, score, line = read(out)
    draw(tab, score, line, out / "series.png")
