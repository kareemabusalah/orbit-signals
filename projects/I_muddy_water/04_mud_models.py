"""From colour to mud: which model reads suspended matter (mg/l) best from Sentinel-2 like bands?

Water samples: GLORIA (Lehmann and others 2023, doi 10.1594/PANGAEA.948492, CC BY 4.0), field spectra with lab values.
Whole data sets are held out together, so a model is never tested on a campaign it has seen.
    python projects/I_muddy_water/04_mud_models.py
"""
import json
import warnings
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler
from sklearn.svm import SVR

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
ZIP = HERE.parents[1] / "data" / "water" / "gloria" / "GLORIA-2022.zip"
BANDS = {"B2": (459, 525), "B3": (542, 578), "B4": (650, 680), "B8": (780, 886)}       # the 10 m bands; box averages
# ponytail: box averages instead of the true band curves; use ESA's response table if a model is chosen for the ponds


def load():
    z = zipfile.ZipFile(ZIP)
    read = lambda n: pd.read_csv(z.open(f"GLORIA_2022/GLORIA_{n}.csv"), low_memory=False).set_index("GLORIA_ID")
    m, r, r1, q = read("meta_and_lab"), read("Rrs_mean"), read("Rrs"), read("qc_flags")

    def band(a, c):                                 # mean of repeated spectra where there is one, else the single spectrum
        both = [t[[f"{n}_{w}" for w in range(a, c + 1)]] for t, n in ((r, "Rrs_mean"), (r1, "Rrs"))]
        many, one = (t.mean(axis=1).where(t.notna().mean(axis=1) > 0.15) for t in both)      # many spectra end at 800 to 850 nm
        return many.reindex(m.index).fillna(one.reindex(m.index))

    x = pd.DataFrame({b: band(*w) for b, w in BANDS.items()})
    d = x.join(m[["TSS", "Turbidity", "Dataset_ID", "Organization_ID", "Country"]]).join(q[["Suspect", "Noisy_red", "Baseline_shift"]])
    flag = d[["Suspect", "Noisy_red", "Baseline_shift"]].apply(pd.to_numeric, errors="coerce").fillna(0).sum(axis=1) > 0
    d = d[~flag & (d.TSS > 0) & (d[list(BANDS)] > 1e-5).all(axis=1)]
    return d


def features(d):
    b = np.log10(d[list(BANDS)].to_numpy())
    return np.column_stack([b, b[:, 2] - b[:, 1], b[:, 2] - b[:, 0], b[:, 3] - b[:, 2]])


def models(groups):
    inner = list(GroupKFold(4).split(groups, groups=groups))
    red = [2]
    pick = lambda est, grid: GridSearchCV(est, grid, cv=inner, scoring="neg_median_absolute_error")
    return {
        "average (no picture)": None,
        "red band only, a line": (red, make_pipeline(StandardScaler(), RidgeCV())),
        "regression, squares and products": (slice(None), make_pipeline(StandardScaler(), PolynomialFeatures(2), StandardScaler(), RidgeCV(np.logspace(-2, 4, 13)))),
        "support vector machine": (slice(None), pick(make_pipeline(StandardScaler(), SVR()), {"svr__C": [0.3, 3], "svr__gamma": [0.03, 0.2]})),
        "boosted trees": (slice(None), pick(HistGradientBoostingRegressor(max_iter=150, learning_rate=0.06, random_state=0), {"max_leaf_nodes": [6, 20]})),
        "neural network, 2 layers": (slice(None), make_pipeline(StandardScaler(), MLPRegressor(hidden_layer_sizes=(32, 16), alpha=1.0, max_iter=400, early_stopping=True, random_state=0))),
    }


if __name__ == "__main__":
    d = load()
    X, y, g = features(d), np.log10(d.TSS.to_numpy()), d.Organization_ID.astype(str).to_numpy()
    print(len(d), "samples,", len(set(g)), "groups of people,", d.Country.nunique(), "countries; mud", *np.round(np.percentile(d.TSS, [5, 50, 95]), 1), "mg/l")
    pred = {}
    for tr, te in GroupKFold(6).split(X, y, g):
        for n, m in models(g[tr]).items():
            p = pred.setdefault(n, np.full(len(y), np.nan))
            p[te] = np.median(y[tr]) if m is None else m[1].fit(X[tr][:, m[0]], y[tr]).predict(X[te][:, m[0]])
    res = {}
    for n, p in pred.items():
        e = p - y
        rank = pd.Series(p).corr(pd.Series(y), method="spearman") if n[:7] != "average" else 0.0
        res[n] = dict(typical_error_factor=round(float(10 ** np.median(abs(e))), 2), within_factor_2=round(float(np.mean(abs(e) < np.log10(2))), 3), rank_agreement=round(float(rank), 3))
        print(f"{n:34s} typical error x{res[n]['typical_error_factor']:.2f}   within a factor 2: {res[n]['within_factor_2']:.0%}   rank agreement {rank:.2f}")
    # unlabelled grouping of the spectra by shape: do the groups line up with mud?
    b = d[list(BANDS)].to_numpy()
    k = KMeans(5, n_init=10, random_state=0).fit_predict(StandardScaler().fit_transform(np.log10(b / b.sum(1, keepdims=True))))
    s = pd.Series(d.TSS.to_numpy()).groupby(k).describe(percentiles=[.25, .5, .75])[["count", "25%", "50%", "75%"]].sort_values("50%").round(1)
    print("five colour groups found without labels, and the mud measured in them:\n" + s.to_string())
    share = 1 - pd.Series(y).groupby(k).transform(lambda v: (v - v.mean()) ** 2).mean() / y.var()
    print(f"the groups explain {share:.0%} of the differences in mud")
    (HERE / "outputs" / "mud_models.json").write_text(json.dumps(dict(samples=len(d), models=res, groups_explain=round(float(share), 3)), indent=1))
