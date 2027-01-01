"""Raw PlanetScope frames over the Organ Mountains, New Mexico, with their own camera files (RPC). Images stay in the git-ignored cache.
Usage: 01_frames.py order | get. The three test frames are refused until outputs/cache/LOCK exists. Sign in once with: planet auth login."""
import json
import os
import sys

HERE = "projects/H_geometry"
CACHE = f"{HERE}/outputs/cache"
PRACTICE = ["20261123_174930_83_256e"]                                                       # looks 3.9 degrees east
TEST = ["20261127_183053_75_253b", "20261127_184823_17_250a", "20261104_184046_23_251d"]     # 0.8, 7.2 and 10 degrees west


def run(pl, scene, act):
    from planet import order_request as q
    import pathlib
    note, folder = f"{CACHE}/{scene}.json", f"{CACHE}/{scene}"
    if act == "order":
        if os.path.exists(note):
            return "had"
        o = pl.orders.create_order(q.build_request("raw frame", [q.product([scene], "basic_analytic_udm2", "PSScene")]))
        json.dump({"order": o["id"]}, open(note, "w"))
        return "ordered"
    if os.path.exists(f"{folder}/complete"):
        return "done"
    st = pl.orders.get_order(json.load(open(note))["order"])
    if st["state"] != "success":
        return st["state"]
    os.makedirs(folder, exist_ok=True)
    for f in st["_links"]["results"]:
        if not f["name"].endswith("manifest.json"):
            pl.orders.download_asset(f["location"], directory=pathlib.Path(folder), overwrite=True, progress_bar=False)
    open(f"{folder}/complete", "w").close()
    return "done"


if __name__ == "__main__":
    from planet import Planet
    os.makedirs(CACHE, exist_ok=True)
    pl, act = Planet(), sys.argv[1]
    for s in PRACTICE + TEST:                       # one at a time: parallel threads break the login
        if act == "get" and s in TEST and not os.path.exists(f"{CACHE}/LOCK"):
            print(s, "waits for the published mark")
            continue
        print(s, run(pl, s, act), flush=True)
