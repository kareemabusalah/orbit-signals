"""Figure for notes_long_stops.md, from long_stops/windows.csv.  python projects/A_heat_ladder/08_long_stops_figure.py"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
NAMES = {"EdgarThomson": "Edgar Thomson", "GraniteCity": "Granite City", "GreatLakes": "Great Lakes", "IndianaHarbor": "Indiana Harbor", "PortTalbot": "Port Talbot", "Dabrowa": "Dąbrowa"}
w = list(csv.DictReader(open(HERE / "long_stops" / "windows.csv", encoding="utf-8")))
w = w[:max(i for i, x in enumerate(w) if x["kind"] == "matched") + 1]     # the neighbour rows come after
rows = []
for s in (x for x in w if x["kind"] == "stop"):
    m = [x for x in w if x["kind"] == "matched" and x["stop"] == s["stop"]]
    share = lambda r: 100 * sum(int(x["hot"]) for x in r) / sum(int(x["clear"]) for x in r)
    rows.append((share(m), share([s]), f"{NAMES.get(s['plant'], s['plant'])} {s['furnace']}, {s['start'][:4]}"))
rows.sort()
fig, ax = plt.subplots(figsize=(8, 7.2), facecolor="#ffffff")
ax.set_facecolor("#ffffff")
y = range(len(rows))
ax.hlines(y, [r[1] for r in rows], [r[0] for r in rows], color="#c9c8c3", lw=2, zorder=1)
ax.scatter([r[0] for r in rows], y, s=60, color="#eb6834", edgecolor="#ffffff", lw=1.5, zorder=2, label="Same days in other years, no stop known")
ax.scatter([r[1] for r in rows], y, s=60, color="#257de0", edgecolor="#ffffff", lw=1.5, zorder=3, label="During the reported stop")
ax.axvline(10, color="#52514e", lw=1, ls=(0, (4, 3)), zorder=0)
ax.text(11, len(rows) - 0.35, "10%: at or below counts as cold", color="#52514e", fontsize=9, va="center")
ax.set_yticks(list(y), [r[2] for r in rows], color="#0b0b0b")
ax.set_ylim(-0.7, len(rows))
ax.set_xlim(-2, 102)
ax.set_xlabel("Clear satellite images in which the furnace shows heat (%)", color="#52514e")
ax.set_title("17 of 21 long furnace stops look cold from orbit", loc="left", color="#0b0b0b", fontsize=13)
ax.tick_params(length=0, colors="#52514e")
ax.grid(axis="x", color="#e8e7e3", lw=0.8)
ax.set_axisbelow(True)
for s in ax.spines.values():
    s.set_visible(False)
ax.legend(loc="lower right", frameon=False, labelcolor="#0b0b0b")
fig.tight_layout()
fig.savefig(HERE / "outputs" / "long_stops.png", dpi=160)
