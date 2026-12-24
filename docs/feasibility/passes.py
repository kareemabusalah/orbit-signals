"""How much of a lot's scatter is shared by every lot in the same satellite pass? Cached data only, no sales."""
import math, numpy as np, pandas as pd
d = pd.read_csv("costco_out/costco_pilot.csv").merge(pd.read_csv("costco_out/weather.csv"), on=["store", "date"], how="left")
d["date"] = pd.to_datetime(d.date); d["m"] = d.date.dt.month
d = d[(d.hm >= 18.5) & (d.dow <= 4) & ~d.date.dt.year.isin([2020, 2021])].copy()
for c in ("vv", "roof"):
    d[c + "_a"] = d[c] - d.groupby(["store", "m"])[c].transform("mean")
    d[c + "_a"] -= d.groupby("dow")[c + "_a"].transform("mean")
g = d.groupby(["orbit", "date"]); d["n"] = g.store.transform("size"); e = d[d.n >= 2]
def shared(col):
    num = den = 0.0
    for _, z in e.groupby(["orbit", "date"]):
        v = z[col].values; k = len(v); num += (v.sum() ** 2 - (v ** 2).sum()) / (k * (k - 1)) * k; den += k
    return num / den
for c, lab in (("vv_a", "lot"), ("roof_a", "roof")):
    s, t = shared(c), e[c].var(); print(f"{lab:5s} pass-to-pass sd {math.sqrt(t):.2f} dB;  part shared by all stores in the pass {math.sqrt(max(s,0)):.2f} dB  ({max(s,0)/t:.0%} of the variance)")
p = d.groupby(["orbit", "date"]).agg(v=("vv_a", "mean"), r3=("r3", "mean"), r12=("r12", "mean"), n=("store", "size")).dropna()
p = p[p.n >= 3]; print("rank correlation of the pass-wide lot shift with rain in the last 3 h: %.2f, 12 h: %.2f  (passes: %d)" % (p.v.corr(p.r3, method="spearman"), p.v.corr(p.r12, method="spearman"), len(p)))
# If lots are compared only with other lots in the SAME pass, what noise is left in a quarterly retailer-against-retailer comparison?
within = d.vv_a - d.groupby(["orbit", "date"]).vv_a.transform("mean"); f = (d.n / (d.n - 1)).where(d.n > 1)
sd_w = math.sqrt((within ** 2 * f).mean()); looks = 7.6 * 5 / 7
print(f"scatter of one lot around the others in its pass: {sd_w:.2f} dB; weekday looks per store per quarter: {looks:.1f}")
for n in (40, 100, 200):
    print(f"  {n} lots each: noise in a year-over-year retailer-minus-retailer gap = {sd_w * math.sqrt(4 / (n * looks)):.3f} dB (5% of cars = 0.075 dB)")
