"""Can free Sentinel-1 radar see a lot fill with vehicles? Kentucky Speedway, 2018-2024.

Known history (press): lots empty before spring 2021; thousands of unfinished Ford trucks from
about May 2021; refilled in 2022; mostly cleared by 10 Jan 2023.
The lot area is chosen from ONE contrast only (Jun-Aug 2021 against Jun-Aug 2019). The 2022
refill and the 2023 clear-out are not used to choose it, so they are a fair check.
"""
import csv
import datetime as dt
import statistics as st
import sys
import urllib.request

import ee

ee.Initialize(project="orbit-signals")
OUT = sys.argv[1]
C = ee.Geometry.Point([-84.9169, 38.7117])
box = C.buffer(1500).bounds()

s1 = (ee.ImageCollection("COPERNICUS/S1_GRD_FLOAT").filterBounds(C)
      .filter(ee.Filter.eq("instrumentMode", "IW"))
      .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
      .filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING")))
orbits = s1.aggregate_histogram("relativeOrbitNumber_start").getInfo()
orbit = int(float(max(orbits, key=orbits.get)))
s1 = s1.filter(ee.Filter.eq("relativeOrbitNumber_start", orbit))
print("orbits", orbits, "using", orbit, "scenes", s1.size().getInfo())


def summer(y):
    return s1.filterDate(f"{y}-06-01", f"{y}-09-01").select("VV").mean()


ratio = summer(2021).divide(summer(2019)).log10().multiply(10).rename("dB")
imperv = ee.Image("ESA/WorldCover/v200/2021").select("Map").eq(50)
grown = ratio.gt(3).And(ratio.focalMedian(1.5).gt(3)).selfMask()
lot = grown.clip(box).reduceToVectors(geometry=box, scale=10, maxPixels=1e8)
lot = lot.map(lambda f: f.set("a", f.geometry().area(1))).sort("a", False)
top = lot.limit(3)
print("largest changed patches (ha):", [round(a / 1e4, 1) for a in top.aggregate_array("a").getInfo()])
area = top.geometry()

# Control: everything else in the box that did not change (|dB| < 1), same scenes.
ctrl = ratio.abs().lt(1).selfMask()


def feat(im):
    a = im.select("VV").reduceRegion(ee.Reducer.mean(), area, 10).get("VV")
    b = im.select("VV").updateMask(ctrl).reduceRegion(ee.Reducer.mean(), box, 20, maxPixels=1e8).get("VV")
    return ee.Feature(None, {"t": im.date().millis(), "lot": a, "ctrl": b})


rows = s1.filterDate("2018-01-01", "2024-07-01").map(feat).getInfo()["features"]
rows = [(dt.datetime.fromtimestamp(f["properties"]["t"] / 1000, dt.timezone.utc).date(),
         f["properties"]["lot"], f["properties"]["ctrl"]) for f in rows if f["properties"].get("lot")]
import math
db = lambda x: 10 * math.log10(x)
with open(OUT + "/speedway.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["date", "lot_db", "control_db"])
    w.writerows([(d, round(db(l), 2), round(db(c), 2)) for d, l, c in rows])

periods = [("2018-2020 (empty; not used, except Jun-Aug 2019)", "2018-01-01", "2021-01-01"),
           ("Jan-Mar 2021", "2021-01-01", "2021-04-01"),
           ("Jun-Aug 2021 (used to pick the area)", "2021-06-01", "2021-09-01"),
           ("Oct 2021-Mar 2022", "2021-10-01", "2022-04-01"),
           ("Jul-Nov 2022 (refill, not used)", "2022-07-01", "2022-12-01"),
           ("Feb-Dec 2023 (cleared, not used)", "2023-02-01", "2024-01-01")]
for label, a, b in periods:
    sel = [(db(l), db(c)) for d, l, c in rows if a <= str(d) < b]
    if sel:
        print(f"{label:50s} n={len(sel):3d} lot {st.mean(x for x, _ in sel):6.1f} dB (sd {st.pstdev([x for x, _ in sel]):.1f})"
              f"   control {st.mean(y for _, y in sel):6.1f} dB (sd {st.pstdev([y for _, y in sel]):.1f})")

viz = dict(min=-3, max=8, palette=["1b4f9c", "f2f2f2", "b30000"], region=box, dimensions=700)
urllib.request.urlretrieve(ratio.getThumbURL(viz), OUT + "/speedway_change_2021_vs_2019.png")
for y in (2019, 2021, 2023):
    urllib.request.urlretrieve(summer(y).log10().multiply(10).getThumbURL(
        dict(min=-20, max=5, region=box, dimensions=500)), f"{OUT}/speedway_s1_{y}.png")
