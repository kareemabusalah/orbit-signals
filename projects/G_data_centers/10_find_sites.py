"""Newest clear Planet picture of the promise sites that Epoch AI does not outline. Used only to draw outlines. Cached, never published.
Usage: 10_find_sites.py order | get"""
import datetime as dt
import importlib.util
import json
import os
import sys

from shapely.geometry import box, mapping, shape

s = importlib.util.spec_from_file_location("planet07", "projects/G_data_centers/07_planet.py")
P = importlib.util.module_from_spec(s)
s.loader.exec_module(P)
DIR = f"{P.CACHE}/sites"
# centre and half width in km. Places from public addresses; the wide ones are searched by eye.
SITES = {"Childress": (-100.0495, 34.3885, 1.6), "Harwood": (-96.9020, 47.0000, 3.5), "PantherCreek": (-75.8780, 40.8555, 1.5),
         "Wenatchee": (-120.2160, 47.4181, 1.0), "Dalton": (-84.9513, 34.7131, 0.8),
         # second look: the first Harwood picture cut the site off, and Dalton 4 is about 2 km from Dalton 1
         "Harwood2": (-96.8507, 46.9729, 1.8), "Dalton4": (-84.9513, 34.7000, 2.4),
         # Jamestown: substation between 26th and 27th Street SE, where 2671 Highway 20 SE must be. Lake Mariner: only to check the outlines of CB-1 and CB-2
         "Jamestown": (-98.6804, 47.0260, 1.2), "LakeMariner": (-78.6010, 43.3580, 0.9),
         # six parcels at Tyndall and Randolph Road, city notice PLN2025-0092. Wenatchee above already covers 624 Urban Industrial Way
         "MosesLake": (-119.2937, 47.1970, 0.6),
         # buildings with a standing date in the first half of 2027 (HG3): company site data (River Bend), permit registers and a directory (the rest), so wide boxes
         "Helios": (-100.8715, 33.7780, 3.0), "RiverBend": (-91.2995, 30.7279, 2.2), "Pecos": (-103.8008, 31.5335, 2.0),
         "BlackPearl": (-103.0726, 31.6895, 2.5), "Stingray": (-102.9889, 32.3676, 2.0)}


def square(x, y, k):
    return box(x - k / (111.32 * P.chips.np.cos(P.chips.np.radians(y))), y - k / 110.574, x + k / (111.32 * P.chips.np.cos(P.chips.np.radians(y))), y + k / 110.574)


def order(job):
    from planet import data_filter as F, order_request as q
    name, (x, y, k) = job
    path, a = f"{DIR}/{name}.json", square(x, y, k)
    if os.path.exists(path):
        return name, "had"
    flt = F.and_filter([F.date_range_filter("acquired", gte=dt.datetime(2026, 9, 15), lt=dt.datetime(2026, 11, 30)), F.range_filter("cloud_cover", lt=0.05),
                        F.string_in_filter("quality_category", ["standard"])])
    it = [i for i in P.client().data.search(["PSScene"], search_filter=flt, geometry=mapping(a), limit=300)
          if "assets.ortho_analytic_4b_sr:download" in i["_permissions"] and shape(i["geometry"]).covers(a)]
    if not it:
        return name, "no clear scene covers it"
    best = max(it, key=lambda i: i["properties"]["acquired"])["id"]
    o = P.client().orders.create_order(q.build_request("site picture", [q.product([best], "analytic_sr_udm2", "PSScene")], tools=[q.clip_tool(mapping(a))]))
    json.dump({"order": o["id"], "items": [best]}, open(path, "w"))
    return name, best


def get(job):
    name = job[0]
    if os.path.exists(f"{DIR}/{name}/complete"):
        return name, "done"
    if not os.path.exists(f"{DIR}/{name}.json"):
        return name, "not ordered"
    st = P.client().orders.get_order(json.load(open(f"{DIR}/{name}.json"))["order"])
    if st["state"] != "success":
        return name, st["state"]
    os.makedirs(f"{DIR}/{name}", exist_ok=True)
    for f in st["_links"]["results"]:
        if f["name"].endswith(".tif"):
            P.client().orders.download_asset(f["location"], directory=P.chips_path(f"sites/{name}"), overwrite=True, progress_bar=False)
    open(f"{DIR}/{name}/complete", "w").close()    # a download that was cut off leaves a broken file
    return name, "done"


if __name__ == "__main__":
    os.makedirs(DIR, exist_ok=True)
    for job in SITES.items():    # one at a time: parallel threads renew the login at once and break it
        print(*{"order": order, "get": get}[sys.argv[1]](job), flush=True)
