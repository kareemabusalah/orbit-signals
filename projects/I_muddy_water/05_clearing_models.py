"""Clearing date again, now learned. Every model sees the same 36 months around a date and says: was the ground cleared here?

The date with the highest score is the answer for the site. Sites are held out whole (10 folds). Truth: dates of Epoch AI.
    python projects/I_muddy_water/05_clearing_models.py          regression, support vector machine, trees, network; writes the input file
    <python with torch> projects/I_muddy_water/05_clearing_models.py cnn     the convolutional network on the same input file
"""
import datetime as dt
import json
import sys
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
NPZ, RES = HERE / "outputs" / "cache" / "clearing.npz", HERE / "outputs" / "clearing_models.json"
M0, N, W = 2016 * 12, 131, 18                       # months counted from January 2016 to November 2026; half window
NAMES = ("bare or built, mean of the buildings", "bare or built, highest building", "NDVI, mean", "NDVI, lowest building")


def month(s):
    return int(s[:4]) * 12 + int(s[5:7]) - 1 - M0


def monthly(rows):
    """4 x N: median over the clear images of a month, gaps filled in a straight line, ends held."""
    by = {}
    for t, _, o, v in rows:
        by.setdefault(t, []).append((o, v))
    a = [[] for _ in range(N)]
    for t, q in by.items():
        q = np.array(q)
        if 0 <= month(t) < N:
            a[month(t)].append((q[:, 0].mean(), q[:, 0].max(), q[:, 1].mean(), q[:, 1].min()))
    out, k = np.empty((4, N)), [i for i in range(N) if a[i]]
    med = np.array([np.median(a[i], axis=0) for i in k])
    for c in range(4):
        out[c] = np.interp(range(N), k, med[:, c])
    return out


def windows(x):
    """One 4 x 36 window for every month from January 2017 on. Months outside the record repeat the same month of the nearest year."""
    ix = lambda j: j if 0 <= j < N else (j % 12 if j < 0 else N - 12 + (j - N) % 12)
    return np.stack([x[:, [ix(j) for j in range(m - W, m + W)]] for m in range(12, N)])


def build():
    import importlib.util
    import re
    spec = importlib.util.spec_from_file_location("clearing", HERE / "03_clearing.py")
    c = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c)
    S = c.epoch_sites()
    X = np.stack([windows(monthly(json.loads((c.CACHE / (re.sub(r"\W+", "_", s) + ".json")).read_text()))) for s in S])
    np.savez(NPZ, X=X, day=np.array([dt.date.fromisoformat(d).toordinal() for d, _ in S.values()]), site=np.array(list(S)))


def data():
    z = np.load(NPZ)
    mid = np.array([dt.date(*(divmod(m + M0, 12)[0], m % 12 + 1, 1)).toordinal() for m in range(12, N)])     # window centre: first day of a month
    gap = np.abs(mid[None] - z["day"][:, None])
    return z["X"], z["day"], z["site"], mid, (gap <= 46).astype(int), (gap > 46) & (gap <= 150)     # label; months too close to call are not trained on


def folds(n, k=10):
    p = np.random.default_rng(0).permutation(n)
    return [p[i::k] for i in range(k)]


def report(name, P, day, mid, res):
    e = mid[P.argmax(1)] - day
    res[name] = dict(within_60=round(float(np.mean(abs(e) <= 60)), 3), within_120=round(float(np.mean(abs(e) <= 120)), 3), median=float(np.median(e)), over_a_year_off=int(np.sum(abs(e) > 365)), errors=[int(x) for x in e])
    print(f"{name:38s} within 60 days {res[name]['within_60']:.0%}  within 120 days {res[name]['within_120']:.0%}  median {np.median(e):+.0f} days  over a year off {res[name]['over_a_year_off']}", flush=True)


def classic():
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.neural_network import MLPClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import SVC
    build()
    X, day, site, mid, y, skip = data()
    res = {}
    step = lambda c: X[:, :, c, W:W + 12].mean(-1) - X[:, :, c, W - 12:W].mean(-1)
    print(len(day), "sites,", X.shape[1], "months each")
    report("simple step, NDVI", -step(2), day, mid, res)
    report("simple step, land cover model", step(0), day, mid, res)
    F = X.reshape(*X.shape[:2], -1)
    models = {"logistic regression": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.01, class_weight="balanced", max_iter=2000)),
              "support vector machine": lambda: make_pipeline(StandardScaler(), SVC(C=1, class_weight="balanced")),
              "boosted trees": lambda: HistGradientBoostingClassifier(max_iter=100, max_leaf_nodes=8, class_weight="balanced", random_state=0),
              "neural network": lambda: make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(32,), alpha=3, max_iter=150, random_state=0))}
    for n, make in models.items():
        P = np.zeros(y.shape)
        for te in folds(len(day)):
            tr = np.setdiff1d(np.arange(len(day)), te)
            ok = ~skip[tr]
            m = make().fit(F[tr][ok], y[tr][ok])
            q = F[te].reshape(-1, F.shape[-1])
            P[te] = (m.decision_function(q) if hasattr(m, "decision_function") else m.predict_proba(q)[:, 1]).reshape(len(te), -1)
        report(n, P, day, mid, res)
    RES.write_text(json.dumps(res, indent=1))


