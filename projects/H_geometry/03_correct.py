"""How far off are raw frames, and how much does a correction help at places it never saw?   Usage: 03_correct.py check | practice | test
Compared: nothing, one plain shift, a six-number adjustment in the image (the usual fix for such camera files), and the frame camera of camera.py moved and turned to fit. Each fifth of the area is predicted from the other four."""
import importlib.util
import json
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, "projects/H_geometry")
from camera import fit, project

s = importlib.util.spec_from_file_location("match", "projects/H_geometry/02_match.py")
M = importlib.util.module_from_spec(s)
s.loader.exec_module(M)
GOOD, CLEAR = .5, .1                            # a match counts if it is at least GOOD and CLEAR better than the next best place
PIXEL = 3.9                                     # metres on the ground, about
SIGMA = np.array([20, 20, 20, 1e-4, 1e-4, 5e-4, 30.])      # how far the camera may move (m), turn (rad; 1e-4 is about 50 m sideways, or 1 m at the frame edge for the last one) and zoom (pixels)


def local(x, y, z, x0, y0):
    """Metres east, north and up from the middle, with the earth's curve taken off."""
    e, n = x - x0, y - y0
    return np.column_stack([e, n, z - (e ** 2 + n ** 2) / (2 * 6371e3)])


def copy(where, x0, y0, rows, cols):
    """The frame camera, about 500 km up, that best repeats the supplied camera file. Returns it and how well it repeats it, in pixels."""
    g = np.linspace(-9000, 9000, 9)
    X, Y, Z = (a.ravel() for a in np.meshgrid(x0 + g, y0 + g, [1200., 1800., 2400.]))
    r, c = where(X, Y, Z)
    G, I = local(X, Y, Z, x0, y0), np.column_stack([c - cols / 2, r - rows / 2])
    up = [np.array(where(x0, y0, z)).ravel()[::-1] for z in (1200., 2400.)]
    J = np.array([np.array(where(x0 + d[0], y0 + d[1], 1800.)).ravel()[::-1] - np.array(where(x0, y0, 1800.)).ravel()[::-1] for d in ((100, 0), (0, 100))]).T / 100    # pixels per metre
    lean = np.linalg.solve(J, up[1] - up[0]) / 1200                    # metres the ground point seems to move per metre of height
    H = 5e5
    start = np.r_[-lean * H, H, 0, 0, 0, H * np.sqrt(abs(np.linalg.det(J)))]
    scale = np.array([1e4, 1e4, 1e4, 1e-2, 1e-2, 1e-1, 1e3])
    best = None
    for k in np.linspace(-np.pi, np.pi, 24, endpoint=False):
        b = start.copy()
        b[5] = k
        b[3:6] = least_squares(lambda u: (project(np.r_[b[:3], b[3:6] + u, b[6]], G) - I).ravel() / 1e3, np.zeros(3), method="lm").x + b[3:6]      # first aim at the scene
        # the satellite stays within about 30 km of 500 km up: without that, the best fit to a stitched frame is a nonsense camera 81 km up
        q = least_squares(lambda u: np.r_[(project(b + scale * u, G) - I).ravel(), np.array([.5, .5, .33]) * u[:3] * len(G) ** .5], np.zeros(7), method="lm", max_nfev=400)
        if best is None or q.cost < best[0]:
            best = q.cost, b + scale * q.x
    return best[1], float(np.sqrt((((project(best[1], G) - I)) ** 2).sum(1).mean()))


def folds(x, y):
    """Five strips of equal count along the longer side of the area."""
    a = x if np.ptp(x) > np.ptp(y) else y
    return np.argsort(np.argsort(a)) * 5 // len(a)


