"""One picture of the gate: how much darker lots and roofs get when stores are shut. Reads outputs/gate.json."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

G = json.load(open("projects/C_parking_lots/outputs/gate.json"))
R = [(f"{c}, Sundays after closing", G["sunday"][c]["db"], G["sunday_roofs"][c]["db"]) for c in ("Costco", "Hobby Lobby")]
R += [(f"{c}, April 2020", G["april_2020"][c]["drop_db"], G["april_2020_roofs"][c]["drop_db"]) for c in ("Macy's", "J.C. Penney", "Best Buy", "Kohl's")]
R += [("Kmart and Big Lots, closed for good", G["closed_for_good"]["median_db"], G["closed_roofs"]["median_db"])]
fig, ax = plt.subplots(figsize=(9, 4.6))
for k, (name, lot, roof) in enumerate(R[::-1]):
    ax.plot([0, lot], [k, k], color="#2a78d6", lw=2, solid_capstyle="round")
    ax.plot(lot, k, "o", color="#2a78d6", ms=9, label="Parking lot" if not k else None)
    ax.plot(roof, k, "o", mfc="white", mec="#6b6a66", mew=2, ms=8, label="Roof, where nothing should change" if not k else None)
    ax.text(lot - .06, k, f"{lot:.2f}".replace("-", "\N{MINUS SIGN}"), ha="right", va="center", color="#3a3936", fontsize=10)
ax.axvline(0, color="#b9b8b2", lw=1, zorder=0)
ax.set_yticks(range(len(R)), [r[0] for r in R[::-1]])
ax.set_xlim(-2.2, .6)
ax.set_xlabel("Change in radar brightness, dB")
ax.set_title("Radar sees a parking lot empty out, but not every closed store", loc="left", fontsize=13)
ax.legend(frameon=False, loc="lower left")
ax.spines[["top", "right", "left"]].set_visible(False)
ax.tick_params(axis="y", length=0)
fig.text(.01, .01, "Sentinel-1, evening passes, 2017 to 2026. April 2020 is measured against stores that stayed open. Contains modified Copernicus data.", fontsize=8, color="#6b6a66")
fig.tight_layout(rect=(0, .03, 1, 1))
fig.savefig("projects/C_parking_lots/outputs/gate.png", dpi=150)
