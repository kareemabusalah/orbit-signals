"""Score the lake series against the Lake Powell gauge (HB2, HB3, HB5).

Run `python 05_score.py check` for the self-test on made-up numbers.
A real run needs outputs/cache/LOCK2, which the main session creates after the levels are committed.
"""
import csv
import datetime as dt
import json
import sys
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
from scipy import stats

OUT = Path(__file__).parent / "outputs"
CACHE = OUT / "cache"
FT = 0.3048
NAVD_OFFSET = 0.888          # m, 2.913 ft from USGS's paired 3370.0 ft NGVD29 = 3372.913 ft NAVD88. See notes_datums.md
GAUGE_URL = "https://www.usbr.gov/uc/water/hydrodata/reservoir_data/919/csv/49.csv"
EXPLORATORY = ["level_no_align", "level_no_slope", "level_no_cap"]


def pair_rmse(error):
    """Root mean square of error[i] - error[j] over all pairs i < j."""
    e = np.asarray(error, float)
    if len(e) < 2:
        return float("nan")
    d = np.subtract.outer(e, e)[np.triu_indices(len(e), 1)]
    return float(np.sqrt(np.mean(d ** 2)))


def pass_rmse(n):
    """True pair RMSE that gives a sample value of 2.0 m or less 95% of the time (independent errors)."""
    from scipy.stats import chi2
    return 2.0 / np.sqrt(chi2.ppf(0.95, n - 1) / (n - 1))


def season(d):
    return d.year if d.month >= 7 else d.year - 1


def num(x):
    return float(x) if x not in ("", None) else float("nan")


