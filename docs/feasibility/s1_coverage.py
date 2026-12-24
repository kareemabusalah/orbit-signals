"""Sentinel-1 evening/dawn coverage at 60 large US metros, 2017-2026. Metadata only."""
import collections
import datetime as dt

import ee

ee.Initialize(project="orbit-signals")

M = """New York,40.75,-73.60;Los Angeles,34.05,-118.10;Chicago,41.90,-87.90;Dallas,32.90,-96.80;Houston,29.76,-95.45
Washington,38.85,-77.20;Philadelphia,40.05,-75.20;Atlanta,33.85,-84.35;Miami,25.80,-80.30;Phoenix,33.45,-112.00
Boston,42.40,-71.20;Riverside,33.95,-117.40;San Francisco,37.70,-122.13;Detroit,42.45,-83.15;Seattle,47.55,-122.05
Minneapolis,44.90,-93.30;San Diego,32.78,-117.13;Tampa,27.95,-82.45;Denver,39.70,-104.95;Baltimore,39.30,-76.60
St Louis,38.65,-90.40;Orlando,28.54,-81.38;Charlotte,35.20,-80.85;San Antonio,29.50,-98.50;Portland,45.50,-122.65
Austin,30.30,-97.75;Pittsburgh,40.44,-80.00;Sacramento,38.60,-121.40;Las Vegas,36.15,-115.20;Cincinnati,39.15,-84.45
Kansas City,39.05,-94.60;Columbus,40.00,-83.00;Cleveland,41.45,-81.70;Indianapolis,39.80,-86.15;Nashville,36.15,-86.75
San Jose,37.33,-121.90;Virginia Beach,36.80,-76.10;Jacksonville,30.30,-81.60;Milwaukee,43.05,-88.00;Oklahoma City,35.50,-97.50
Raleigh,35.85,-78.75;Memphis,35.13,-89.90;Richmond,37.55,-77.50;Louisville,38.23,-85.70;Salt Lake,40.70,-111.90
New Orleans,29.97,-90.10;Hartford,41.76,-72.70;Buffalo,42.90,-78.80;Birmingham,33.50,-86.80;Rochester,43.15,-77.60
Grand Rapids,42.95,-85.65;Tucson,32.22,-110.95;Tulsa,36.10,-95.90;Fresno,36.75,-119.80;Omaha,41.25,-96.00
Albuquerque,35.10,-106.60;Des Moines,41.60,-93.70;Boise,43.60,-116.30;Madison,43.07,-89.45;Rockford,42.27,-89.05"""
metros = [x.split(",") for line in M.splitlines() for x in line.split(";")]

base = ee.ImageCollection("COPERNICUS/S1_GRD")
print("Chicago, no filters:")
pt = ee.Geometry.Point([-87.9, 41.9])
c = base.filterBounds(pt)
print("  scenes:", c.size().getInfo(), dict(collections.Counter(zip(
    c.aggregate_array("instrumentMode").getInfo(),
    [",".join(p) for p in c.aggregate_array("transmitterReceiverPolarisation").getInfo()],
    c.aggregate_array("orbitProperties_pass").getInfo()))))

iw = base.filter(ee.Filter.eq("instrumentMode", "IW")).filter(
    ee.Filter.listContains("transmitterReceiverPolarisation", "VV")).filterDate("2017-01-01", "2026-12-24")

full_eve, any_dawn, stable = [], [], []
print(f"\n{'metro':15s} evening passes per year 2017..2026                 | dawn passes per year 2017..2026")
for name, lat, lon in metros:
    col = iw.filterBounds(ee.Geometry.Point([float(lon), float(lat)]))
    info = ee.Dictionary({"t": col.aggregate_array("system:time_start"),
                          "p": col.aggregate_array("orbitProperties_pass"),
                          "o": col.aggregate_array("relativeOrbitNumber_start")}).getInfo()
    seen = {(dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc).date(), o): p
            for t, p, o in zip(info["t"], info["p"], info["o"])}
    cnt = collections.Counter((d.year, p) for (d, _), p in seen.items())
    a = [cnt.get((y, "ASCENDING"), 0) for y in range(2017, 2027)]
    d = [cnt.get((y, "DESCENDING"), 0) for y in range(2017, 2027)]
    if min(a) >= 20:
        full_eve.append(name)
        if max(a[1:]) <= 1.35 * min(a[1:]):
            stable.append(name)
    if min(d) >= 20:
        any_dawn.append(name)
    print(f"{name:15s} " + " ".join(f"{v:3d}" for v in a) + "   | " + " ".join(f"{v:3d}" for v in d))

n = len(metros)
print(f"\nEvening passes >=20 in EVERY year 2017-2026: {len(full_eve)}/{n}")
print(f"  of which steady revisit (max/min <= 1.35 since 2018): {len(stable)}: {', '.join(stable)}")
print(f"Dawn passes >=20 in EVERY year 2017-2026: {len(any_dawn)}/{n}: {', '.join(any_dawn)}")
print("No full evening record:", ", ".join(m[0] for m in metros if m[0] not in full_eve))
