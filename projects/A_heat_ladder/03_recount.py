"""Recount No. 6 and No. 8 without the project's own code. After the score: explains it, does not change it."""
import csv, ee, geopandas as gpd, json
ee.Initialize(project="orbit-signals")
rows = [r for r in csv.DictReader(open("projects/A_heat_ladder/outputs/gary_scenes.csv")) if r["outline"] in ("6", "8")]
f = gpd.read_file("sites/gary_outlines.gpkg", layer="furnaces").set_index("unit"); pits = gpd.read_file("sites/gary_outlines.gpkg", layer="other_hot")
geo = lambda g: ee.Geometry(gpd.GeoSeries([g], crs=26916).to_crs(4326).iloc[0].__geo_interface__, None, False)
near = lambda u: [p for p in pits.geometry if p.distance(f.geometry[u]) < 30]
def hot(r):
    if r["sensor"].upper().startswith("S"):
        im = ee.Image("COPERNICUS/S2_HARMONIZED/" + r["scene_id"].split("/")[-1])
        a, b, c = (im.select(x).toFloat().multiply(ee.Number(im.get("SOLAR_IRRADIANCE_" + x))) for x in ("B12", "B11", "B8A")); s = 20
        proj = im.select("B12").projection()
    else:
        im = ee.Image("LANDSAT/LC08/C02/T1/" + r["scene_id"].split("/")[-1])
        a, b, c = (im.select("B%d" % x).toFloat().multiply(ee.Number(im.get("RADIANCE_MULT_BAND_%d" % x))).add(ee.Number(im.get("RADIANCE_ADD_BAND_%d" % x))) for x in (7, 6, 5)); s = 30
        proj = im.select("B7").projection()
    n = a.subtract(b).divide(a.add(b)).max(b.subtract(c).divide(b.add(c))).rename("n")
    return n, proj
print("date        sensor furnace | project count | box only | box+20 m | box+20 m, pits taken out | best index in box+20 m | in the pits")
for u, lo, hi in (("6", "2020-08-01", "2020-10-31"), ("8", "2020-08-02", "2020-11-01"), ("6", "2020-05-01", "2020-06-30")):
    k = [0] * 4; m = 0
    for r in rows:
        if r["outline"] != u or not lo <= r["date"] <= hi: continue
        n, proj = hot(r); g = f.geometry[u]; big = g.buffer(20); out = big
        P = near(u)
        for p in P: out = out.difference(p)
        def cnt(x): return n.gt(0).rename("n").reduceRegion(ee.Reducer.sum().unweighted(), geo(x), crs=proj).get("n")
        pit = gpd.GeoSeries(P).union_all()
        v = ee.List([cnt(g), cnt(big), cnt(out), n.reduceRegion(ee.Reducer.max().unweighted(), geo(big), crs=proj).get("n"), cnt(pit)]).getInfo()
        c = [int(float(r["hot_pixels"]))] + [int(x) for x in v[:3]]; m += 1; k = [a + (b > 0) for a, b in zip(k, c)]
        print(f"{r['date']}  {r['sensor']:4s} No. {u} | {c[0]:3d} | {c[1]:3d} | {c[2]:3d} | {c[3]:3d} | {v[3]:+.2f} | {int(v[4])}", flush=True)
    print(f"== No. {u} {lo[5:]} to {hi[5:]}: hot images out of {m}: project {k[0]}, box only {k[1]}, box+20 m {k[2]}, pits taken out {k[3]}\n")
