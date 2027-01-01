"""Where each place lies in the raw frame, seen from the lidar. Reads the matches and outputs/practice.json, test.json."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

H = "projects/H_geometry/outputs"
R = {**json.load(open(f"{H}/practice.json")), **json.load(open(f"{H}/test.json"))}
fig, ax = plt.subplots(1, 4, figsize=(13, 4.3), sharex=True, sharey=True)
for a, (s, r) in zip(ax, R.items()):
    m = np.load(f"{H}/cache/{s}.npy")
    m = m[(m[:, 5] >= .5) & (m[:, 5] - m[:, 6] >= .1)]
    assert len(m) == r["good"]
    a.axhline(0, color="#b9b8b2", lw=1, zorder=0)
    a.axvline(0, color="#b9b8b2", lw=1, zorder=0)
    a.plot(m[:, 3], m[:, 4], "o", color="#2a78d6", ms=5, mec="white", mew=.6)
    a.plot(r["median_east"], r["median_north"], "P", color="#eb6834", ms=13, mec="white", mew=1.5)
    a.set_title(f"{'Practice' if a is ax[0] else 'Test'}, {int(s[6:8])} Nov 2026\n{r['rms_m']['none']:.1f} m as supplied, {r['rms_m']['shift']:.1f} m after a shift", fontsize=10.5, loc="left")
    a.set_aspect("equal")
    a.set_xlim(-8, 8)
    a.set_ylim(-5, 11)
    a.spines[["top", "right"]].set_visible(False)
    a.set_xlabel("meters east")
    out = int(((abs(m[:, 3]) > 8) | (m[:, 4] > 11) | (m[:, 4] < -5)).sum())
    if out:
        a.text(7.8, -4.7, f"{out} farther out", ha="right", fontsize=9, color="#6b6a66")
ax[0].set_ylabel("meters north")
fig.suptitle("Every frame lies 2 to 4 m too far north", x=.01, ha="left", fontsize=13)
fig.text(.01, .01, "Each blue dot is one steep place matched to lidar. Orange cross: the middle. A pixel is about 4 m. Measured on PlanetScope images, Planet Labs PBC 2026.", fontsize=8.5, color="#6b6a66")
fig.tight_layout(rect=(0, .04, 1, 1))
fig.savefig(f"{H}/offsets.png", dpi=130)
