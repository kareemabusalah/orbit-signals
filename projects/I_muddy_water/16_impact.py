"""How much open land went around new US data centers, by distance, kind of land and size. Describes what was already scored, tests nothing."""
from pathlib import Path
import importlib.util, numpy as np, pandas as pd
s=importlib.util.spec_from_file_location('p',Path(__file__).with_name('15_predict.py'));P=importlib.util.module_from_spec(s);s.loader.exec_module(P)
t=P.usable(P.table('us')); k=len(P.LAND); R=[]; K=[]
rings=[(0,500),(500,1000),(1000,2000),(2000,3000),(3000,6000)]
for i in t.id:
    a=np.load(P.CACHE/f'{i}.npz')['a'].astype(float); b,f=a[:k+1],a[k+1:]
    yy,xx=np.indices(b[0].shape); d=np.hypot(xx-199.5,yy-199.5)*30
    ok=(b[0]!=255)&(f[0]!=255); free=ok&(b[0]+b[1]<50)&(b[6]<50); gone=free&(f[0]+f[1]-b[0]-b[1]>P.MORE)
    R.append([gone[(d>=x)&(d<y)].sum()/max(1,free[(d>=x)&(d<y)].sum()) for x,y in rings])
    top=np.argmax(b[2:6],0); g=gone&(d<1000); K.append(np.bincount(top[g],minlength=4)*.09)
w=P.weight(t); R=np.array(R); K=np.array(K)
rng=np.random.default_rng(0); C=t.case.unique(); idx={c:np.nonzero(t.case.values==c)[0] for c in C}
M=np.array([R[idx[c]].mean(0) for c in C]); B=M[rng.integers(0,len(C),(4000,len(C)))].mean(1)
for j,r in enumerate(rings): print(r,f'{M[:,j].mean():.1%} of open land cleared ({np.quantile(B[:,j],.025):.1%} to {np.quantile(B[:,j],.975):.1%})')
print('kind of land cleared within 1 km',dict(zip(P.LAND[2:6],(K*w[:,None]).sum(0)/(K*w[:,None]).sum())))
e=t.cleared-t.elsewhere*t.free; E=e.groupby(t.case).mean().values; b=E[rng.integers(0,len(E),(4000,len(E)))].mean(1)
print('extra ha per case mean',E.mean().round(1),np.quantile(b,[.025,.975]).round(1),'median',np.median(E).round(1),'| cleared mean',t.cleared.groupby(t.case).mean().mean().round(1),'| cases with more than nearby rate',(E>0).mean().round(2),len(E),'| roof median',t.roof.median().round(1))

e = t.cleared - t.elsewhere * t.free
def line(name, e, c):
    v = e.groupby(c).mean().values; b = v[rng.integers(0, len(v), (4000, len(v)))].mean(1)
    print(f'{name}: {len(v)} cases, extra {v.mean():.0f} ha ({np.quantile(b, .025):.0f} to {np.quantile(b, .975):.0f}), middle {np.median(v):.0f}')
for lo, hi in ((0, 2), (2, 5), (5, 10), (10, 99)):
    q = (t.roof >= lo) & (t.roof < hi); line(f'roof {lo} to {hi} ha', e[q], t.case[q])
n = pd.read_csv(P.m.OUT / 'predict_us_sites.csv'); line('the 10 new ones of GR4', n.cleared - n.elsewhere * n.free, n.case)

import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
INK, SOFT, BLUE, ORANGE = "#0b0b0b", "#52514e", "#257de0", "#eb6834"
fig, (ax, bx) = plt.subplots(1, 2, figsize=(11.5, 4.9), facecolor="#ffffff", gridspec_kw=dict(width_ratios=[1, 1.15], wspace=0.28))
v, lo, hi = M.mean(0) * 100, *np.quantile(B, [.025, .975], 0) * 100
ax.bar(range(5), v, 0.55, color=ORANGE, zorder=2)
ax.vlines(range(5), lo, hi, color=INK, lw=1.2, zorder=3)
for x, y, h in zip(range(5), v, hi):
    ax.text(x, h + 1.2, f"{y:.0f}%", ha="center", color=INK, fontsize=11)
ax.set_xticks(range(5), ["Under\n500 m", "500 m\nto 1 km", "1 to\n2 km", "2 to\n3 km", "3 to\n6 km"])
ax.set_ylim(0, 62); ax.set_yticks([0, 20, 40, 60], ["0", "20", "40", "60%"])
ax.set_xlabel("Distance from the middle of the site", color=SOFT)
ax.set_title("Open land built on or cleared, 2016 to 2026\n", loc="left", color=INK, fontsize=12)
ax.text(0, 1.03, "80 new US campuses in 51 places", transform=ax.transAxes, color=SOFT, fontsize=9.5)
b, n = json.loads((P.m.OUT / "green_result.json").read_text()), json.loads((P.m.OUT / "planned_result.json").read_text())["dropped, every ring"]
names = ["1 to 100 m", "100 to 250 m", "250 to 500 m", "500 to 1000 m", "1000 to 2000 m"]
q = [b[f"boosted trees, {x}"] for x in names]
bx.axhline(0, color=SOFT, lw=1, zorder=1)
bx.vlines(np.arange(5), [x["low"] for x in q], [x["high"] for x in q], color=ORANGE, lw=2, zorder=2)
bx.scatter(range(5), [x["change"] for x in q], s=64, color=ORANGE, edgecolor="#ffffff", lw=1.5, zorder=3, label="Data center built (57 places)")
bx.scatter(range(5), n[1:], s=64, marker="s", color=BLUE, edgecolor="#ffffff", lw=1.5, zorder=3, label="Proposed, never built (132 places)")
for x, y in enumerate(q):
    bx.text(x + 0.13, y["change"], f"{y['change']:.2f}".replace("-", "\u2212"), va="center", color=INK, fontsize=10)
bx.set_xticks(range(5), ["1 to\n100 m", "100 to\n250 m", "250 to\n500 m", "500 m\nto 1 km", "1 to\n2 km"])
bx.set_xlim(-0.4, 4.7); bx.set_ylim(-0.31, 0.03)
bx.set_xlabel("Distance from the roofs", color=SOFT)
bx.set_title("Greenness fell only where the data center was built\n", loc="left", color=INK, fontsize=12)
bx.text(0, 1.03, "Change in NDVI beyond similar land far away", transform=bx.transAxes, color=SOFT, fontsize=9.5)
bx.legend(loc="lower right", frameon=False, labelcolor=INK)
for a in (ax, bx):
    a.tick_params(length=0, colors=SOFT); a.grid(axis="y", color="#e8e7e3", lw=0.8); a.set_axisbelow(True)
    for s in a.spines.values():
        s.set_visible(False)
fig.text(0.125, -0.05, "Lines: 95% range. Counts all clearing, whoever did it.", color=SOFT, fontsize=8.5)
fig.savefig(P.m.OUT / "impact.png", dpi=160, bbox_inches="tight")
