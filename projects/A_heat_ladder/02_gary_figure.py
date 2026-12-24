"""Figure and printed numbers for the Gary Works 2020 check (HA1).

Reads outputs/gary_scenes.csv, outputs/gary_result.json and gary_windows.csv. Opens no image and changes no rule.
Every number used in notes_gary.md that is not already in gary_result.json is printed here.
Run: python projects/A_heat_ladder/02_gary_figure.py
"""
import csv
import datetime as dt
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
OUT = HERE / "outputs"
INK, MUTED, GRID, BLUE, SURFACE = "#191919", "#666666", "#e3e3e3", "#257de0", "#ffffff"
HOT = "#d4521a"
ROWS = ["4", "6", "8", "14"]
D = dt.date.fromisoformat

# Reported dates for No. 4 (no window: it is a description only). Ranges from dates_pass1.csv and dates_pass2.csv.
# Shutdown: March (AIST, S&P Global, company 8-K exhibit) or April (Inside Indiana Business, company guide). Restart: 7 and 8 Dec.
NO4 = {"shutdown": (D("2020-03-01"), D("2020-04-30")), "restart": (D("2020-12-07"), D("2020-12-08"))}


def windows():
    w = {}
    for r in csv.DictReader(open(HERE / "gary_windows.csv")):
        w.setdefault(r["furnace"].strip(), {})[r["window"]] = (D(r["start"]), D(r["end"]))
    return w


def window_of(d, w):
    return next((k for k, (a, b) in w.items() if a <= d <= b), None)


def reported(w):
    """Reported shutdown and restart ranges, read back from the window edges (day before / day after)."""
    one = dt.timedelta(1)
    out = {"4": NO4}
    for f, v in w.items():
        out[f] = {"shutdown": (v["before"][1] + one, v["idle"][0] - one), "restart": (v["idle"][1] + one, v["after"][0] - one)}
    return out


def cold_run(dates, hot):
    """Longest run of consecutive cold images. Returns (last hot before it, first cold, first hot after it)."""
    best, i, n = (0, 0), 0, len(hot)
    while i < n:
        if not hot[i]:
            j = i
            while j < n and not hot[j]:
                j += 1
            if j - i > best[1] - best[0]:
                best = (i, j)
            i = j
        else:
            i += 1
    a, b = best
    return (dates[a - 1] if a else None), dates[a], (dates[b] if b < n else None)


