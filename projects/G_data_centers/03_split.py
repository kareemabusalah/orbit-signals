"""HG1: the 30 + 30 test buildings, and practice buildings from sites that are not in the test. No image is opened here."""
import csv
import json

queue = list(csv.DictReader(open("projects/G_data_centers/outputs/hg1_queue.csv")))
F = json.load(open("projects/G_data_centers/outputs/outlines.geojson"))["features"]
known = {(f["properties"]["site"], str(f["properties"]["building"])) for f in F}
out, test_sites = [], set()
for truth in ("on", "not_yet"):
    used, n = {}, 0
    for r in (x for x in queue if x["truth"] == truth):
        if n < 30 and used.get(r["site"], 0) < 2 and (r["site"], r["building"]) in known:
            used[r["site"]] = used.get(r["site"], 0) + 1
            n += 1
            r["use"] = "test"
            test_sites.add(r["site"])
for r in queue:
    if "use" not in r:
        r["use"] = "practice" if r["site"] not in test_sites and (r["site"], r["building"]) in known else "unused"
with open("projects/G_data_centers/outputs/hg1_split.csv", "w", newline="") as f:
    w = csv.DictWriter(f, ["use", "truth", "order", "site", "building", "date"])
    w.writeheader()
    w.writerows(sorted(queue, key=lambda r: (r["use"] != "test", r["use"], r["truth"], int(r["order"]))))
for u in ("test", "practice", "unused"):
    print(u, {t: sum(r["use"] == u and r["truth"] == t for r in queue) for t in ("on", "not_yet")}, "sites", len({r["site"] for r in queue if r["use"] == u}))
print("practice sites:", sorted({r["site"] for r in queue if r["use"] == "practice"}))