def net_scores(X, y, skip, new, seed):
    """Train the convolutional network on X, y and score the sites in new."""
    import torch
    from torch import nn
    torch.set_num_threads(4)
    a, b = X[~skip], y[~skip]
    mu, sd = a.mean((0, 2), keepdims=True), a.std((0, 2), keepdims=True)
    t = lambda v: torch.tensor((v - mu) / sd, dtype=torch.float32)
    torch.manual_seed(seed)
    net = nn.Sequential(nn.Conv1d(4, 12, 5, padding=2), nn.ReLU(), nn.MaxPool1d(2), nn.Dropout(0.3), nn.Conv1d(12, 16, 5, padding=2), nn.ReLU(), nn.MaxPool1d(3), nn.Flatten(), nn.Dropout(0.3), nn.Linear(16 * 6, 1))
    opt = torch.optim.AdamW(net.parameters(), 3e-3, weight_decay=0.05)
    loss = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(float((b == 0).sum() / b.sum())))
    A, B = t(a), torch.tensor(b, dtype=torch.float32)
    for _ in range(12):
        for i in torch.randperm(len(A)).split(128):
            opt.zero_grad()
            loss(net(A[i] + 0.1 * torch.randn_like(A[i]))[:, 0], B[i]).backward()
            opt.step()
    net.eval()
    with torch.no_grad():
        return net(t(new.reshape(-1, 4, 2 * W)))[:, 0].numpy().reshape(len(new), -1)


def cnn():
    X, day, site, mid, y, skip = data()
    P = np.zeros(y.shape)
    for seed in range(3):
        for te in folds(len(day)):
            tr = np.setdiff1d(np.arange(len(day)), te)
            P[te] += net_scores(X[tr], y[tr], skip[tr], X[te], seed)
    res = json.loads(RES.read_text())
    report("convolutional network, mean of 3", P, day, mid, res)
    RES.write_text(json.dumps(res, indent=1))


def date(which, land="land", dates="clearing_dates"):
    """Date the campuses that have a pond. Trained on all 38 known sites. Run "date trees" first, then "date cnn" with torch. New sites: "date trees land_world world/near/clearing_dates"."""
    X, day, site, mid, y, skip = data()
    f = HERE / "outputs" / "cache" / ("pond_sites.npz" if land == "land" else f"pond_sites_{land}.npz")
    if which == "trees":
        from sklearn.ensemble import HistGradientBoostingClassifier
        g = {int(p.stem.split("_")[1]): p for p in (HERE / "outputs" / "cache" / land).glob("osm_*.json")}
        ids = sorted(g)
        new = np.stack([windows(monthly(json.loads(g[i].read_text()))) for i in ids])
        m = HistGradientBoostingClassifier(max_iter=100, max_leaf_nodes=8, class_weight="balanced", random_state=0).fit(X[~skip].reshape(-1, 8 * W), y[~skip])
        np.savez(f, X=new, id=ids, trees=m.predict_proba(new.reshape(-1, 8 * W))[:, 1].reshape(len(ids), -1))
        return print(len(ids), "campuses")
    z = np.load(f)
    P = sum(net_scores(X, y, skip, z["X"], s) for s in range(3))
    a, b = mid[P.argmax(1)], mid[z["trees"].argmax(1)]
    rows = [dict(id=int(i), cnn=str(dt.date.fromordinal(int(u))), trees=str(dt.date.fromordinal(int(v))), agree=bool(abs(u - v) <= 62)) for i, u, v in zip(z["id"], a, b)]     # answers are whole months: two months apart at most
    (HERE / "outputs" / f"{dates}.json").write_text(json.dumps(rows, indent=1))
    print(sum(r["agree"] for r in rows), "of", len(rows), "campuses dated the same by both")


def agree():
    """Are dates better when the convolutional network and the trees say nearly the same?"""
    r, site = json.loads(RES.read_text()), data()[2]
    a, b = (np.array(r[n]["errors"]) for n in ("convolutional network, mean of 3", "boosted trees"))
    for d in (60, 90, 120):
        k = abs(a - b) <= d
        print(f"agree within {d} days: {k.sum()} of {len(k)} sites; of these within 60 days of the truth {np.mean(abs(a[k]) <= 60):.0%}, within 120 {np.mean(abs(a[k]) <= 120):.0%}; the others within 120: {np.mean(abs(a[~k]) <= 120):.0%}")
    print("still far off:", [(str(s), int(x)) for s, x, q in zip(site, a, abs(a - b) <= 90) if q and abs(x) > 120])


if __name__ == "__main__":
    x = np.zeros((4, N))
    x[:, 60:] = 1
    w = windows(x)
    assert w.shape == (N - 12, 4, 2 * W) and (w[60 - 12, 0, :W] == 0).all() and (w[60 - 12, 0, W:] == 1).all()     # the change sits in the middle
    date(*sys.argv[2:]) if sys.argv[1:2] == ["date"] else {"cnn": cnn, "agree": agree}.get((sys.argv + [""])[1], classic)()