def main():
    res = json.loads((OUT / "gary_result.json").read_text())
    s = pd.read_csv(OUT / "gary_scenes.csv", parse_dates=["date"])
    s["date"] = s["date"].dt.date
    w = windows()
    rep = reported(w)
    furn = {f: s[s.outline == f].sort_values("date").reset_index(drop=True) for f in ROWS}

    # counts from the csv must equal what the check script wrote
    for f in ("6", "8"):
        for k in ("before", "idle", "after"):
            m = furn[f][[window_of(d, w[f]) == k for d in furn[f].date]]
            assert [len(m), int(m.hot.sum())] == res["furnaces"][f]["windows"][k], (f, k)
    print("distinct image dates:", s.date.nunique(), "| Sentinel-2:", int((furn["4"].sensor == "S2").sum()), "| Landsat 8:", int((furn["4"].sensor == "L8").sum()))
    for f in ("6", "8"):
        print(f"No. {f} clear/hot by window:", res["furnaces"][f]["windows"], "| hot needed after:", -(-res["furnaces"][f]["windows"]["after"][0] // 2))
    h14 = furn["14"]
    print(f"No. 14 hot on {int(h14.hot.sum())} of {len(h14)} distinct dates = {h14.hot.mean():.3f}")
    roof = s[s.outline.str.startswith("roof_")]
    print(f"roofs: {int(roof.hot.sum())} hot of {len(roof)} roof-images")
    for f in ("6", "8"):
        for sensor in ("S2", "L8"):
            m = furn[f][[window_of(d, w[f]) in ("before", "after") and x == sensor for d, x in zip(furn[f].date, furn[f].sensor)]]
            print(f"No. {f} running windows (before+after), {sensor}: {int(m.hot.sum())} hot of {len(m)} = {m.hot.mean():.3f}")
    for sensor in ("S2", "L8"):
        n = h = 0
        for f in ("6", "8"):
            m = furn[f][[window_of(d, w[f]) in ("before", "after") and x == sensor for d, x in zip(furn[f].date, furn[f].sensor)]]
            n, h = n + len(m), h + int(m.hot.sum())
        print(f"Nos. 6 and 8 together, running windows, {sensor}: {h} hot of {n} = {h / n:.3f}")
    print("seen afterwards (longest run of cold images):")
    for f in ("4", "6", "8"):
        a, b, c = cold_run(list(furn[f].date), list(furn[f].hot))
        print(f"  No. {f}: last hot {a}, first cold {b}, hot again {c}; last image {furn[f].date.iloc[-1]}")
    for f, v in rep.items():
        print(f"  reported No. {f}: shutdown {v['shutdown'][0]} to {v['shutdown'][1]}, restart {v['restart'][0]} to {v['restart'][1]}")

    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": GRID, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE})
    fig, ax = plt.subplots(4, 1, figsize=(11, 6.8), sharex=True, gridspec_kw={"hspace": 0.0})
    x0, x1 = D("2020-01-01"), D("2020-12-15")
    for a, f in zip(ax, ROWS):
        a.set(xlim=(x0, x1), ylim=(0, 1), yticks=[])
        a.grid(axis="x", color=GRID, lw=0.8)
        a.set_axisbelow(True)
        for side in ("top", "right", "left"):
            a.spines[side].set_visible(False)
        a.spines["bottom"].set_color(GRID)
        a.tick_params(length=0)
        a.text(-0.012, 0.5, f"No. {f}", transform=a.transAxes, ha="right", va="center", fontsize=11, fontweight="bold")
        if f in w:
            a.axvspan(w[f]["idle"][0], w[f]["idle"][1], color=BLUE, alpha=0.13, lw=0)
            a.text(w[f]["idle"][0] + dt.timedelta(2), 0.93, "idle window", fontsize=8.5, color=MUTED, va="top")
            t = res["furnaces"][f]["windows"]
            note = f"before {t['before'][1]} of {t['before'][0]}\nidle {t['idle'][1]} of {t['idle'][0]}\nafter {t['after'][1]} of {t['after'][0]}"
            if f == "6":
                note += "  (7 needed)"
        else:
            note = "not scored"
            if f == "14":
                note += f"\nhot {int(h14.hot.sum())} of {len(h14)}"
        a.text(1.012, 0.5, note, transform=a.transAxes, ha="left", va="center", fontsize=9, color=INK, linespacing=1.35)
        for k, (lo, hi) in rep.get(f, {}).items():
            if lo == hi:
                a.plot([lo, lo], [0.04, 0.26], color=INK, lw=1)
            else:
                a.plot([lo, hi], [0.15, 0.15], color=INK, lw=1)
                a.plot([lo, lo], [0.08, 0.22], color=INK, lw=1)
                a.plot([hi, hi], [0.08, 0.22], color=INK, lw=1)
        if f == "14":
            a.text(1.012, 0.04, "no reported shutdown in 2020", transform=a.transAxes, fontsize=8, color=MUTED, va="bottom", ha="left")
        for sensor, mk, ms, yy in (("S2", "o", 5.5, 0.68), ("L8", "^", 6.5, 0.50)):
            m = furn[f][furn[f].sensor == sensor]
            for hot in (True, False):
                q = m[m.hot == hot]
                a.plot(q.date, [yy] * len(q), mk, ms=ms, mfc=HOT if hot else SURFACE, mec=HOT if hot else MUTED, mew=1.2, ls="none")
    ax[-1].xaxis.set_major_locator(mdates.MonthLocator())
    ax[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax[-1].tick_params(labelsize=9.5)
    fig.subplots_adjust(top=0.85, bottom=0.17, left=0.07, right=0.80)
    fig.suptitle("Gary Works blast furnaces in 2020: No. 8 matches its idle window, No. 6 misses one mark", x=0.07, y=0.985, ha="left", fontsize=14, fontweight="bold")
    fig.text(0.07, 0.925, "Each mark is one clear image. Filled: one or more hot pixels in the furnace outline. Hollow: none.\n"
             "Black ticks and brackets: the reported shutdown and restart dates, as a day or a range of days. Images stop on 9 Oct.",
             ha="left", va="top", fontsize=9.5, color=MUTED)
    leg = [Line2D([], [], marker="o", ls="none", ms=6.5, mfc=HOT, mec=HOT, label="hot, Sentinel-2"),
           Line2D([], [], marker="^", ls="none", ms=7.5, mfc=HOT, mec=HOT, label="hot, Landsat 8"),
           Line2D([], [], marker="o", ls="none", ms=6.5, mfc=SURFACE, mec=MUTED, mew=1.2, label="cold, Sentinel-2"),
           Line2D([], [], marker="^", ls="none", ms=7.5, mfc=SURFACE, mec=MUTED, mew=1.2, label="cold, Landsat 8"),
           Patch(color=BLUE, alpha=0.13, label="reported idle window"),
           Line2D([], [], color=INK, lw=1, label="reported date or range")]
    fig.legend(handles=leg, loc="lower left", bbox_to_anchor=(0.07, 0.045), ncol=6, frameon=False, fontsize=9, handletextpad=0.3, columnspacing=1.4)
    fig.text(0.07, 0.012, "Hot test of Marchese et al. (2019) on short-wave infrared radiance. Contains modified Copernicus Sentinel data (2020). Landsat 8: USGS. Outlines from NAIP. Dates: company filings and press.",
             fontsize=8, color=MUTED)
    fig.savefig(OUT / "gary_2020.png", dpi=130)
    print("saved", OUT / "gary_2020.png")


if __name__ == "__main__":
    main()
