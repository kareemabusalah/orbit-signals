"""Outlines drawn by eye on the November 2026 Planet pictures, for promise buildings Epoch AI does not outline."""
import json

from pyproj import Transformer
from shapely.geometry import box, mapping
from shapely import transform

# site: UTM zone, lower left corner of the picture (metres), then boxes in km from that corner (west, south, east, north)
SITES = {"Childress": (32614, 401904, 3804111, {
    "Horizon 1 or 2, west": (1.045, 1.380, 1.175, 1.565), "Horizon 1 or 2, east": (1.180, 1.380, 1.310, 1.565),
    "Horizon 3 or 4, west": (1.050, 1.665, 1.185, 1.850), "Horizon 3 or 4, east": (1.190, 1.665, 1.320, 1.850)}),
    # which of the two opened first is not known
    "Harwood": (32614, 661629, 5202534, {"Polaris Forge 2, north": (1.220, 1.200, 1.725, 1.370), "Polaris Forge 2, south": (1.220, 0.960, 1.725, 1.140)}),
    # likely, not confirmed: 1.2 miles from Dalton 1, building site to its southeast, as Baxtel describes
    "Dalton": (32616, 685188, 3839229, {"Dalton 4, likely": (3.280, 2.060, 3.375, 2.400)})}

out = []
for site, (zone, x0, y0, boxes) in SITES.items():
    to_lonlat = Transformer.from_crs(zone, 4326, always_xy=True).transform
    for name, (w, s, e, n) in boxes.items():
        b = box(x0 + w * 1000, y0 + s * 1000, x0 + e * 1000, y0 + n * 1000)
        out.append({"type": "Feature", "properties": {"site": site, "building": name, "area_m2": round(b.area)}, "geometry": mapping(transform(b, to_lonlat, interleaved=False))})
json.dump({"type": "FeatureCollection", "features": out}, open("projects/G_data_centers/outputs/outlines_drawn.geojson", "w"), indent=1)
print(len(out), "outlines")
