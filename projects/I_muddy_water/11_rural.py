# After-the-fact look, does not change GR1. Uses saved results and 2016 land cover only.
import importlib.util, json, warnings
from pathlib import Path
import numpy as np
warnings.filterwarnings("ignore")
H = Path("projects/I_muddy_water").resolve()
s = importlib.util.spec_from_file_location("green", H/"08_green.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
R = {int(i): r for i, r in json.loads((m.OUT/"green_campuses.json").read_text()).items()}
g, avoid, more = m.roofs()
info = {}
for i in R:
    v, lc, seal, me, far = m.load(i, g, avoid, more)
    near = me <= 2000
    dev = np.isin(lc, [21,22,23,24])
    yy, xx = np.indices(lc.shape); n = lc.shape[0]
    d = np.hypot(yy-n/2, xx-n/2)*m.PX <= 5000
    info[i] = (dev[near].mean(), seal[near].mean(), dev[d].mean(), np.isin(lc,[81,82])[near].mean(), np.isin(lc,[41,42,43])[near].mean())
def summ(ids, k, j=4):
    by = {}
    for i in ids:
        x = R[i][k][j]
        if x is not None: by.setdefault(R[i]["case"], []).append(x)
    a = np.array([np.mean(x) for x in by.values()])
    if len(a) < 3: return f"{len(a)} cases"
    b = np.random.default_rng(1).choice(a, (10000, len(a))).mean(1)
    return f"{a.mean():+.3f} ({np.quantile(b,.025):+.3f} to {np.quantile(b,.975):+.3f}), {len(a)} cases"
A = np.array([info[i] for i in R if np.isfinite(info[i][0])])
print(len(A), "campuses; developed share within 2 km, 2016: quartiles", np.quantile(A[:,0],[0,.25,.5,.75,1]).round(2), "within 5 km", np.quantile(A[:,2],[.25,.5,.75]).round(2))
for lo, hi in ((0,.1),(.1,.25),(.25,.5),(.5,1.01)):
    ids = [i for i in R if lo <= info[i][0] < hi]
    print(f"developed {lo}-{hi}: {len(ids)} campuses | during", summ(ids,"boosted trees"), "| before", summ(ids,"before"), "| 1-2 km during", summ(ids,"boosted trees",5))
