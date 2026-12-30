"""Small PlanetScope windows (3 m, surface reflectance) for the roof check. One order per site and day, clipped to the outlines.
Images stay in the git-ignored cache. Usage: 07_planet.py practice|test order [limit] ; 07_planet.py practice|test get
"test" is refused until RULE_LOCKED_PLANET.txt exists. Sign in once with: planet auth login."""
import csv
import datetime as dt
import importlib.util
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from shapely.geometry import MultiPolygon, Polygon, box, mapping, shape
from shapely.ops import unary_union

HERE = "projects/G_data_centers"
CACHE = f"{HERE}/outputs/cache/planet"
LOCK = f"{HERE}/RULE_LOCKED_PLANET.txt"
SKIP = ("China", "Huawei", "VNET", "Envision")  # tall, tightly packed buildings, unlike the US ones
DAYS, SCENES, MARGIN = 15, 3, 60
s = importlib.util.spec_from_file_location("chips", f"{HERE}/04_chips.py")
chips = importlib.util.module_from_spec(s)
s.loader.exec_module(chips)
local = threading.local()


def client():
    from planet import Planet
    if not hasattr(local, "pl"):
        local.pl = Planet()
    return local.pl


def rows(use):
    if use == "test":
        return list(csv.DictReader(open(f"{HERE}/outputs/hg1p_test.csv")))
    return [r for r in chips.cases("practice") if r["truth"] != "empty" and not r["site"].startswith(SKIP)]


def places(use):
    """{site_date: [{truth, site, building, date, rings}, ...]}: every building and its moved outline on empty land. Cached."""
    path = f"{CACHE}/{use}_places.json"
    if not os.path.exists(path):
        R = rows(use)
        O = chips.outlines(sorted({r["site"] for r in R}))
        chips.common.start()
        R = [r for r in R if (r["site"], r["building"]) in O]
        with ThreadPoolExecutor(6) as ex:
            E = list(ex.map(lambda r: chips.empty_place(O[r["site"], r["building"]]) if r["truth"] != "part" else None, R))
        out = {}
        for r, e in zip(R, E):
            g = out.setdefault(chips.re.sub(r"[^A-Za-z0-9]+", "-", f"{r['site']}_{r['date']}"), [])
            keep = {k: r[k] for k in ("truth", "site", "building", "date")}
            g.append(keep | {"rings": O[r["site"], r["building"]]})
            if e:
                g.append(keep | {"truth": "empty", "rings": e})
        json.dump(out, open(path, "w"))
    return json.load(open(path))


def area(group):
    """Boxes MARGIN metres around each outline, joined."""
    B = []
    for p in group:
        x0, y0, x1, y1 = MultiPolygon([Polygon(q) for q in p["rings"]]).bounds
        dy = MARGIN / 110574
        dx = MARGIN / (111320 * chips.np.cos(chips.np.radians(y0)))
        B.append(box(x0 - dx, y0 - dy, x1 + dx, y1 + dy))
    return unary_union(B)


def pick(group):
    """Up to SCENES scenes on different days, nearest to the date first, that cover the whole area."""
    from planet import data_filter as F
    day, a = dt.datetime.fromisoformat(group[0]["date"]), area(group)
    flt = F.and_filter([F.date_range_filter("acquired", gte=day - dt.timedelta(DAYS), lt=day + dt.timedelta(DAYS + 1)),
                        F.range_filter("cloud_cover", lt=0.3), F.string_in_filter("quality_category", ["standard"])])
    best = {}
    for i in client().data.search(["PSScene"], search_filter=flt, geometry=mapping(a.envelope), limit=500):
        if "assets.ortho_analytic_4b_sr:download" in i["_permissions"] and shape(i["geometry"]).covers(a):
            d, p = i["properties"]["acquired"][:10], i["properties"]
            score = (abs((dt.datetime.fromisoformat(d) - day).days) + 20 * p["cloud_cover"], p["view_angle"])
            if d not in best or score < best[d][0]:
                best[d] = (score, i["id"])
    return [i for _, i in sorted(best.values())[:SCENES]]


def order(job):
    from planet import order_request as q
    name, group = job
    path = f"{CACHE}/{name}.json"
    if os.path.exists(path):
        return "had"
    ids = pick(group)
    if not ids:
        json.dump({"order": None, "items": []}, open(path, "w"))
        return "no scene: " + name
    req = q.build_request("roof check", [q.product(ids, "analytic_sr_udm2", "PSScene")],
                          tools=[q.clip_tool(mapping(area(group)))])
    o = client().orders.create_order(req)
    json.dump({"order": o["id"], "items": ids}, open(path, "w"))
    return "ordered"


def get(job):
    name, _ = job
    path = f"{CACHE}/{name}.json"
    if not os.path.exists(path):
        return "not ordered"
    o = json.load(open(path))
    if not o["order"]:
        return "no scene"
    if os.path.exists(f"{CACHE}/{name}/done"):
        return "done"
    state = client().orders.get_order(o["order"])
    if state["state"] not in ("success", "partial"):
        return state["state"] + (" " + name + str(state.get("last_message")) if state["state"] == "failed" else "")
    os.makedirs(f"{CACHE}/{name}", exist_ok=True)
    for f in state["_links"]["results"]:
        if f["name"].endswith(".tif"):
            client().orders.download_asset(f["location"], directory=chips_path(name), overwrite=True, progress_bar=False)
    open(f"{CACHE}/{name}/done", "w").close()
    return "done"


def chips_path(name):
    from pathlib import Path
    return Path(f"{CACHE}/{name}")


if __name__ == "__main__":
    use, act = sys.argv[1:3]
    assert use == "practice" or os.path.exists(LOCK), "the Planet rule is not locked yet"
    os.makedirs(CACHE, exist_ok=True)
    G = places(use)
    jobs = sorted(G.items())
    if act == "order" and len(sys.argv) > 3:
        jobs = jobs[:int(sys.argv[3])]
    t = time.time()

    def safe(j):
        try:
            return {"order": order, "get": get}[act](j)
        except Exception as e:
            return f"error {j[0]}: {e!r}"[:300]

    with ThreadPoolExecutor(4) as ex:
        got = list(ex.map(safe, jobs))
    count = {g: got.count(g) for g in sorted(set(got))}
    print(use, act, count, "of", len(G), "site-days", f"{time.time() - t:.0f} s")
    km2 = sum(area(g).area * 111.32 * 110.574 * chips.np.cos(chips.np.radians(area(g).centroid.y)) * SCENES for _, g in G.items())
    print(f"at most {km2:.0f} km2 for all of them")
