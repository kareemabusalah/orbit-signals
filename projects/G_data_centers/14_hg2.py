"""The main test (HG2): is the roof on six months before the due date? Rules: PROTOCOL.md.
Usage: 14_hg2.py order | get | draw | score.   draw mixes the promise pictures with 24 buildings of the blind check, so that readers cannot tell them apart."""
import csv
import glob
import importlib.util
import json
import os
import random
import sys

s = importlib.util.spec_from_file_location("eye13", "projects/G_data_centers/13_eye.py")
E = importlib.util.module_from_spec(s)
s.loader.exec_module(E)
P, OUT = E.P, E.OUT
EYE, HERE = P.CACHE, P.CACHE[:-len("/eye")] + "/hg2"
# case in cases.csv: (deciding date, buildings that must all give the same answer). Site names as in the outline files.
M, K, C, H = "Anthropic Lake Mariner", "Core42 Lake Mariner", "Childress", "Harwood"
SOUTH = [(C, "Horizon 1 or 2, west"), (C, "Horizon 1 or 2, east")]
NORTH = [(C, "Horizon 3 or 4, west"), (C, "Horizon 3 or 4, east")]
CASES = {"Jamestown HPC, full capacity": ("2023-06-30", [("Jamestown", "Jamestown HPC")]),
         "CB-2": ("2024-12-31", [(K, "2")]), "CB-3": ("2025-12-31", [(M, "1")]), "CB-5": ("2026-06-30", [(M, "3")]),
         "Barber Lake Phase I": ("2026-03-31", [("Anthropic Barber Lake", "1")]), "Vineland, first capacity": ("2025-03-31", [("Microsoft-Nebius New Jersey", "1")]),
         "Horizon 1": ("2025-06-30", SOUTH), "Horizon 2": ("2026-06-30", SOUTH), "Horizon 3": ("2026-06-30", NORTH), "Horizon 4": ("2026-06-30", NORTH),
         "Moses Lake": ("2026-06-30", [("Moses Lake", "new building")]), "Wenatchee": ("2026-06-30", [("Wenatchee", "building site, state parcel 93700000002")]),
         "Polaris Forge 1 B1, first 50 MW": ("2025-06-30", [("CoreWeave Ellendale ND", "1")]), "Polaris Forge 1 B2, first 75 MW": ("2026-01-31", [("CoreWeave Ellendale ND", "2")]),
         "Polaris Forge 2, first capacity": ("2026-06-30", [(H, "Polaris Forge 2, north"), (H, "Polaris Forge 2, south")]), "Dalton 4, first capacity": ("2026-06-30", [("Dalton", "Dalton 4, likely")]),
         "Muskogee B1": ("2026-06-30", [("CoreWeave Muskogee OK", "1")]), "CB-4": ("2026-06-30", [(M, "2")])}


