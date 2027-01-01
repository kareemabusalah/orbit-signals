"""The radar gate GC1: can free radar see lots empty out? Rules: PROTOCOL.md.   Usage: 04_gate.py check | score"""
import datetime as dt
import glob
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

HERE = "projects/C_parking_lots/outputs"
SHUT, OPEN = ["Kohl's", "Macy's", "Best Buy", "J.C. Penney"], ["Target", "Home Depot", "Lowe's", "Costco"]
evening = lambda t: (t - pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize()      # local date: these passes come near midnight UTC
key = lambda c: c.replace(" ", "_").replace("'", "").replace(".", "")


def tidy(D):
    """D: store, chain, t (UTC), track, sat, lot, roof in dB. Adds the season- and weekday-free rest of lot and roof, and the same minus the open chains in the same pass."""
    D = D.copy()
    D["date"] = evening(D.t)
    D["pass_"] = D.track.astype(str) + D.date.dt.strftime("_%Y%m%d")
    spring = (D.date >= "2020-03-01") & (D.date < "2020-07-01")
    day = 2 * np.pi * D.t.dt.dayofyear / 365.25
    X = np.column_stack([np.ones(len(D))] + [f(k * day) for k in (1, 2) for f in (np.sin, np.cos)] + [(D.date.dt.dayofweek == k) * 1. for k in range(1, 7)])
    for y in ("lot", "roof"):
        rest = np.empty(len(D))
        for _, i in D.groupby("store").indices.items():
            use = i[~spring.values[i]]
            rest[i] = D[y].values[i] - X[i] @ np.linalg.lstsq(X[use], D[y].values[use], rcond=None)[0]
        D[y + "_rest"] = rest
        o = D[D.chain.isin(OPEN)].groupby("pass_")[y + "_rest"].agg(["sum", "size"])
        s, n = D.pass_.map(o["sum"]).fillna(0), D.pass_.map(o["size"]).fillna(0)
        own = D.chain.isin(OPEN)
        s, n = s - own * D[y + "_rest"], n - own                   # a store is never compared with itself
        D[y + "_rel"] = np.where(n >= 3, D[y + "_rest"] - s / n.clip(lower=1), np.nan)
    return D


def april(D, y="lot"):
    """(a) For every closed chain: how many standard deviations April 2020 lies from the chain's other months."""
    out = {}
    for c in SHUT:
        d = D[(D.chain == c) & D[y + "_rel"].notna()]
        m = d.groupby(["store", d.date.dt.to_period("M")])[y + "_rel"].mean().groupby(level=1).agg(["mean", "size"])
        rest = m["mean"][~((m.index >= "2020-03") & (m.index <= "2020-06"))]
        a = m.loc["2020-04"] if "2020-04" in m.index else pd.Series({"mean": np.nan, "size": 0})
        out[c] = dict(z=round((a["mean"] - rest.mean()) / rest.std(), 2), drop_db=round(a["mean"] - rest.mean(), 3), month_sd=round(rest.std(), 3), stores=int(a["size"]))
    return out


def sunday(d, y="lot", n=1000):
    """(b) Sunday minus weekday inside store and month, later than 18:30 local. Bootstrap over dates. Returns dB and one-sided p."""
    d = d[(d.hour >= 18.5) & (d.dow.isin([0, 1, 2, 3, 4, 6])) & ~((d.date >= "2020-03-15") & (d.date < "2020-07-01"))]
    g = d.assign(sun=d.dow == 6, cell=d.store + "_" + d.date.dt.month.astype(str))
    dates, k = np.unique(g.date.values, return_inverse=True)
    cell = pd.factorize(g.cell)[0]
    v, s, N = g[y].values, g.sun.values, cell.max() + 1

    def est(w):
        a, b, c, e = (np.bincount(cell, x, N) for x in (w * s, w * s * v, w * ~s, w * ~s * v))
        ok = (a > 0) & (c > 0)
        h = 1 / (1 / a[ok] + 1 / c[ok])
        return ((b[ok] / a[ok] - e[ok] / c[ok]) * h).sum() / h.sum()
    r = np.random.default_rng(1)
    B = np.array([est(np.bincount(r.integers(0, len(dates), len(dates)), minlength=len(dates))[k].astype(float)) for _ in range(n)])
    return dict(db=round(est(np.ones(len(v))), 3), p=round((1 + (B >= 0).sum()) / (n + 1), 4), stores=int(g.store.nunique()), sundays=int(s.sum()))


def holiday(D, n=1000):
    """(c) Black Friday week and the two weeks before Christmas against the store's yearly mean, lot and lot minus roof. Lower ends of one-sided 97.5% ranges over dates."""
    d = D[D.chain.isin(SHUT + OPEN) & (D.date.dt.year <= 2025)]
    y = d.date.dt.year
    thanks = pd.to_datetime([f"{k}-11-01" for k in y]) + pd.to_timedelta([(3 - dt.date(k, 11, 1).weekday()) % 7 + 21 for k in y], unit="D")
    peak = ((d.date >= thanks + pd.Timedelta(days=1)) & (d.date <= thanks + pd.Timedelta(days=7))) | ((d.date.dt.month == 12) & d.date.dt.day.between(11, 24))
    a = d.groupby(["store", y])[["lot", "roof"]].transform("mean")
    z = pd.DataFrame({"lot": d.lot - a.lot, "lot_minus_roof": d.lot - a.lot - d.roof + a.roof, "date": d.date})[peak.values]
    g = z.groupby("date").agg(["sum", "size"])
    r, out = np.random.default_rng(1), {}
    for c in ("lot", "lot_minus_roof"):
        s, m = g[c]["sum"].values, g[c]["size"].values
        B = [s[i].sum() / m[i].sum() for i in (r.integers(0, len(s), len(s)) for _ in range(n))]
        out[c] = (round(s.sum() / m.sum(), 3), round(float(np.quantile(B, .025)), 3))
    return out


def closing(D, chain, y="lot"):
    """(d) Share of stores whose lot is darker in days 30 to 395 after the closing record than in the full year that ended a year before it, against the open chains in the same passes."""
    d = D[D.chain.isin(chain) & D[y + "_rel"].notna()]
    k = (d.date - d.end).dt.days
    g = pd.DataFrame({"after": d[y + "_rel"][k.between(30, 394)].groupby(d.store).agg(["mean", "size"]).apply(tuple, axis=1), "before": d[y + "_rel"][k.between(-730, -366)].groupby(d.store).agg(["mean", "size"]).apply(tuple, axis=1)}).dropna()
    g = g[[a[1] >= 15 and b[1] >= 15 for a, b in zip(g.after, g.before)]]
    x = np.array([a[0] - b[0] for a, b in zip(g.after, g.before)])
    return dict(stores=len(x), darker=round(float((x < 0).mean()), 3), median_db=round(float(np.median(x)), 3)) if len(x) else dict(stores=0, darker=0, median_db=0)


def dated(D):
    """Closing dates: real ones for the closed stores, for all others one drawn at random from the real ones (control)."""
    real = D[D.chain == "Closed"].drop_duplicates("store").set_index("store").end
    r, other = np.random.default_rng(1), sorted(D[D.chain != "Closed"].store.unique())
    fake = dict(zip(other, pd.to_datetime(r.choice(real.values, len(other)))))
    return D.assign(end=pd.to_datetime(D.store.map({**real.to_dict(), **fake})))


def precision(D, n=50):
    """(e) Noise of the year-over-year gap between two chains of this size: sqrt(2) times the chain's own noise, from random halves."""
    r, out = np.random.default_rng(1), {}
    for c in SHUT + OPEN:
        d = D[(D.chain == c) & D.lot_rel.notna()]
        q = d.groupby(["store", d.date.dt.to_period("Q")]).lot_rel.mean().unstack()
        sd = []
        for _ in range(n):
            i = r.permutation(len(q))
            gap = q.iloc[i[::2]].mean() - q.iloc[i[1::2]].mean()
            ch = gap.values[4:] - gap.values[:-4]
            sd.append(np.nanstd(ch[[p.year not in (2020, 2021) for p in q.columns[4:]]]) / 2)
        out[c] = dict(stores=len(q), noise_db=round(float(np.sqrt(2) * np.mean(sd)), 3))
    return out


def gate(D, B, pilot=()):
    T = dated(tidy(D))
    a, e = april(T), precision(T)
    b = {c: sunday(B[(B.chain == c) & ~B.store.isin(pilot)]) for c in ("Costco", "Hobby Lobby")}
    c, d, ctl = holiday(T), closing(T, ["Closed"]), closing(T, OPEN)
    ok = dict(a=sum(v["z"] <= -2 for v in a.values()) >= 3, b=all(v["p"] < .01 and v["db"] < 0 for v in b.values()), c=all(v[1] > 0 for v in c.values()),
              d=d["stores"] >= 30 and d["darker"] >= .7 and ctl["darker"] < .6, e=sum(v["noise_db"] <= .1 for v in e.values()) >= 6)
    return dict(april_2020=a, april_2020_roofs=april(T, "roof"), sunday=b, sunday_roofs={k: sunday(B[(B.chain == k) & ~B.store.isin(pilot)], "roof") for k in b}, holiday=c,
                closed_for_good=d, closed_control=ctl, closed_roofs=closing(T, ["Closed"], "roof"), precision=e, met=ok, passed=bool(ok["a"] and ok["d"] and ok["e"] and (ok["b"] or ok["c"])))


def made_up(effect, n=110, seed=0):
    """Lots with a shared shift per pass, their own noise, and emptiness of `effect` dB where a store is shut."""
    r, R = np.random.default_rng(seed), []
    days = pd.date_range("2017-01-04 23:30", "2026-12-28", freq="12D", tz="UTC")
    for c in SHUT + OPEN + ["Closed", "Hobby Lobby"]:
        for k in range(n):
            tr = k % 4
            t = days + pd.Timedelta(days=tr)
            shared = np.random.default_rng(100 + tr).normal(0, .65, len(t))
            shut = (c in SHUT) & (t >= "2020-04-01") & (t < "2020-05-01") | (c == "Closed") & (t >= "2022-02-01") | (c in ("Costco", "Hobby Lobby")) & ((t - pd.Timedelta(hours=6)).dayofweek == 6)
            peak = (t.month == 12) & (t.day > 10) & (t.day < 25)
            R.append(pd.DataFrame({"store": f"{key(c)}_{k}", "chain": c, "t": t, "track": tr, "sat": "A", "end": pd.Timestamp("2022-02-01"), "lot": -12 + shared + r.normal(0, .8, len(t)) - effect * shut + .3 * effect * peak,
                                   "roof": -8 + shared + r.normal(0, .8, len(t))}))
    D = pd.concat(R, ignore_index=True)
    return D, D.assign(date=evening(D.t), dow=evening(D.t).dt.dayofweek, hour=19.)


def check():
    yes, no = gate(*made_up(1.5)), gate(*made_up(0))
    assert yes["passed"] and all(yes["met"].values()), yes
    assert not any(no["met"][k] for k in "abcd") and no["met"]["e"], no
    assert all(abs(v["z"]) < 3 for v in yes["april_2020_roofs"].values())
    print("check passed: stores that empty by 1.5 dB pass every part, stores that do not change pass only the noise part", {k: v["z"] for k, v in yes["april_2020"].items()})


def load():
    from shapely.geometry import shape
    L = {}
    for x in json.load(open(f"{HERE}/lots.geojson"))["features"]:
        p = x["properties"]
        if p["part"] == "lot":
            L[f"{key(p['chain'])}_{p['lot']}"] = (p["chain"], p["region"], shape(x["geometry"]))
    from shapely.strtree import STRtree
    names = list(L)
    tree, drop = STRtree([L[k][2] for k in names]), set()
    for i, j in zip(*tree.query([L[k][2] for k in names], predicate="intersects")):
        if i < j:                                                  # one parking lot, two stores: leave both out
            drop |= {names[i], names[j]}
    R, few = [], 0
    for k in names:
        f = f"{HERE}/cache/radar/{k}.json"
        if k in drop or not os.path.exists(f):
            continue
        d = pd.DataFrame(json.load(open(f)), columns=["t", "track", "sat", "lot", "roof"])
        d["t"] = pd.to_datetime(d.t, unit="ms", utc=True)
        d = d.assign(day=evening(d.t)).drop_duplicates("day").drop(columns="day")
        if d.t.dt.year.value_counts().reindex(range(2017, 2027)).fillna(0).min() < 20:
            few += 1
            continue
        c, region, g = L[k]
        local = d.t.dt.tz_convert(ZoneInfo("America/Chicago" if region == "south" else "America/New_York"))
        R.append(d.assign(store=k, chain=c, region=region, end=pd.Timestamp(region[-10:]) if c == "Closed" else pd.NaT, dow=local.dt.dayofweek, hour=local.dt.hour + local.dt.minute / 60, x=g.centroid.x, y=g.centroid.y))
    D = pd.concat(R, ignore_index=True)
    print(len(names), "stores,", len(drop), "share a lot with another store,", few, "have under 20 passes in some year,", D.store.nunique(), "used")
    return D


if __name__ == "__main__":
    check()
    if sys.argv[1] == "score":
        D = load()
        S = D.drop_duplicates("store")
        old = json.load(open(f"{HERE}/pilot_stores.json"))
        pilot = {s for s, c, x, y in zip(S.store, S.chain, S.x, S.y) if c == "Costco" and any(np.hypot(x - a, y - b) < .005 for a, b in old)}
        out = gate(D, D[D.region.isin(["south", "east"])].assign(date=evening(D.t)), pilot)
        out["pilot_stores_left_out"] = len(pilot)
        json.dump(out, open(f"{HERE}/gate.json", "w"), indent=1, default=lambda v: v.item() if hasattr(v, "item") else str(v))
        for k, v in out.items():
            print(k, v)