def compare(where, rows, cols, A):
    """A: x, y, z, east, north of good matches. Returns the misses in metres at held-out places for each way, and the camera's repeat error."""
    x, y, z, e, n = A.T
    x0, y0 = x.mean(), y.mean()
    cam, repeat = copy(where, x0, y0, rows, cols)
    G = local(x, y, z, x0, y0)
    pix = lambda a, b: np.column_stack(where(a, b, z))[:, ::-1]                        # column, row by the supplied camera file
    here, seen = pix(x, y), pix(x + e, y + n)                                          # where the place should be, and where the frame shows it
    k, out = folds(x, y), {"none": np.column_stack([e, n]), "shift": np.zeros((len(x), 2)), "six": np.zeros((len(x), 2)), "camera": np.zeros((len(x), 2))}
    for f in range(5):
        a, b = k != f, k == f
        out["shift"][b] = np.column_stack([e, n])[b] - [np.median(e[a]), np.median(n[a])]
        D = np.column_stack([np.ones(len(x)), here / 1e3])
        six = np.linalg.lstsq(D[a], (seen - here)[a], rcond=None)[0]
        new, _ = fit(G[a], project(cam, G[a]) + seen[a] - here[a], cam, SIGMA, .7)     # only the change of the camera is used, so its repeat error drops out
        J = np.stack([(pix(x + 10, y) - here)[b], (pix(x, y + 10) - here)[b]], 2) / 10
        for name, moved in (("six", D[b] @ six), ("camera", project(new, G[b]) - project(cam, G[b]))):
            out[name][b] = np.linalg.solve(J, ((seen - here)[b] - moved)[..., None])[..., 0]
    return out, repeat


rms = lambda v: float(np.sqrt((v ** 2).sum(1).mean()))


def run(scene):
    import rasterio, glob
    A = np.load(f"{M.F.CACHE}/{scene}.npy")
    W = np.load(f"{M.F.CACHE}/{scene}_wrong_sun.npy")
    good = lambda q: (q[:, 5] >= GOOD) & (q[:, 5] - q[:, 6] >= CLEAR)
    look, _, _ = M.frame(scene)
    with rasterio.open([f for f in glob.glob(f"{M.F.CACHE}/{scene}/*.tif") if "udm" not in f][0]) as d:
        rows, cols = d.shape
    out, repeat = compare(look.where, rows, cols, A[good(A)][:, :5])
    r = np.random.default_rng(1)
    gain = {"six": [], "camera": []}
    for _ in range(2000):
        i = r.integers(0, len(out["shift"]), len(out["shift"]))
        for g in gain:
            gain[g].append(rms(out["shift"][i]) - rms(out[g][i]))
    return dict(chips=len(A), good=int(good(A).sum()), good_wrong_sun=int(good(W).sum()), median_east=round(float(np.median(out["none"][:, 0])), 2), median_north=round(float(np.median(out["none"][:, 1])), 2),
                rms_m={k: round(rms(v), 2) for k, v in out.items()}, better_than_shift_m={g: [round(float(v), 2) for v in np.quantile(gain[g], [.025, .5, .975])] for g in gain}, camera_repeats_file_px=round(repeat, 2))


def check():
    """A made-up frame whose camera is moved and turned a little: the fit must find it, a shift must not be enough."""
    r = np.random.default_rng(0)
    true = np.array([5e4, 2e3, 5e5, 1e-3, -.098, .2, 1.3e5])

    def where(x, y, z):
        p = project(true, local(np.ravel(x).astype(float), np.ravel(y).astype(float), np.ravel(z) * np.ones(np.size(x)), 0, 0))
        return p[:, 1] + 2652, p[:, 0] + 4440
    x, y, z = r.uniform(-9000, 9000, 60), r.uniform(-9000, 9000, 60), r.uniform(1200, 2400, 60)
    wrong = true + np.array([0, 0, 0, 2e-5, 2e-5, 4e-4, 0])
    G = local(x, y, z, 0, 0)
    J = np.array([np.column_stack(where(x + a, y + b, z))[:, ::-1] - np.column_stack(where(x, y, z))[:, ::-1] for a, b in ((10, 0), (0, 10))]).transpose(1, 2, 0) / 10
    move = np.linalg.solve(J, (project(wrong, G) - project(true, G))[..., None])[..., 0] + r.normal(0, .3, (60, 2))
    out, repeat = compare(where, 5304, 8880, np.column_stack([x, y, z, move]))
    print("made-up frame:", {k: round(rms(v), 2) for k, v in out.items()}, "repeat", round(repeat, 3))
    assert abs(copy(where, 0, 0, 5304, 8880)[0][2] / true[2] - 1) < .02      # the height comes out right too
    assert repeat < .05 and rms(out["camera"]) < .8 and rms(out["shift"]) > 1.5


if __name__ == "__main__":
    act = sys.argv[1]
    check()
    if act in ("practice", "test"):
        R = {s: run(s) for s in {"practice": M.F.PRACTICE, "test": M.F.TEST}[act]}
        json.dump(R, open(f"projects/H_geometry/outputs/{act}.json", "w"), indent=1)
        for k, v in R.items():
            print(k, v)