def read_levels(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["date"] = dt.date.fromisoformat(r["date"][:10])
        for k in ("seen", "usable"):
            if k in r:
                r[k] = str(r[k]).lower() == "true"
    return rows


def get_gauge():
    """Fresh download, in lidar heights (NAVD88 m)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"powell_gauge_{dt.date.today().isoformat()}.csv"
    if not f.exists():
        urllib.request.urlretrieve(GAUGE_URL, f)
    with open(f) as fh:
        return {dt.date.fromisoformat(r["datetime"][:10]): float(r["pool elevation"]) * FT + NAVD_OFFSET
                for r in csv.DictReader(fh) if r["pool elevation"]}


def hb5(r, sigma):
    """Shares of residuals inside 1 and 2 sigma. r is error minus its mean."""
    a = float(np.mean(np.abs(r) <= sigma))
    b = float(np.mean(np.abs(r) <= 2 * sigma))
    return a, b, bool(0.55 <= a <= 0.80 and b >= 0.90)


def score_set(d, listed):
    """d: dict of arrays date, seen, usable, gauge, level, sigma. listed: boolean mask of scenes in this set."""
    u = listed & d["usable"]
    n = int(u.sum())
    e = d["level"][u] - d["gauge"][u]
    out = {"listed": int(listed.sum()), "usable": n, "hb2_share": n / max(int(listed.sum()), 1)}
    out["hb2_pass"] = out["hb2_share"] >= 0.5
    out["hb3_rmse_m"] = pair_rmse(e)
    out["hb3"] = "not scored" if n < 15 else bool(out["hb3_rmse_m"] <= 2.0)
    rng = np.ptp(d["gauge"][u]) if n else float("nan")
    out["hb3_share_of_range"] = out["hb3_rmse_m"] / rng if n > 1 and rng > 0 else float("nan")
    if n >= 2:
        r = e - e.mean()
        out["hb5_in_1sigma"], out["hb5_in_2sigma"], out["hb5_pass"] = hb5(r, d["sigma"][u])
    return out


def side_numbers(d, listed, loo, summer):
    u = listed & d["usable"]
    e = d["level"][u] - d["gauge"][u]
    g, lv = d["gauge"][u], d["level"][u]
    s = {"error_std": float(np.std(e, ddof=1)),
         "mean_error_with_offset": float(e.mean()),
         "mean_error_without_offset": float(e.mean() + NAVD_OFFSET)}
    lr = stats.linregress(g, lv)
    s["slope"], s["slope_se"] = float(lr.slope), float(lr.stderr)
    dates = d["date"][u]
    by_wall = {}
    for r in loo:
        by_wall.setdefault(r["wall_left_out"], {})[r["date"]] = num(r["level_m"])
    vals = {}
    for w, m in by_wall.items():
        lw = np.array([m.get(x, np.nan) for x in dates])
        ok = np.isfinite(lw)
        if ok.sum() >= 2:
            vals[w] = pair_rmse(lw[ok] - d["gauge"][u][ok])
    if vals:
        lo, hi = min(vals, key=vals.get), max(vals, key=vals.get)
        s["loo_lowest"], s["loo_highest"] = (lo, vals[lo]), (hi, vals[hi])
    for c in EXPLORATORY:
        if c in d:
            x = d[c][u]
            ok = np.isfinite(x)
            s[c] = pair_rmse(x[ok] - g[ok]) if ok.sum() >= 2 else float("nan")
    s["summer_usable"] = f"{sum(r['usable'] for r in summer)} of {len(summer)}"
    day = np.array([(x - dt.date(season(x), 12, 1)).days for x in dates])
    for name, x in (("gauge_level", g), ("day_of_season", day), ("ramp_m", d["ramp"][u])):
        s[f"corr_error_{name}"] = float(np.corrcoef(e, x)[0, 1]) if np.std(x) > 0 else float("nan")
    return s


def guesses(d, listed, seed=0):
    """Same pair_rmse, same scenes."""
    u = listed & d["usable"]
    g = d["gauge"][u]
    res = {"same_level_every_day": pair_rmse(g.mean() - g)}
    seasons = {}                                            # previous winter = mean gauge of all listed scenes
    for x, gg in zip(d["date"], d["gauge"]):
        seasons.setdefault(season(x), []).append(gg)
    prev = np.array([np.mean(seasons[season(x) - 1]) if season(x) - 1 in seasons else np.nan for x in d["date"][u]])
    ok = np.isfinite(prev)
    if ok.sum() >= 2:
        res["previous_winter_mean"] = pair_rmse(prev[ok] - g[ok])
        res["shadow_on_that_smaller_set"] = pair_rmse(d["level"][u][ok] - g[ok])
        res["smaller_set_n"] = int(ok.sum())
    rng = np.random.default_rng(seed)
    lv = d["level"][u].copy()
    sh = []
    for _ in range(10000):
        rng.shuffle(lv)
        sh.append(pair_rmse(lv - g))
    res["shuffled_dates_p5"] = float(np.percentile(sh, 5))
    return res


def clean(x):
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return None if not np.isfinite(x) else float(x)
    if isinstance(x, (np.bool_, np.integer)):
        return x.item()
    return x


def main():
    if not (CACHE / "LOCK2").exists():
        sys.exit("Refusing to run: outputs/cache/LOCK2 does not exist. The main session creates it after the levels are committed.")
    rows = read_levels(OUT / "levels.csv")
    loo = read_levels(OUT / "levels_loo.csv")
    summer = read_levels(OUT / "summer_levels.csv")
    gauge = get_gauge()
    d = {"date": np.array([r["date"] for r in rows]),
         "seen": np.array([r["seen"] for r in rows]),
         "usable": np.array([r["usable"] for r in rows]),
         "gauge": np.array([gauge.get(r["date"], np.nan) for r in rows]),
         "level": np.array([num(r["level_m"]) for r in rows]),
         "sigma": np.array([num(r["sigma_m"]) for r in rows]),
         "ramp": np.array([num(r["ramp_m"]) for r in rows])}
    for c in EXPLORATORY:
        d[c] = np.array([num(r[c]) for r in rows])
    assert not np.isnan(d["gauge"][d["usable"]]).any(), "gauge missing on a usable date"
    sets = {"unseen (decides)": ~d["seen"], "all": np.ones(len(rows), bool)}
    result = {}
    for name, m in sets.items():                            # printed before any result
        n = int((m & d["usable"]).sum())
        print(f"{name}: usable scenes {n}; true pair RMSE that passes 95% of the time: "
              f"{pass_rmse(n):.2f} m" if n > 1 else f"{name}: usable scenes {n}")
    for name, m in sets.items():
        result[name] = {"score": score_set(d, m)}
        if (m & d["usable"]).sum() >= 3:                    # too few scenes for the side numbers
            result[name].update(side=side_numbers(d, m, loo, summer), guesses=guesses(d, m))
        print(f"\n== {name}\n{json.dumps(clean(result[name]), indent=1)}")
    (OUT / "score.json").write_text(json.dumps(clean(result), indent=1))
    with open(OUT / "score_table.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "seen", "usable", "gauge_m", "level_m", "error_m", "sigma_m"])
        for i in range(len(rows)):
            w.writerow([d["date"][i], d["seen"][i], d["usable"][i], d["gauge"][i], d["level"][i],
                        d["level"][i] - d["gauge"][i], d["sigma"][i]])


def check():
    rng = np.random.default_rng(0)
    e = rng.normal(0, 1.3, 40)
    brute = np.sqrt(np.mean([(e[i] - e[j]) ** 2 for i in range(40) for j in range(i + 1, 40)]))
    assert abs(pair_rmse(e) - brute) < 1e-12
    assert abs(pair_rmse(e) - np.sqrt(2) * np.std(e, ddof=1)) < 1e-12
    assert abs(pass_rmse(40) - 1.69) < 0.02

    def series(n, sd=1.0):
        gauge = 1090 + np.cumsum(rng.normal(0, 0.3, n))
        start = dt.date(2014, 12, 5)
        return {"date": np.array([start + dt.timedelta(days=i * 120) for i in range(n)]),
                "seen": np.zeros(n, bool), "usable": np.ones(n, bool), "gauge": gauge,
                "level": gauge + 0.4 + rng.normal(0, sd, n), "sigma": np.full(n, sd), "ramp": np.full(n, 20.0)}

    d = series(40)
    a = score_set(d, np.ones(40, bool))
    d2 = dict(d, level=d["level"] + 5)
    b = score_set(d2, np.ones(40, bool))
    for k in ("hb3_rmse_m", "hb5_in_1sigma", "hb5_in_2sigma", "hb3_share_of_range"):
        assert abs(a[k] - b[k]) < 1e-9, k
    assert a["hb3"] is True and abs(a["hb3_rmse_m"] - np.sqrt(2)) < 0.4
    assert series(14)["usable"].sum() == 14 and score_set(series(14), np.ones(14, bool))["hb3"] == "not scored"
    assert score_set(series(15), np.ones(15, bool))["hb3"] != "not scored"
    n = 5000                                                # honest bars: error drawn from each scene's own sigma
    sig = rng.uniform(0.5, 2.0, n)
    r = rng.normal(0, sig)
    s1, s2, _ = hb5(r - r.mean(), sig)
    assert abs(s1 - 0.68) < 0.03 and abs(s2 - 0.95) < 0.02, (s1, s2)
    d["level_no_align"] = d["level"] + 1                    # side numbers and guesses run without error
    loo = [{"date": x, "wall_left_out": str(w), "level_m": str(l + w * 0.1)} for x, l in zip(d["date"], d["level"]) for w in range(3)]
    side = side_numbers(d, np.ones(40, bool), loo, [{"usable": False}] * 11)
    assert side["summer_usable"] == "0 of 11" and abs(side["mean_error_without_offset"] - side["mean_error_with_offset"] - NAVD_OFFSET) < 1e-9
    g = guesses(d, np.ones(40, bool))
    assert g["shuffled_dates_p5"] > 0 and "previous_winter_mean" in g
    print(f"check ok: pair_rmse {pair_rmse(e):.3f}; made-up HB3 {a['hb3_rmse_m']:.2f} m; coverage {s1:.3f} / {s2:.3f}; 14 usable -> not scored")


if __name__ == "__main__":
    check() if sys.argv[1:] == ["check"] else main()
