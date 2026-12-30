"""The Planet rule: is the roof on? And its score. Usage: 09_planet_rule.py practice|test."""
import csv
import importlib.util
import os
import sys

import numpy as np


def load(name):
    s = importlib.util.spec_from_file_location(name[3:-3], f"projects/G_data_centers/{name}")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def planet_on(f):
    """f: medians from Planet. A finished roof is much brighter than the ground beside it nearly everywhere, or it is grey and busy with cooling units."""
    bright = f["in_out"] >= 1.5 and f["vis"] >= 0.28 and f["share"] >= 0.8
    busy = f["rough"] >= 0.06 and f["spread"] >= 0.7 and f["red_blue"] <= 1.35 and f["ndvi"] <= 0.15
    return bool(bright or busy)


if __name__ == "__main__":
    assert planet_on(dict(share=1, in_out=2, vis=.5, rough=.01, spread=.1, red_blue=1.7, ndvi=0)) and not planet_on(dict(share=0, in_out=1.3, vis=.2, rough=.03, spread=.3, red_blue=1.2, ndvi=0))
    look, free = load("08_planet_look.py"), load("06_roof_rule.py")
    use, out = sys.argv[1], []
    for name, group in look.P.places(use).items():
        for p in group:
            sc = look.scenes(name, p)
            f = look.features(sc) if sc else None
            path = f"{free.chips.CACHE}/{free.chips.key(p)}.npz"
            with np.errstate(all="ignore"):
                g = free.roof_on(free.practice.features(np.load(path))) if os.path.exists(path) else None
            said = planet_on(f) if f else g
            out.append(dict(truth=p["truth"], site=p["site"], building=p["building"], date=p["date"], source="planet" if f else "free", said=said, free_rule=g,
                            **({k: round(v, 3) for k, v in f.items()} if f else {})))
    word = {True: "on", False: "not_on", None: "no answer"}
    for t, want in (("on", True), ("not_yet", False), ("empty", False), ("part", False)):
        a = [o for o in out if o["truth"] == t]
        if a:
            n = sum(o["said"] is want for o in a)
            print(f"{t:8} said '{word[want]}': {n} of {len(a)} = {n / len(a):.3f}   free rule: {sum(o['free_rule'] is want for o in a)}   used free: {sum(o['source'] == 'free' for o in a)}")
    for o in out:
        if o["said"] is not (o["truth"] == "on"):
            print("wrong:", {k: v for k, v in o.items() if k not in ("edge", "dark_ring")})
    if use == "test":
        a = [o for o in out if "Abilene" in o["site"] and o["truth"] == "on"]
        print("Abilene roofs:", [(o["building"], o["date"], word[o["said"]], o["source"], o.get("vis"), o.get("in_out"), o.get("red_blue"), "free rule", word[o["free_rule"]]) for o in a])
    for o in out:
        o["said"], o["free_rule"] = word[o["said"]], word[o["free_rule"]]
    with open(f"projects/G_data_centers/outputs/hg1p_{use}_scored.csv", "w", newline="") as f:
        w = csv.DictWriter(f, "truth site building date source said free_rule vis spread red_blue ndvi share in_out dark_ring edge rough n".split())
        w.writeheader()
        w.writerows(out)
