"""Roof check by eye on Planet pictures. Readers see numbered pictures only: no site, date, company or answer.
Usage: 13_eye.py order | get | draw | score. Buildings: the 60 of HG1, never seen in a Planet picture before."""
import collections
import csv
import glob
import importlib.util
import json
import os
import random
import sys

import numpy as np

s = importlib.util.spec_from_file_location("planet07", "projects/G_data_centers/07_planet.py")
P = importlib.util.module_from_spec(s)
s.loader.exec_module(P)
P.CACHE += "/eye"
P.MARGIN = 150
OUT = f"{P.HERE}/outputs"
READERS = ("reader1", "reader2")


def groups():
    """{site_date: [case, ...]}. Cached, because the outlines come from saved web pages."""
    path = f"{P.CACHE}/places.json"
    if not os.path.exists(path):
        R = [r for r in P.chips.cases("test") if r["truth"] != "empty"]
        O = P.chips.outlines(sorted({r["site"] for r in R}))
        G = collections.defaultdict(list)
        for r in R:
            G[P.chips.re.sub(r"[^A-Za-z0-9]+", "-", f"{r['site']}_{r['date']}")].append(
                {k: r[k] for k in ("truth", "site", "building", "date")} | {"rings": O[r["site"], r["building"]]})
        json.dump(G, open(path, "w"))
    return json.load(open(path))


def draw(place, name, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import rasterio
    from rasterio.warp import transform_geom
    from rasterio.windows import from_bounds
    fig, ax = plt.subplots(2, 3, figsize=(13.5, 9))
    for a in ax.flat:
        a.axis("off")
    for k, i in enumerate(json.load(open(f"{P.CACHE}/{name}.json"))["items"]):
        f = [f for f in glob.glob(f"{P.CACHE}/{name}/{i}*SR*clip*.tif") if "udm" not in f]
        if not f:
            continue
        with rasterio.open(f[0]) as d:
            geo = transform_geom("EPSG:4326", d.crs, {"type": "MultiPolygon", "coordinates": [[q] for q in place["rings"]]})
            xy = np.array([p for q in geo["coordinates"] for r in q for p in r])
            w = from_bounds(*(xy.min(0) - P.MARGIN), *(xy.max(0) + P.MARGIN), d.transform).round_offsets().round_lengths()
            z = d.read([3, 2, 1], window=w, boundless=True, fill_value=0).transpose(1, 2, 0) / 1e4
            t = ~d.window_transform(w)
        seen = z[(z > 0).all(2)]
        lo, hi = np.percentile(seen, [2, 98]) if len(seen) else (0, 1)
        ax[0, k].imshow(np.clip(z / .5, 0, 1) ** .65)
        ax[1, k].imshow(np.clip((z - lo) / (hi - lo + 1e-6), 0, 1))
        for q in geo["coordinates"]:
            c = np.array([t * tuple(p) for p in q[0]])
            ax[0, k].plot(c[:, 0], c[:, 1], "c-", lw=1.2)
    fig.subplots_adjust(0, 0, 1, 1, .01, .01)
    fig.savefig(path, dpi=75)
    plt.close(fig)


if __name__ == "__main__":
    act = sys.argv[1]
    os.makedirs(f"{P.CACHE}/pictures", exist_ok=True)
    G = groups()
    if act in ("order", "get"):    # one at a time: parallel threads renew the login at once and break it
        got = collections.Counter()
        for job in sorted(G.items()):
            try:
                got[{"order": P.order, "get": P.get}[act](job)] += 1
            except Exception as e:
                got[f"error {job[0]}: {e!r}"[:200]] += 1
        print(len(G), "site-days:", dict(got))
        print(round(sum(P.area(g).area * 111.32 * 110.574 * np.cos(np.radians(g[0]["rings"][0][0][1])) * P.SCENES for g in G.values())), "km2 at most")
    cases = [(n, p) for n, g in sorted(G.items()) for p in g]
    random.Random(20261230).shuffle(cases)
    if act == "draw":
        for k, (n, p) in enumerate(cases, 1):
            if os.path.exists(f"{P.CACHE}/{n}/done"):
                draw(p, n, f"{P.CACHE}/pictures/{k:02}.jpg")
        print(len(glob.glob(f"{P.CACHE}/pictures/*.jpg")), "pictures of", len(cases))
    if act == "score":
        said = [{r["picture"].zfill(2): r["answer"] for r in csv.DictReader(open(f"{OUT}/eye_{x}.csv"))} for x in READERS]
        rows = []
        for k, (n, p) in enumerate(cases, 1):
            a, b = (x.get(f"{k:02}", "cant_tell") for x in said)
            rows.append(dict(picture=k, truth=p["truth"], site=p["site"], building=p["building"], date=p["date"], reader1=a, reader2=b, said=a if a == b else "cant_tell"))
        for t, want in (("on", "on"), ("not_yet", "not_on")):
            g = [r for r in rows if r["truth"] == t]
            print(t, {c: f"{sum(r[c] == want for r in g)} of {len(g)}" for c in ("said",) + READERS}, "cant_tell:", sum(r["said"] == "cant_tell" for r in g))
        print("readers agree:", sum(r["reader1"] == r["reader2"] for r in rows), "of", len(rows))
        with open(f"{OUT}/eye_scored.csv", "w", newline="") as f:
            w = csv.DictWriter(f, rows[0])
            w.writeheader()
            w.writerows(rows)