def rings():
    """{(site, building): [outer ring, ...]}"""
    out = {}
    for f in ("outlines", "outlines_drawn"):
        for x in json.load(open(f"{OUT}/{f}.geojson"))["features"]:
            g = x["geometry"]
            out[x["properties"]["site"], str(x["properties"]["building"])] = [q[0] for q in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"])]
    return out


def groups():
    R, G = rings(), {}
    for date, B in CASES.values():
        for site, b in B:
            g = G.setdefault(P.chips.re.sub(r"[^A-Za-z0-9]+", "-", f"{site}_{date}"), [])
            p = dict(site=site, building=b, date=date, rings=R[site, b])
            if p not in g:
                g.append(p)
    return G


def pictures():
    """Numbered list: promise pictures and 12 buildings with a roof and 12 without from the blind check, shuffled."""
    a = [dict(p, place=n, cache=HERE, truth="") for n, g in sorted(groups().items()) for p in g]
    P.CACHE = EYE
    old = [dict(p, place=n, cache=EYE) for n, g in sorted(E.groups().items()) for p in g if os.path.exists(f"{EYE}/{n}/done")]
    r = random.Random(20270101)
    b = [x for t in ("on", "not_yet") for x in r.sample([p for p in old if p["truth"] == t], 12)]
    r.shuffle(z := a + b)
    return z


def result(answer, late):
    """answer: {case: on | not_on | cant_tell}, late: {case: bool}. Marks of HG2."""
    use = [c for c in late if answer[c] != "cant_tell"]
    flag = {c: answer[c] == "not_on" for c in use}
    L, T = [c for c in use if late[c]], [c for c in use if not late[c]]
    caught, wrong = sum(flag[c] for c in L), sum(flag[c] for c in T)
    brier = base = 0
    for c in use:
        rest = [x for x in use if x != c]
        same = [x for x in rest if flag[x] == flag[c]]
        brier += ((sum(late[x] for x in same) + 1) / (len(same) + 2) - late[c]) ** 2 / len(use)
        base += (sum(late[x] for x in rest) / len(rest) - late[c]) ** 2 / len(use)
    ok = [caught >= 0.6 * len(L), wrong <= 0.25 * len(T), brier < base]
    return dict(late=len(L), caught=caught, on_time=len(T), flagged_wrongly=wrong, brier=round(brier, 3), usual_rate=round(base, 3), left_out=[c for c in late if c not in use], marks=ok,
                verdict="not decided" if len(L) < 10 else "pass" if all(ok) else "fail")


def check():
    late = {i: i < 12 for i in range(18)}
    good = result({i: "not_on" if i < 10 or i == 17 else "on" for i in range(18)}, late)
    assert good["verdict"] == "pass" and (good["caught"], good["flagged_wrongly"]) == (10, 1)
    assert result({i: "not_on" for i in range(18)}, late)["verdict"] == "fail"                     # always saying late must not pass
    assert result({i: "cant_tell" if i < 3 else "not_on" if i < 12 else "on" for i in range(18)}, late)["verdict"] == "not decided"


if __name__ == "__main__":
    check()
    act = sys.argv[1]
    if act in ("order", "get"):
        assert os.path.exists(f"{HERE}/LOCK"), "the last rules are not public yet"
        P.CACHE = HERE
        for job in sorted(groups().items()):                            # one at a time: parallel threads break the login
            print(job[0], {"order": P.order, "get": P.get}[act](job), flush=True)
    if act == "draw":
        os.makedirs(f"{HERE}/pictures", exist_ok=True)
        for k, p in enumerate(pictures(), 1):
            P.CACHE = p["cache"]
            if os.path.exists(f"{P.CACHE}/{p['place']}/done"):
                E.draw(p, p["place"], f"{HERE}/pictures/{k:02}.jpg")
        print(len(glob.glob(f"{HERE}/pictures/*.jpg")), "pictures of", len(pictures()))
    if act == "score":
        said = [{r["picture"].zfill(2): r["answer"] for r in csv.DictReader(open(f"{OUT}/hg2_{x}.csv"))} for x in E.READERS]
        Z = [dict(p, picture=k, reader1=said[0].get(f"{k:02}", "cant_tell"), reader2=said[1].get(f"{k:02}", "cant_tell")) for k, p in enumerate(pictures(), 1)]
        for z in Z:
            z["said"] = z["reader1"] if z["reader1"] == z["reader2"] else "cant_tell"
        for t, w in (("on", "on"), ("not_yet", "not_on")):
            g = [z["said"] == w for z in Z if z["truth"] == t]
            print("known buildings,", t, sum(g), "of", len(g), "right")
        by = {(z["site"], z["building"], z["date"]): z["said"] for z in Z if not z["truth"]}
        ans = {}
        for c, (d, B) in CASES.items():
            v = {by[s, b, d] for s, b in B}
            ans[c] = v.pop() if len(v) == 1 else "cant_tell"
        state = {r["case"]: r["state_1_jan"] for r in csv.DictReader(open("data/datacenters/cases.csv", encoding="utf-8"))}
        late = {c: state[c] != "on_time" for c in CASES}
        for c in CASES:
            print(f"{c:36s} {CASES[c][0]} {ans[c]:10s} {'late' if late[c] else 'on time'}")
        out = {"HG2": result(ans, late), "without Moses Lake and Wenatchee": result(ans, {c: v for c, v in late.items() if c not in ("Moses Lake", "Wenatchee")})}
        for k, v in out.items():
            print(k, v)
        json.dump(dict(out, answers=ans, late=late), open(f"{OUT}/hg2_result.json", "w"), indent=1)
