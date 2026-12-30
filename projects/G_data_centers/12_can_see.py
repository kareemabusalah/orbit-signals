"""Can the free-image rule see today's promise buildings? Newest free images only: no deciding date is read here."""
import csv
import importlib.util
import json
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np

s = importlib.util.spec_from_file_location("rule", "projects/G_data_centers/06_roof_rule.py")
R = importlib.util.module_from_spec(s)
s.loader.exec_module(R)
chips = R.chips
DATE = "2026-12-10"
SITES = ("Anthropic Barber Lake", "Anthropic Lake Mariner", "CoreWeave Ellendale ND", "CoreWeave Muskogee OK", "Microsoft-Nebius New Jersey")


def buildings():
    out = {}
    for f in json.load(open(f"{chips.HERE}/outputs/outlines.geojson"))["features"]:
        p, g = f["properties"], f["geometry"]
        if p["site"] in SITES:
            c = g["coordinates"]
            out.setdefault((p["site"], str(p["building"])), {"Polygon": lambda: c, "LineString": lambda: [c + c[:1]], "MultiPolygon": lambda: [r for q in c for r in q]}[g["type"]]())
    for f in json.load(open(f"{chips.HERE}/outputs/outlines_drawn.geojson"))["features"]:
        out[f["properties"]["site"], f["properties"]["building"]] = f["geometry"]["coordinates"]
    return out


def said(f):
    a = R.roof_on(f)
    if a is False and f.get("VV", -99) >= -1 and f.get("red_blue", 0) > 1.35:
        return "can't tell"
    return {True: "on", False: "not on", None: "no answer"}[a]


if __name__ == "__main__":
    chips.common.start()
    chips.ee.data.setDeadline(50000)
    jobs = [(dict(site=a, building=b, date=DATE, truth="today"), rings) for (a, b), rings in buildings().items()]
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(chips.fetch, jobs))
    out = []
    for r, _ in jobs:
        with np.errstate(all="ignore"):
            f = R.practice.features(np.load(f"{chips.CACHE}/{chips.key(r)}.npz"))
        out.append(dict(site=r["site"], building=r["building"], date=DATE, said=said(f), **{k: round(float(v), 2) for k, v in f.items()}))
        print({k: v for k, v in out[-1].items() if k != "date"})
    with open(f"{chips.HERE}/outputs/can_see.csv", "w", newline="") as h:
        w = csv.DictWriter(h, "site building date said px clear vis spread ndvi red_blue swir_vis VV VH".split())
        w.writeheader()
        w.writerows(out)
