"""The image rule: is the roof on? And its score. Usage: 06_roof_rule.py practice | test."""
import csv
import importlib.util
import os
import sys

import numpy as np

s = importlib.util.spec_from_file_location("p", "projects/G_data_centers/05_practice.py")
practice = importlib.util.module_from_spec(s)
s.loader.exec_module(practice)
chips = practice.chips


def roof_on(f):
    """True, False or None (no usable image). f: medians inside the outline from Sentinel-2, mean VV in dB from Sentinel-1."""
    vv = f.get("VV")
    if "vis" not in f:
        return None if vv is None else bool(vv >= -1)
    bright = f["vis"] >= 0.45
    if bright and f["swir_vis"] < 0.35:  # snow: colour says nothing, ask the radar
        return None if vv is None else bool(vv >= -4)
    if bright:
        return True
    return bool(vv is not None and vv >= -1 and f["red_blue"] <= 1.35)  # grey and full of metal: cooling units


def bright_only(f):
    return bool(f.get("vis", 0) >= 0.45)


if __name__ == "__main__":
    assert roof_on({"vis": .8, "swir_vis": 1, "red_blue": 1.1}) and not roof_on({"vis": .2, "swir_vis": 1.5, "red_blue": 1.8, "VV": 2})
    assert roof_on({}) is None and not roof_on({"vis": .8, "swir_vis": .1, "red_blue": 1, "VV": -11}) and roof_on({"vis": .2, "swir_vis": 1, "red_blue": 1.1, "VV": 3})
    use = sys.argv[1]
    out, gone = [], []
    for r in chips.cases(use):
        path = f"{chips.CACHE}/{chips.key(r)}.npz"
        if not os.path.exists(path):
            gone.append(chips.key(r))
            continue
        with np.errstate(all="ignore"):
            f = practice.features(np.load(path))
        out.append(dict(truth=r["truth"], site=r["site"], building=r["building"], date=r["date"], said={True: "on", False: "not_on", None: "no answer"}[roof_on(f)],
                        bright_only="on" if bright_only(f) else "not_on", **{k: round(float(v), 3) for k, v in f.items()}))
    print("no window:", gone)
    for t, want in (("on", "on"), ("not_yet", "not_on"), ("empty", "not_on"), ("part", "on")):
        g = [o for o in out if o["truth"] == t]
        if g:
            n, b = sum(o["said"] == want for o in g), sum(o["bright_only"] == want for o in g)
            print(f"{t:8} said '{want}': {n} of {len(g)} = {n / len(g):.3f}   bright-only rule: {b}   no answer: {sum(o['said'] == 'no answer' for o in g)}")
    for o in out:
        if o["truth"] != "part" and o["said"] != ("on" if o["truth"] == "on" else "not_on"):
            print("wrong:", {k: v for k, v in o.items() if k not in ("px", "clear")})
    with open(f"projects/G_data_centers/outputs/hg1_{use}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, "truth site building date said bright_only px clear vis spread ndvi red_blue swir_vis VV VH".split())
        w.writeheader()
        w.writerows(out)
