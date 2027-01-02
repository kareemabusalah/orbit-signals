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
