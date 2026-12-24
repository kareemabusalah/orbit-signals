"""Leaves out winter dates with snow on the land, then works out the alignment gate again. No lake level is read.

The first run of 03_align.py stopped at its gate because of snow (PROTOCOL.md, Changes, 24 December 2026).
Its files are kept as alignment_first.csv and alignment_summary_first.json.

    python projects/B_reservoir_shadows/03b_snow.py
"""
import csv
import datetime as dt
import importlib.util
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import ee
import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("align", HERE / "03_align.py")
al = importlib.util.module_from_spec(spec)
spec.loader.exec_module(al)

MAX_SNOW = 0.15
NUM = ["dx", "dy", "dx_a", "dy_a", "dx_b", "dy_b", "dx_img", "dy_img"]


def snow_shares(ids):
    """Share of land under snow per date: snow index above 0.4 and near infrared above 0.11 (the usual snow test)."""
    box = ee.Geometry.Rectangle([-111.4, 37.0, -110.9, 37.35])
    land = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("occurrence").unmask(0).lt(1)
    rows = []
    for date, i in ids.items():
        im = ee.Image("COPERNICUS/S2_HARMONIZED/" + i)
        snow = im.normalizedDifference(["B3", "B11"]).gt(0.4).And(im.select("B8").gt(1100)).updateMask(land)
        rows.append(ee.Feature(None, {"date": date, "snow": snow.reduceRegion(ee.Reducer.mean(), box, 200).values().get(0)}))
    return {f["properties"]["date"]: f["properties"]["snow"] for f in ee.FeatureCollection(rows).getInfo()["features"]}


def apply(rows, snow):
    """Rows of snowy dates are no longer accepted. Everything else stays as it was."""
    return [dict(r, accepted=r["accepted"] and snow[r["date"]] < MAX_SNOW) for r in rows]


def summary(rows, az):
    """The same numbers and the same gate as 03_align.py."""
    ref = {(r["square_x"], r["square_y"]): r for r in rows if r["date"] == al.REFERENCE}
    cross = []
    for r, a in zip(rows, az):
        b = ref[r["square_x"], r["square_y"]]
        if r["accepted"] and b["accepted"] and r["date"] != al.REFERENCE and r["dx_img"] != "":
            assert max(abs(r["dx_img"]), abs(r["dy_img"])) <= al.REACH, "image check outside its own search"
            cross.append((r["dx"] - b["dx"] - r["dx_img"]) * np.sin(np.radians(a)) + (r["dy"] - b["dy"] - r["dy_img"]) * np.cos(np.radians(a)))
    h, c = al.half_m(rows, az), float(np.sqrt(np.mean(np.square(cross))))
    n, k = sum(r["use"] for r in rows), sum(r["accepted"] for r in rows)
    return dict(half_m=h, cross_m=c, s_align_m=float(max(h, c / np.sqrt(2))), accepted_share=k / n, rows=len(rows), rows_use=n,
                accepted=k, cross_rows=len(cross), gate=bool(k / n >= 0.80 and c <= 2.0))


def check():
    base = dict(square_x=0, square_y=0, use=True, accepted=True, dx=1., dy=4., dx_a=1., dy_a=4., dx_b=1., dy_b=4., dx_img=0., dy_img=0.)
    rows = [dict(base, date=al.REFERENCE)] + [dict(base, date=f"d{i}") for i in range(9)] + [dict(base, date="snowy", dy_img=25.)]
    snow = {r["date"]: 0.4 if r["date"] == "snowy" else 0.12 for r in rows}
    assert not summary(rows, [180.] * 11)["gate"] and summary(apply(rows, snow), [180.] * 11)["gate"]
    assert sum(r["accepted"] for r in apply(rows, snow)) == 10
    assert not summary(apply(rows, {d: 0.4 if d > "d3" else 0 for d in snow}), [180.] * 11)["gate"]      # too many dates lost
    print("self-check passed")


def main():
    first, first_sum = al.OUT / "alignment_first.csv", al.OUT / "alignment_summary_first.json"
    if not first.exists():
        (al.OUT / "alignment.csv").rename(first)
        (al.OUT / "alignment_summary.json").rename(first_sum)
    rows = [{k: float(v) if k in NUM and v else v == "True" if k in ("use", "accepted") else v for k, v in r.items()}
            for r in al.read_csv("alignment_first.csv")]
    sc = al.read_csv("series_scenes.csv")
    when = {r["date"]: dt.datetime.fromisoformat(r["time_utc"]).replace(tzinfo=dt.timezone.utc) for r in sc}
    az = [al.sp.sun(when[r["date"]], int(r["square_x"]) + al.sp.SIDE / 2, int(r["square_y"]) - al.sp.SIDE / 2)[1] for r in rows]
    assert abs(json.loads(first_sum.read_text())["half_m"] - al.half_m(rows, az)) < 0.002, "the first run is not reproduced"
    al.common.start()
    snow = snow_shares({r["date"]: r["id"] for r in sc})
    with open(al.OUT / "snow.csv", "w", newline="") as f:
        csv.writer(f).writerows([["date", "snow_share", "left_out"]] + [[d, f"{s:.4f}", s >= MAX_SNOW] for d, s in sorted(snow.items())])
    new = apply(rows, snow)
    with open(al.OUT / "alignment.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(new[0]))
        w.writeheader()
        w.writerows(new)
    s = summary(new, az)
    (al.OUT / "alignment_summary.json").write_text(json.dumps(s, indent=1))
    print("left out:", [d for d, v in sorted(snow.items()) if v >= MAX_SNOW], "\n", s)


if __name__ == "__main__":
    check()
    if "check" not in sys.argv:
        main()
