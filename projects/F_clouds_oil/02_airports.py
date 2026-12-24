"""HF0: do the satellite cloud numbers match what airports near the hubs reported? 2022 and 2023. No price is loaded here."""
import gzip
import os
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

# Nearest airport to each hub in NOAA's station list with an hourly record: USAF-WBAN number, hours behind UTC.
AIRPORT = {"Cushing": ("720357-53993", 6), "Patoka": ("724330-03879", 6), "Clovelly": ("722041-12993", 6),
           "Saint James": ("721046-00460", 6), "Houston": ("722436-12906", 6), "Beaumont-Nederland": ("722410-12917", 6),
           "Corpus Christi": ("722510-12924", 6), "Midland": ("722650-23023", 6), "Wink": ("722656-23040", 6),
           "Wichita Falls": ("720404-00134", 6)}
COVER = {"CLR": 0, "SKC": 0, "NSC": 0, "FEW": 1.5 / 8, "SCT": 3.5 / 8, "BKN": 0.75, "OVC": 1, "VV": 1}
YEARS, IN = (2022, 2023), "data/oil/noaa"
SKY = re.compile(r"\b(CLR|SKC|NSC|FEW|SCT|BKN|OVC|VV)(?=\d{3}|\b)")


def cover(line):
    """Highest cloud layer in the airport's own report text, or None if the sky was not reported."""
    m = re.search(r"\b(?:METAR|SPECI)\b(.*)", line)
    got = [COVER[x] for x in SKY.findall(m.group(1).split(" RMK")[0])] if m else []
    return max(got) if got else None


def station(job):
    hub, year = job
    code, back = AIRPORT[hub]
    path = f"{IN}/{code}-{year}.gz"
    if not os.path.exists(path):
        with urllib.request.urlopen(f"https://www.ncei.noaa.gov/pub/data/noaa/{year}/{code}-{year}.gz", timeout=60) as r:
            raw = r.read()
        with open(path + ".part", "wb") as f:
            f.write(raw)
        os.replace(path + ".part", path)
    rows = []
    with gzip.open(path, "rt", encoding="latin-1") as f:
        for line in f:
            t = pd.Timestamp(f"{line[15:23]}T{line[23:27]}") - pd.Timedelta(hours=back)
            c = cover(line)
            if 8 <= t.hour < 17 and c is not None:
                rows.append((t.normalize(), hub, c))
    return pd.DataFrame(rows, columns=["date", "hub", "cloud"])


def weekly(d):
    """Mean over hubs, then Saturday to Friday."""
    return d.unstack().mean(axis=1).resample("W-FRI").mean()


def satellite(first, last, tag=""):
    D = pd.concat([pd.read_csv(f"projects/F_clouds_oil/outputs/cache/{tag}{s}_{y}q{q}.csv").assign(sat=s)
                   for s in ("terra", "aqua") for y in range(first, last + 1) for q in (1, 2, 3, 4)])
    D = D[D.pixels >= 200].assign(date=lambda x: pd.to_datetime(x.date))
    return D.groupby(["date", "hub"]).cloud.mean()


def no_season(s):
    return s - s.groupby(s.index.month).transform("mean")


if __name__ == "__main__":
    assert cover("x METAR KCUH 011755Z 18010KT 10SM FEW020 BKN045 30/20 A2990 RMK OVC010") == 0.75
    assert cover("x METAR KCUH 011755Z 18010KT 10SM CLR 30/20 A2990") == 0 and cover("x METAR KCUH 011755Z 30/20") is None
    with ThreadPoolExecutor(4) as ex:
        A = pd.concat(ex.map(station, [(h, y) for h in AIRPORT for y in YEARS]))
    print("days with a report, by hub:", A.groupby("hub").date.nunique().to_dict())
    air = A.groupby(["date", "hub"]).cloud.mean()
    W = pd.DataFrame({"airport": weekly(air), "satellite": weekly(satellite(*YEARS))}).dropna()
    W.round(4).to_csv("projects/F_clouds_oil/outputs/airport_check.csv")
    N = no_season(W)
    r = N.corr().iloc[0, 1]
    print(f"{len(W)} weeks. Raw correlation {W.corr().iloc[0, 1]:.3f}. HF0, season removed: {r:.3f}.", "PASS" if r >= 0.7 else "FAIL")
    each = pd.DataFrame({"a": air, "s": satellite(*YEARS)}).dropna()
    print("daily correlation by hub:", each.groupby("hub").apply(lambda x: round(x.a.corr(x.s), 2)).to_dict())
