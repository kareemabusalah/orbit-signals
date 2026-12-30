"""Numbers and pictures from the Planet windows. Usage: 08_planet_look.py practice|test. Prints a table; pictures go to the git-ignored cache."""
import glob
import importlib.util
import json
import os
import sys

import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.warp import transform_geom
from rasterio.windows import from_bounds
from scipy.ndimage import binary_dilation, binary_erosion

s = importlib.util.spec_from_file_location("planet07", "projects/G_data_centers/07_planet.py")
P = importlib.util.module_from_spec(s)
s.loader.exec_module(P)


def scenes(name, place):
    """[(date, bands [blue, green, red, nir] as reflectance, clear mask, inside mask, sun azimuth, sun elevation)] around one outline."""
    items = json.load(open(f"{P.CACHE}/{name}.json"))["items"]
    out = []
    for i in items:
        sr = [f for f in glob.glob(f"{P.CACHE}/{name}/{i}*SR*clip*.tif") if "udm" not in f]
        ud = glob.glob(f"{P.CACHE}/{name}/{i}*udm2*clip*.tif")
        if not sr or not ud:
            continue
        with rasterio.open(sr[0]) as d, rasterio.open(ud[0]) as u:
            geo = transform_geom("EPSG:4326", d.crs, {"type": "MultiPolygon", "coordinates": [[q] for q in place["rings"]]})
            xy = np.array([p for q in geo["coordinates"] for r in q for p in r])
            w = from_bounds(*(xy.min(0) - P.MARGIN + 6), *(xy.max(0) + P.MARGIN - 6), d.transform).round_offsets().round_lengths()
            z = d.read(window=w).astype("float32")
            t = d.window_transform(w)
            ok, q = (z > 0).all(0), u.read(window=w)
            m = rasterize([geo], z.shape[1:], transform=t, all_touched=False).astype(bool)
        near = binary_dilation(m, iterations=15) & ~binary_dilation(m, iterations=2)
        cloud = ((q[2] > 0) | (q[4] > 0) | (q[5] > 0))[near].mean()  # shadow, heavy haze, cloud beside the building
        snow = ((q[1] > 0) & (z[:3].mean(0) > 2500))[near].mean()  # Planet calls white roofs snow, so look at the ground
        if cloud > 0.2 or snow > 0.5 or ok[m].mean() < 0.95:
            continue
        out.append((i[:8], z / 1e4, ok, m))
    return out


def features(sc):
    """Medians over the scenes that are clear beside the building. None if there is none."""
    F = []
    for _, z, ok, m in sc:
        core = binary_erosion(m, iterations=2)
        core = core if core.sum() > 40 else m
        k = ok & core
        ring = binary_dilation(m, iterations=8) & ~binary_dilation(m, iterations=2) & ok
        v = z[:3].mean(0)
        gy, gx = np.gradient(v)
        g = np.hypot(gx, gy)
        edge = binary_dilation(m, iterations=2) & ~binary_erosion(m, iterations=2) & ok
        F.append({"vis": np.median(v[k]), "spread": np.subtract(*np.percentile(v[k], [90, 10])) / np.median(v[k]),
                  "red_blue": np.median(z[2][k] / np.maximum(z[0][k], .01)), "ndvi": np.median((z[3][k] - z[2][k]) / (z[3][k] + z[2][k])),
                  "share": (v[k] > 1.3 * np.median(v[ring])).mean(), "in_out": np.median(v[k]) / np.median(v[ring]), "dark_ring": (v[ring] < 0.6 * np.median(v[ring])).mean(),
                  "edge": np.median(g[edge]) / np.median(g[k]), "rough": np.median(g[k]) / np.median(v[k])})
    return {q: float(np.median([f[q] for f in F])) for q in F[0]} | {"n": len(F)} if F else None


if __name__ == "__main__":
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    use = sys.argv[1]
    G, T = P.places(use), []
    for name, group in G.items():
        if os.path.exists(f"{P.CACHE}/{name}/done"):
            for p in group:
                sc = scenes(name, p)
                T.append((p, sc, features(sc) if sc else None))
    T.sort(key=lambda x: (["part", "on", "not_yet", "empty"].index(x[0]["truth"]), x[0]["site"], x[0]["date"]))
    names = "vis spread red_blue ndvi share in_out dark_ring edge rough n".split()
    print(f"{'':52}" + " ".join(f"{q:>9}" for q in names))
    for p, sc, f in T:
        print(f"{p['truth']:8}{p['site'][:24] + ' ' + p['building'] + ' ' + p['date']:44}" + (" ".join(f"{f[q]:9.2f}" for q in names) if f else "no clear scene"))
    S = [x for x in T if x[1] and x[0]["truth"] != "empty"]
    fig, ax = plt.subplots(-(-len(S) // 9), 9, figsize=(27, 3.2 * -(-len(S) // 9)))
    for a in ax.flat:
        a.axis("off")
    for a, (p, sc, f) in zip(ax.flat, S):
        d, z, ok, m = sc[0]
        a.imshow(np.clip(z[[2, 1, 0]].transpose(1, 2, 0) / 0.5, 0, 1) ** 0.7)
        a.contour(m, [0.5], colors="red", linewidths=0.6)
        a.set_title(f"{p['truth']} {p['site'][:20]} {p['building']} {p['date']}", fontsize=9)
    plt.tight_layout()
    plt.savefig(f"{P.CACHE}/look_{use}.jpg", dpi=65)
