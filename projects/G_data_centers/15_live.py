"""Live predictions (HG3): buildings with a standing promise for the first half of 2027. Rules: PROTOCOL.md.
Usage: 15_live.py order | get | draw | rows.   rows prints the ledger lines from the readers' answers in outputs/live_reader1.csv and live_reader2.csv."""
import csv
import importlib.util
import json
import os
import random
import sys

s = importlib.util.spec_from_file_location("hg2", "projects/G_data_centers/14_hg2.py")
H = importlib.util.module_from_spec(s)
s.loader.exec_module(H)
P, E, OUT = H.P, H.E, H.OUT
HERE = P.CACHE[:-len("/eye")] + "/live" if P.CACHE.endswith("/eye") else "projects/G_data_centers/outputs/cache/planet/live"
EYE = "projects/G_data_centers/outputs/cache/planet/eye"
NEW = "2026-11-24"                                       # middle of the newest pictures Planet has released: 9 November to 1 December 2026
# drawn on pictures of late November 2026: (UTM zone, x0, y0, corners in km from there). River Bend is Epoch AI's outline, as a box turned like the building.
DRAWN = {("Helios", "building 2, likely"): (32614, 323652, 3736050, [(3.895, 2.965), (4.375, 2.965), (4.375, 3.062), (3.895, 3.062)]),
         ("River Bend", "building 1"): (32615, 660576, 3398442, [(.604, .655), (.735, .523), (.977, .770), (.850, .902)]),
         ("Pecos", "new building"): (32613, 611820, 3487326, [(2.180, 1.560), (2.312, 1.560), (2.312, 1.905), (2.180, 1.905)]),
         ("Stingray", "new building"): (32613, 687174, 3580917, [(2.235, 2.088), (2.655, 2.088), (2.655, 2.140), (2.235, 2.140)])}
# id: (company, what, last day of the standing promise, middle date of the pictures, buildings that must agree, source of the date)
CASES = {"G-01": ("IREN", "Childress Horizon 2", "2027-02-28", "2026-08-31", H.SOUTH, "IREN 2026-11-05: January 2027, may extend to the end of February"),
         "G-02": ("IREN", "Childress Horizon 3", "2027-02-28", "2026-08-31", H.NORTH, "IREN 2026-11-05: January 2027, may extend to the end of February"),
         "G-03": ("IREN", "Childress Horizon 4", "2027-02-28", "2026-08-31", H.NORTH, "IREN 2026-11-05: January 2027, may extend to the end of February"),
         "G-04": ("TeraWulf", "Lake Mariner CB-5", "2027-03-31", "2026-09-30", [(H.M, "3")], "TeraWulf 2026-12-16: by the end of the first quarter of 2027"),
         "G-05": ("Cipher", "Barber Lake Phase I, all halls", "2027-03-31", "2026-09-30", [("Anthropic Barber Lake", "1")], "Cipher, autumn 2026: halls from the fourth quarter of 2026 through the first quarter of 2027"),
         "G-06": ("Galaxy", "Helios Phase II, first hall", "2027-06-30", NEW, [("Helios", "building 2, likely")], "Galaxy 2026-10-27: deliveries begin in the second quarter of 2027"),
         "G-07": ("Hut 8", "River Bend, first hall", "2027-06-30", NEW, [("River Bend", "building 1")], "Hut 8 2026-11-04: second quarter of 2027"),
         "G-08": ("Core Scientific", "Pecos, first delivery to AMD", "2027-06-30", NEW, [("Pecos", "new building")], "Core Scientific 2026-11-05: first half of 2027"),
         "G-09": ("Cipher", "Stingray, first delivery", "2027-06-30", NEW, [("Stingray", "new building")], "Cipher website, read 2027-01-01: first half of 2027")}
CHANCE, USUAL = {"on": .45, "not_on": .80, "cant_tell": .60}, .60


def rings():
    from pyproj import Transformer
    R = H.rings()
    for k, (z, x0, y0, c) in DRAWN.items():
        t = Transformer.from_crs(z, 4326, always_xy=True)
        R[k] = [[list(t.transform(x0 + 1e3 * x, y0 + 1e3 * y)) for x, y in c + c[:1]]]
    return R


def groups():
    R, G = rings(), {}
    for _, _, _, date, B, _ in CASES.values():
        for site, b in B:
            g = G.setdefault(P.chips.re.sub(r"[^A-Za-z0-9]+", "-", f"{site}_{date}"), [])
            p = dict(site=site, building=b, date=date, rings=R[site, b])
            if p not in g:
                g.append(p)
    return G


def pictures():
    """The promise pictures and 12 buildings of the blind check that HG2 did not use, shuffled."""
    a = [dict(p, place=n, cache=HERE, truth="") for n, g in sorted(groups().items()) for p in g]
    used = {(p["site"], p["building"], p["date"]) for p in H.pictures() if p["truth"]}
    P.CACHE = EYE
    old = [dict(p, place=n, cache=EYE) for n, g in sorted(E.groups().items()) for p in g if os.path.exists(f"{EYE}/{n}/done") and (p["site"], p["building"], p["date"]) not in used]
    r = random.Random(20270102)
    z = a + [x for t in ("on", "not_yet") for x in r.sample([p for p in old if p["truth"] == t], 6)]
    r.shuffle(z)
    return z


def answers():
    S = [{r["picture"].zfill(2): r["answer"] for r in csv.DictReader(open(f"{OUT}/live_{x}.csv"))} for x in E.READERS]
    Z = [(f"{k:02}", p) for k, p in enumerate(pictures(), 1)]
    both = {k: S[0].get(k, "cant_tell") if S[0].get(k) == S[1].get(k) else "cant_tell" for k, _ in Z}
    for t, w in (("on", "on"), ("not_yet", "not_on")):
        print("known buildings,", t, sum(both[k] == w for k, p in Z if p["truth"] == t), "of 6 right")
    by = {(p["site"], p["building"], p["date"]): both[k] for k, p in Z if not p["truth"]}
    out = {}
    for c, (_, _, _, date, B, _) in CASES.items():
        v = {by[q, b, date] for q, b in B}
        out[c] = v.pop() if len(v) == 1 else "cant_tell"
    return out


if __name__ == "__main__":
    act = sys.argv[1]
    os.makedirs(f"{HERE}/pictures", exist_ok=True)
    if act in ("order", "get"):
        assert os.path.exists(f"{HERE}/LOCK"), "the rules are not public yet"
        for job in sorted(groups().items()):
            P.CACHE = HERE
            print(job[0], {"order": P.order, "get": P.get}[act](job), flush=True)
    if act == "draw":
        Z, n = pictures(), 0
        for k, p in enumerate(Z, 1):
            P.CACHE = p["cache"]
            if os.path.exists(f"{P.CACHE}/{p['place']}/done"):
                E.draw(p, p["place"], f"{HERE}/pictures/{k:02}.jpg")
                n += 1
        print(n, "pictures of", len(Z))
    if act == "rows":
        import datetime as dt
        now, w = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), csv.writer(sys.stdout, lineterminator="\n")
        for c, a in answers().items():
            co, what, due, date, _, src = CASES[c]
            w.writerow([c, now, "G", co, f"{what}: not delivered by the end of the period", "yes or no", due, due, "The company's own words on delivery, acceptance or readiness for service", "binary", "", "", "",
                        CHANCE[a], USUAL, date, "roof-by-eye", "", "", "", "", f"Roof on pictures of about that date: {a}. Promise: {src}."])
