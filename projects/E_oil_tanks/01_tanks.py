"""Tank list for the Cushing roof test. Outlines only: no photo and no radar brightness is read here."""
import csv
import json
import math
import random
import sys

SRC, OUT = "data/oil/osm_cushing.json", "projects/E_oil_tanks/outputs/tanks.csv"
MIN_D, GAP, N = 60, 40, 60  # smallest diameter; clear ground wanted on the radar side; tanks drawn (all metres but N)


def circle(ring, lat0=35.95, lon0=-96.75):
    """Centre and diameter in metres on a local flat map, and how far the outline is from round."""
    k = 111320
    p = [((q["lon"] - lon0) * k * math.cos(math.radians(lat0)), (q["lat"] - lat0) * k) for q in ring]
    area = cx = cy = 0
    for (x1, y1), (x2, y2) in zip(p, p[1:]):
        c = x1 * y2 - x2 * y1
        area += c / 2
        cx += (x1 + x2) * c / 6
        cy += (y1 + y2) * c / 6
    cx, cy, d = cx / area, cy / area, 2 * math.sqrt(abs(area) / math.pi)
    r = [math.hypot(x - cx, y - cy) for x, y in p]
    return cx, cy, d, (max(r) - min(r)) / d


def clear_west(t, others):
    """Free ground to the west: the radar looks east, so tall things lean west onto what stands there."""
    gaps = [(t["x"] - t["d"] / 2) - (o["x"] + o["d"] / 2) for o in others
            if o is not t and o["x"] < t["x"] and abs(o["y"] - t["y"]) < (o["d"] + t["d"]) / 2]
    return min(gaps, default=999)


def demo():
    ring = [{"lon": -96.75 + 35 * math.cos(a) / (111320 * math.cos(math.radians(35.95))), "lat": 35.95 + 35 * math.sin(a) / 111320}
            for a in [i * math.pi / 32 for i in range(65)]]
    x, y, d, bad = circle(ring)
    assert abs(x) < 0.1 and abs(y) < 0.1 and abs(d - 70) < 0.3 and bad < 0.01
    a, b, c = dict(x=0, y=0, d=70), dict(x=100, y=0, d=70), dict(x=100, y=200, d=70)
    assert clear_west(b, [a, b, c]) == 30 and clear_west(c, [a, b, c]) == 999 and clear_west(a, [a, b, c]) == 999


if __name__ == "__main__":
    demo()
    if "demo" in sys.argv:
        sys.exit("self-check passed")
    T = []
    for e in json.load(open(SRC))["elements"]:
        x, y, d, bad = circle(e["geometry"])
        T.append(dict(osm=e["id"], x=x, y=y, d=d, bad=bad, lat=35.95 + y / 111320, lon=-96.75 + x / (111320 * math.cos(math.radians(35.95)))))
    for t in T:
        t["west"] = clear_west(t, T)
    big = [t for t in T if t["d"] >= MIN_D and t["bad"] < 0.05]
    ok = sorted([t for t in big if t["west"] >= GAP], key=lambda t: t["osm"])
    random.Random(0).shuffle(ok)
    print(len(T), "tanks,", len(big), "round and wide enough,", len(ok), "with clear ground to the west")
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("order osm lat lon diameter_m clear_west_m".split())
        for i, t in enumerate(ok, 1):
            w.writerow([i, t["osm"], f"{t['lat']:.6f}", f"{t['lon']:.6f}", f"{t['d']:.1f}", f"{t['west']:.0f}"])
    print("first", N, "in this order with a floating roof on the photos are the draw")
