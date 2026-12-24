"""HF1: is a cloudier week over the oil hubs followed by a lower oil return? Rules in PROTOCOL.md, project F.
Run without arguments: made-up prices only. Run with "real": loads the oil price and scores."""
import importlib.util
import sys

import numpy as np
import pandas as pd

PRICE = "data/oil/eia_wti_daily.csv"  # columns date, price
DRAWS, BLOCK, SEED = 10_000, 8, 20261224

spec = importlib.util.spec_from_file_location("airports", "projects/F_clouds_oil/02_airports.py")
air = importlib.util.module_from_spec(spec)
spec.loader.exec_module(air)


def cloud_number(day):
    """Daily series (mean over hubs) to weekly, less the mean of that calendar month in all earlier years."""
    m = day.groupby([day.index.year, day.index.month]).agg(["sum", "count"])
    usual = {}
    for y in range(day.index.year.min() + 1, day.index.year.max() + 1):
        for k in range(1, 13):
            past = m[(m.index.get_level_values(0) < y) & (m.index.get_level_values(1) == k)]
            usual[y, k] = past["sum"].sum() / past["count"].sum()
    d = day[day.index.year > day.index.year.min()]
    d = d - np.array([usual[t.year, t.month] for t in d.index])
    return d.resample("W-FRI").mean().dropna()


def next_return(price, fridays):
    """Log change from the last price on or before each Friday to the last on or before the Friday after it."""
    p = price.sort_index()
    after = fridays + pd.Timedelta(7, "D")
    r = np.log(p.asof(after).to_numpy() / p.asof(fridays).to_numpy())
    return pd.Series(np.where(after <= p.index[-1], r, np.nan), index=fridays)


def score(x, y):
    """Slope of return (percent) on a one standard deviation cloudier week, with a block bootstrap."""
    d = pd.DataFrame({"x": x, "y": 100 * y}).dropna()
    sd = d.x.std()
    a, b, n = d.x.to_numpy() / sd, d.y.to_numpy(), len(d)
    start = np.random.default_rng(SEED).integers(0, n, (DRAWS, -(-n // BLOCK)))
    i = ((start[:, :, None] + np.arange(BLOCK)) % n).reshape(DRAWS, -1)[:, :n]
    A, B = a[i], b[i]
    A = A - A.mean(1, keepdims=True)
    boot = (A * B).sum(1) / (A * A).sum(1)
    s = np.polyfit(a, b, 1)[0]
    lo, hi = np.percentile(boot, [5, 95])
    return dict(weeks=n, slope=s, t=s / boot.std(), low5=lo, high95=hi, r2=np.corrcoef(a, b)[0, 1] ** 2, passes=bool(s < 0 and hi < 0))


def cut(s, first, last):
    return s[str(first):str(last)]


def demo():
    rng = np.random.default_rng(1)
    f = pd.date_range("2022-01-07", periods=259, freq="W-FRI")
    # A planted effect must be found, in the right week; no effect must pass about one time in twenty.
    x = pd.Series(rng.normal(size=259), f)
    step = -0.02 * x.shift(1).fillna(0) + rng.normal(0, 0.03, 259)
    price = 60 * np.exp(step.cumsum())
    assert score(x, next_return(price, f))["passes"] and not score(-x, next_return(price, f))["passes"]
    assert next_return(price, f).isna().sum() == 1  # the last week has no known return
    assert not score(x, step)["passes"]  # same-week returns are not used
    n = np.mean([score(pd.Series(rng.normal(size=259), f), pd.Series(rng.normal(0, 0.05, 259), f))["passes"] for _ in range(60)])
    assert n < 0.15, n
    k = np.mean([score(x, pd.Series(-0.128 * 0.05 * x + rng.normal(0, 0.05, 259), f))["passes"] for _ in range(60)])
    print(f"self-check passed. Passes with no effect {n:.0%}; with an effect of the published size {k:.0%}")
    d = pd.Series(1.0, pd.date_range("2003-01-01", "2006-12-31"))
    assert cloud_number(d).abs().max() < 1e-12


if __name__ == "__main__":
    demo()
    if "real" in sys.argv:
        price = pd.read_csv(PRICE, parse_dates=["date"], index_col="date").price.dropna()
        hubs = cloud_number(air.satellite(2003, 2026).unstack().mean(axis=1))
        other = cloud_number(air.satellite(2003, 2026, "control_").unstack().mean(axis=1))
        rows = {}
        for name, s, a, b in (("HF1: hubs 2022-2026", hubs, "2022-01-07", "2026-12-31"), ("hubs 2014-2021", hubs, 2014, 2021),
                              ("control: hubs 2007-2012", hubs, 2007, 2012), ("control: other places 2022-2026", other, "2022-01-07", "2026-12-31")):
            x = cut(s, a, b)
            rows[name] = score(x, next_return(price, x.index))
        T = pd.DataFrame(rows).T
        T.to_csv("projects/F_clouds_oil/outputs/hf1.csv")
        print(T.to_string())
        print("last price", price.index[-1].date())
