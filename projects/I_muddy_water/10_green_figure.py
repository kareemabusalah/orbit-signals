"""Figure for NOTE_GREEN.md, from outputs/green_result.json.  python projects/I_muddy_water/10_green_figure.py"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
r = json.loads((HERE / "outputs" / "green_result.json").read_text())
rings = ["roof", "1 to 100 m", "100 to 250 m", "250 to 500 m", "500 to 1000 m", "1000 to 2000 m"]
fig, ax = plt.subplots(figsize=(8, 4.8), facecolor="#ffffff")
ax.set_facecolor("#ffffff")
ax.axhline(0, color="#52514e", lw=1, zorder=1)
for key, colour, dx, name in (("before anything was built", "#eb6834", -0.12, "Before any was built: 2013-14 to 2015-16"), ("boosted trees", "#257de0", 0.12, "While they were built: 2015-16 to 2025-26")):
    v = [r[f"{key}, {n}"] for n in rings]
    x = [i + dx for i in range(len(rings))]
    ax.vlines(x, [q["low"] for q in v], [q["high"] for q in v], color=colour, lw=2, zorder=2)
    ax.scatter(x, [q["change"] for q in v], s=60, color=colour, edgecolor="#ffffff", lw=1.5, zorder=3, label=name)
    if key == "boosted trees":
        for a, q in zip(x, v):
            ax.text(a + 0.12, q["change"], f"{q['change']:.2f}".replace("-", "\u2212"), color="#0b0b0b", fontsize=9, va="center")
ax.set_xticks(range(len(rings)), ["Roof", "1\u2013100 m", "100\u2013250 m", "250\u2013500 m", "500 m\u20131 km\n(the test)", "1\u20132 km"], color="#0b0b0b")
ax.set_xlim(-0.5, 5.65)
ax.set_xlabel("Distance from the nearest roof", color="#52514e")
ax.set_ylabel("Change in NDVI beyond similar land far away", color="#52514e")
ax.set_title("Around new data centers, greenery falls well past the building", loc="left", color="#0b0b0b", fontsize=13)
ax.tick_params(length=0, colors="#52514e")
ax.grid(axis="y", color="#e8e7e3", lw=0.8)
ax.set_axisbelow(True)
for s in ax.spines.values():
    s.set_visible(False)
ax.legend(loc="lower right", frameon=False, labelcolor="#0b0b0b", title="Mean of 57 places, 95% range", title_fontsize=9, alignment="left")
fig.tight_layout()
fig.savefig(HERE / "outputs" / "green_rings.png", dpi=160)
