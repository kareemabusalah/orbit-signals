"""Numbered building outlines from Epoch AI's site pages (CC BY 4.0). Pages are cached. No satellite image is opened here."""
import csv
import html
import json
import os
import re
import time
import urllib.error
import urllib.request

PAGES = "data/datacenters/epoch/pages"
EXTRA = ["Anthropic Barber Lake", "Anthropic Lake Mariner", "Core42 Lake Mariner", "CoreWeave Ellendale ND", "CoreWeave Muskogee OK", "CoreWeave Dalton 1 & 2",
         "Microsoft-Nebius New Jersey"]  # sites of the main test: outlines only


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower().replace("&", "")).strip("-")


def page(name):
    path = f"{PAGES}/{slug(name)}.html"
    if not os.path.exists(path):
        req = urllib.request.Request("https://epoch.ai/data/ai-data-centers/directory/" + slug(name), headers={"User-Agent": "document-reader-script/1.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            text = r.read().decode("utf-8")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        time.sleep(0.5)
    return open(path, encoding="utf-8").read()


def plain(v):
    """The page stores every value as [0, value] or [1, list]."""
    kind, x = v
    if kind == 1:
        return [plain(a) for a in x]
    return {k: plain(a) for k, a in x.items()} if isinstance(x, dict) else x


def find(x):
    """The 'shapes' entry wherever it sits."""
    if isinstance(x, dict):
        if "shapes" in x:
            return plain(x["shapes"])
        x = list(x.values())
    if isinstance(x, list):
        for a in x:
            got = find(a)
            if got:
                return got
    return None


if __name__ == "__main__":
    os.makedirs(PAGES, exist_ok=True)
    queue = list(csv.DictReader(open("projects/G_data_centers/outputs/hg1_queue.csv")))
    out, have = [], {}
    for site in sorted({r["site"] for r in queue}) + EXTRA:
        try:
            text = page(site)
        except urllib.error.HTTPError as e:
            print("no page:", site, e.code)
            continue
        got = None
        for m in re.finditer(r'props="([^"]*)"', text):
            if "FeatureCollection" in m[1]:
                got = find(json.loads(html.unescape(m[1])))
        for f in (got or {}).get("features", []):
            p = f["properties"]
            if p.get("type") == "Building":
                out.append({"type": "Feature", "geometry": f["geometry"], "properties": {"site": site, "building": p.get("buildingNumber")}})
                have.setdefault(site, []).append(p.get("buildingNumber"))
    with open("projects/G_data_centers/outputs/outlines.geojson", "w") as f:
        json.dump({"type": "FeatureCollection", "features": out}, f)
    print(len(out), "outlines at", len(have), "sites")
    for truth in ("on", "not_yet"):
        r = [x for x in queue if x["truth"] == truth]
        miss = [(x["site"], x["building"]) for x in r if int(x["building"]) not in [int(b) for b in have.get(x["site"], []) if str(b).isdigit()]]
        print(truth, "with a numbered outline:", len(r) - len(miss), "of", len(r), "| missing:", miss)
    for s in EXTRA:
        print(s, sorted(map(str, have.get(s, []))))
