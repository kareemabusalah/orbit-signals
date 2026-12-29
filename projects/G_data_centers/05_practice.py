"""Practice buildings only: numbers inside each outline, and one contact sheet."""
import importlib.util

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import binary_dilation, binary_erosion

s = importlib.util.spec_from_file_location("chips", "projects/G_data_centers/04_chips.py")
chips = importlib.util.module_from_spec(s)
s.loader.exec_module(chips)


def features(z):
    m = z["inside"] > 0
    core = binary_erosion(m) if binary_erosion(m).sum() >= 12 else m
    ok = core & (z["B4"] > 0)
    f = {"px": int(m.sum()), "clear": ok.sum() / core.sum()}
    v = np.stack([z[b] for b in ("B2", "B3", "B4")]).mean(0) / 1e4
    if f["clear"] >= 0.5:
        r, n, sw = z["B4"][ok], z["B8"][ok], z["B11"][ok]
        f |= {"vis": np.median(v[ok]), "spread": np.subtract(*np.percentile(v[ok], [75, 25])) / np.median(v[ok]), "ndvi": np.median((n - r) / (n + r)),
              "red_blue": np.median(z["B4"][ok] / z["B2"][ok]), "swir_vis": np.median(sw / 1e4 / v[ok])}
    if (z["VV"][core] > 0).all():
        f |= {"VV": 10 * np.log10(z["VV"][m].mean()), "VH": 10 * np.log10(z["VH"][m].mean())}
    return f


if __name__ == "__main__":
    import os
    R = [r for r in chips.cases("practice") if os.path.exists(f"{chips.CACHE}/{chips.key(r)}.npz")]
    R.sort(key=lambda r: ({"part": 0, "on": 1, "not_yet": 2, "empty": 3}[r["truth"]], r["site"], r["date"]))
    fig, ax = plt.subplots(15, 13, figsize=(26, 31))
    for a in ax.flat:
        a.axis("off")
    names = ["px", "clear", "vis", "spread", "ndvi", "red_blue", "swir_vis", "VV", "VH"]
    print(f"{'':44}" + " ".join(f"{n:>8}" for n in names))
    for a, r in zip(ax.flat, R):
        z = np.load(f"{chips.CACHE}/{chips.key(r)}.npz")
        f = features(z)
        print(f"{r['truth']:8}{r['site'][:20] + ' ' + r['building'] + ' ' + r['date']:36}" + " ".join(f"{f.get(n, np.nan):8.2f}" for n in names), list(z["n"]))
        a.imshow(np.clip(np.stack([z["B4"], z["B3"], z["B2"]], -1) / 4000, 0, 1) ** 0.7)
        a.contour(z["inside"], [0.5], colors="red", linewidths=0.8)
        a.set_title(f"{r['truth']} | {r['site'][:18]} {r['building']} {r['date']}", fontsize=8, color="green" if r["truth"] == "on" else "black")
    plt.tight_layout()
    plt.savefig(f"{chips.CACHE}/../practice.png", dpi=60)
