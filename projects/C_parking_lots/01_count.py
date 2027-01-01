"""P1: count stores per retailer (USDA SNAP file, OpenStreetMap), radar coverage by metadata only,
outline sample. No radar brightness is read. No price or sales figure is loaded.

Run:  python -B 01_count.py usda | osm | coverage | sample | table | check   (several allowed)
Caches: outputs/cache/ (gitignored). A second run downloads nothing.
"""
import sys
sys.dont_write_bytecode = True
import collections
import datetime as dt
import json
import os
import random
import re
import time
import urllib.parse
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = f"{HERE}/outputs/cache"
USDA_URL = "https://www.fns.usda.gov/sites/default/files/resource-files/snap-retailer-locator-data2005-2025.zip"
UA = "research-script/1.0"
YEARS = list(range(2017, 2027))
random.seed(20261224)

# name -> regex on the normalised store name (upper case, punctuation to space, digits to N).
# Trailing store numbers are allowed; fuel stations, liquor shops and look-alikes ("Sams Food Mart") are not.
NUM = r"(?: (?:NO|T|J|L|LN|[A-Z]?N[A-Z]?))*"


def P(stem, extra=""):
    return re.compile(rf"^(?:{stem})(?: (?:{extra}))*{NUM}$" if extra else rf"^(?:{stem}){NUM}$")


CHAINS = {
    "Costco": P("COSTCO", "WHOLESALE|WAREHOUSE|BUSINESS CENTER|WHOLESALE BUSINESS CENTER"),
    "Sam's Club": P("SAM S CLUB|SAMS CLUB"),
    "BJ's Wholesale": P("BJ S WHOLESALE CLUB|BJS WHOLESALE CLUB|BJ S MEMBERSHIP CLUB", "INC"),
    "Walmart": P("WALMART|WAL MART", "SUPERCENTER|SUPER CENTER|SC|S C|STORE"),
    "Walmart Neighborhood Market": P("WALMART NEIGHBORHOOD MARKET|WALMART NEIGHBORHOOD MKT"),
    "Target": P("TARGET", "STORE|STORES"),
    "Kroger": P("KROGER", "STORE|FOOD STORE|FOOD & PHARMACY|CO"),
    "Meijer": P("MEIJER", "INC|STORE"),
    "Publix": P("PUBLIX", "SUPER MARKETS?|SUPER MARKETS? INC|SUPER MARKET S INC|GREENWISE MARKET"),
    "Safeway": P("SAFEWAY", "FOODS"),
    "Albertsons": P("ALBERTSONS?|ALBERTSON S", "MARKET"),
    "Food Lion": P("FOOD LION", "INC|LLC"),
    "Giant Food": P("GIANT FOOD", "STORE"),
    "Giant Eagle": P("GIANT EAGLE"),
    "Stop & Shop": P("STOP & SHOP|STOP AND SHOP", "MARKET|SUPERMARKET"),
    "Wegmans": P("WEGMANS", "FOOD MARKET"),
    "Winn-Dixie": P("WINN DIXIE", "STORE"),
    "Ingles": P("INGLES MARKETS"),
    "Hy-Vee": P("HY VEE", "FOOD STORE|FOODS|FOOD & DRUGSTORE|DRUGSTORE"),
    "Whole Foods": P("WHOLE FOODS MARKET|WHOLE FOODS MKT"),
    "Trader Joe's": P("TRADER JOE S|TRADER JOES"),
    "Sprouts": P("SPROUTS FARMERS MARKET"),
    "Fred Meyer": P("FRED MEYER"),
    "Smith's": P("SMITH S FOOD & DRUG|SMITHS FOOD & DRUG CENTER|SMITHS FOOD & DRUG|SMITH S MARKETPLACE"),
    "Ralphs": P("RALPHS", "GROCERY COMPANY|GROCERY CO|FRESH FARE"),
    "Harris Teeter": P("HARRIS TEETER", "INC"),
    "H-E-B": P("HEB", "FOOD STORE"),
    "Lidl": P("LIDL"),
    "Aldi": P("ALDI", "INC|FOODS"),
    "Save-A-Lot": P("SAVE A LOT", "FOOD STORES?|FOODS"),
    "Piggly Wiggly": P("PIGGLY WIGGLY", "SUPERMARKET"),
    "WinCo": P("WINCO FOODS"),
    "Schnucks": P("SCHNUCKS"),
    "King Soopers": P("KING SOOPERS"),
    "Vons": P("VONS"),
    "Dollar General": P("DOLLAR GENERAL", "STORE|MARKET"),
    "Dollar Tree": P("DOLLAR TREE", "STORE|PLUS"),
    "Family Dollar": P("FAMILY DOLLAR", "STORES?"),
    "Big Lots": P("BIG LOTS"),
    "Kmart": P("KMART|K MART"),
    "Walgreens": P("WALGREENS?|WALGREEN S"),
    "CVS": P("CVS", "PHARMACY|PHARMACY INC"),
    "Rite Aid": P("RITE AID", "PHARMACY"),
}
# Not in the USDA file (no SNAP authorisation), so counted from OpenStreetMap by brand. Size floor in m2 of building.
OSM = {  # retailer -> (brand regex, building floor m2 [estimate], per-state)
    "Home Depot": ("^The Home Depot$|^Home Depot$", 6000),
    "Lowe's": ("^Lowe's$|^Lowe's Home Improvement$|^Lowes$", 6000),
    "Best Buy": ("^Best Buy$", 1800),
    "Kohl's": ("^Kohl's$|^Kohls$", 4500),
    "Macy's": ("^Macy's$", 5000),
    "Hobby Lobby": ("^Hobby Lobby$", 3000),
    "Tractor Supply": ("^Tractor Supply Co\\.?$|^Tractor Supply Company$", 1500),
    "J.C. Penney": ("^JCPenney$|^J\\. ?C\\. Penney$|^JC Penney$", 4500),
    "Bed Bath & Beyond": ("^Bed Bath & Beyond$", 2000),
    "Michaels": ("^Michaels$", 1500),
}
SIZE_FLOOR = {"Costco": 9000, "Sam's Club": 9000, "BJ's Wholesale": 7000, "Walmart": 6000, "Target": 6000,
              "Walmart Neighborhood Market": 3000}  # others default 1500 [estimates, not from a source]
STATES = ("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH "
          "OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY").split()
STATE_NAMES = ("Alabama Alaska Arizona Arkansas California Colorado Connecticut Delaware Florida Georgia Hawaii Idaho "
               "Illinois Indiana Iowa Kansas Kentucky Louisiana Maine Maryland Massachusetts Michigan Minnesota "
               "Mississippi Missouri Montana Nebraska Nevada|New Hampshire|New Jersey|New Mexico|New York|"
               "North Carolina|North Dakota Ohio Oklahoma Oregon Pennsylvania Rhode Island|South Carolina|"
               "South Dakota|Tennessee Texas Utah Vermont Virginia Washington West Virginia|Wisconsin Wyoming")


def norm(s):
    s = re.sub(r"[^A-Z0-9& ]", " ", s.upper())
    return re.sub(r"\s+", " ", re.sub(r"\d+", "N", s)).strip()


def match_chain(name):
    n = norm(name)
    for c, rx in CHAINS.items():
        if rx.match(n):
            return c, n
    return None, n


def load_usda():
    """Step 1. Chunked read of only the needed columns. Returns one row per accepted USDA record."""
    import zipfile
    d = f"{CACHE}/usda"
    csv = f"{d}/Historical SNAP Retailer Locator Data 2005-2025.csv"
    if not os.path.exists(csv):
        os.makedirs(d, exist_ok=True)
        if not os.path.exists(f"{d}/usda.zip"):
            urllib.request.urlretrieve(USDA_URL, f"{d}/usda.zip")  # plain download, no changed headers
        zipfile.ZipFile(f"{d}/usda.zip").extract(os.path.basename(csv), d)
    cols = ["Record ID", "Store Name", "Store Type", "Street Number", "Street Name", "State", "Zip Code",
            "Latitude", "Longitude", "Authorization Date", "End Date"]
    out, spell = [], collections.Counter()
    nrows = 0
    for ch in pd.read_csv(csv, usecols=cols, chunksize=100_000, encoding="utf-8-sig", dtype=str):
        nrows += len(ch)
        for r in ch.itertuples(index=False):
            c, n = match_chain(r[1] or "")
            if c:
                spell[(c, n)] += 1
                out.append((c, r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10]))
    df = pd.DataFrame(out, columns=["chain", "record_id", "name", "type", "num", "street", "state", "zip",
                                    "lat", "lon", "auth", "end"])
    df["auth"] = pd.to_datetime(df.auth, format="%m/%d/%Y", errors="coerce")
    df["end"] = pd.to_datetime(df.end, format="%m/%d/%Y", errors="coerce")
    df["lat"] = pd.to_numeric(df.lat, errors="coerce")
    df["lon"] = pd.to_numeric(df.lon, errors="coerce")
    # one physical store = chain + street address + zip5, whatever the record id (re-authorisations get new rows)
    df["key"] = (df.chain + "|" + df.num.fillna("").str.strip().str.upper() + "|" +
                 df.street.fillna("").str.strip().str.upper() + "|" + df.zip.fillna("").str[:5])
    return df, spell, nrows


def open_on(df, day):
    """Rows whose authorisation had started and had not ended on `day` (end date is the first day not open)."""
    return df[(df.auth <= day) & (df.end.isna() | (df.end > day))]


def usda_counts(df):
    rows = []
    for c, g in df.groupby("chain"):
        r = {"retailer": c}
        for y in YEARS:
            r[f"listed_{y}"] = open_on(g, pd.Timestamp(y, 1, 1)).key.nunique()
        rows.append(r)
    return pd.DataFrame(rows)


def stage_usda():
    df, spell, nrows = load_usda()
    print(f"USDA rows read: {nrows}; accepted into the {len(CHAINS)} chains: {len(df)}")
    print("end date present on", f"{df.end.notna().mean():.0%}", "of accepted rows; blank end = still authorised")
    pd.DataFrame([(c, n, v) for (c, n), v in sorted(spell.items())], columns=["chain", "spelling", "rows"]
                 ).to_csv(f"{CACHE}/usda_spellings.csv", index=False)
    df.to_csv(f"{CACHE}/usda_stores.csv", index=False)
    cnt = usda_counts(df)
    cnt.to_csv(f"{CACHE}/usda_counts.csv", index=False)
    print(cnt.to_string(index=False))


# ---------------- OpenStreetMap (step 3) ----------------
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter"]


def overpass(q, cache, pause=10):
    if os.path.exists(cache):
        return json.load(open(cache, encoding="utf-8"))
    for url in OVERPASS * 4:
        try:
            req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": q}).encode(),
                                         headers={"User-Agent": UA})
            r = json.load(urllib.request.urlopen(req, timeout=240))
            os.makedirs(os.path.dirname(cache), exist_ok=True)
            json.dump(r, open(cache, "w", encoding="utf-8"))
            time.sleep(pause)
            return r
        except urllib.error.HTTPError as e:
            if e.code == 403:
                raise SystemExit(f"403 from {url}: site refuses automated access, stopping")
            print("  overpass retry:", e.code, url)
            time.sleep(60)
        except Exception as e:
            print("  overpass retry:", str(e)[:80])
            time.sleep(60)
    raise SystemExit("Overpass unavailable")


def stage_osm(retailers=None):
    """Counts of OSM features (shop nodes/ways with the brand name) per state. Counting, one state at a time."""
    rows = []
    for r, (rx, floor) in OSM.items():
        if retailers and r not in retailers:
            continue
        tot = 0
        for st in STATES:
            q = (f'[out:json][timeout:200];area["ISO3166-2"="US-{st}"]->.a;'
                 f'nwr["name"~"{rx}"](area.a);out center tags;')
            res = overpass(q, f"{CACHE}/osm/{r.replace(' ', '_').replace(chr(39), '').replace('&', 'and')}_{st}.json")
            n = len(res["elements"])
            tot += n
            rows.append((r, st, n))
        print(f"{r}: {tot} OSM features with the brand name (nodes and building ways, not de-duplicated)")
    pd.DataFrame(rows, columns=["retailer", "state", "osm_features"]).to_csv(f"{CACHE}/osm_counts.csv", index=False)


def osm_stores():
    """Stores from the cached OSM state files: one row per ~100 m spot (a shop node and its building way count once)."""
    rows = []
    for r in OSM:
        for st in STATES:
            f = f"{CACHE}/osm/{r.replace(' ', '_').replace(chr(39), '').replace('&', 'and')}_{st}.json"
            if os.path.exists(f):
                for e in json.load(open(f, encoding="utf-8"))["elements"]:
                    c = e.get("center") or e
                    if "lat" in c:
                        rows.append((r, round(c["lat"], 3), round(c["lon"], 3), c["lat"], c["lon"]))
    d = pd.DataFrame(rows, columns=["chain", "la", "lo", "lat", "lon"]).drop_duplicates(["chain", "la", "lo"])
    return d.drop(columns=["la", "lo"])


def all_stores():
    st = pd.read_csv(f"{CACHE}/usda_stores.csv", parse_dates=["auth", "end"])
    st = open_on(st, pd.Timestamp(2026, 1, 1)).drop_duplicates("key")[["chain", "lat", "lon"]]
    st = pd.concat([st, osm_stores()])
    return st[(st.lat > 20) & (st.lat < 50) & (st.lon < -60) & (st.lon > -130)]


# ---------------- Sentinel-1 coverage on a 0.25-degree grid (step 4), metadata only ----------------
CELL = 0.25  # degrees, about 20 to 28 km


def cell_of(lat, lon):
    return (int(lat // CELL), int(lon // CELL))


def cell_passes(ci, cj):
    """Ascending (evening) IW VV scenes over a cell centre, 2017-2026, from metadata: {year: n distinct date+track}, {track: n}."""
    import ee
    c = ee.Geometry.Point([(cj + 0.5) * CELL, (ci + 0.5) * CELL])
    col = (ee.ImageCollection("COPERNICUS/S1_GRD").filterBounds(c).filterDate("2017-01-01", "2026-12-24")
           .filter(ee.Filter.eq("instrumentMode", "IW")).filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
           .filter(ee.Filter.eq("orbitProperties_pass", "ASCENDING")))
    info = ee.Dictionary({"t": col.aggregate_array("system:time_start"),
                          "o": col.aggregate_array("relativeOrbitNumber_start")}).getInfo()
    seen = {(dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc).date(), o) for t, o in zip(info["t"], info["o"])}
    years = collections.Counter(d.year for d, _ in seen)
    tracks = collections.Counter(o for _, o in seen)
    return {str(y): years.get(y, 0) for y in YEARS}, {str(k): v for k, v in tracks.items()}


def covered(years):
    a = [years[str(y)] for y in YEARS]
    return min(a) >= 20 and max(a[1:]) <= 1.35 * min(a[1:])


def stage_coverage(chains):
    """Coverage per cell for the cells that hold stores of the named chains (stores open on 1 Jan 2026). Times each chain."""
    from concurrent.futures import ThreadPoolExecutor
    sys.path.insert(0, os.path.abspath(f"{HERE}/../.."))
    import common
    common.start()
    st = all_stores()
    f = f"{CACHE}/s1_cells.json"
    cells = json.load(open(f)) if os.path.exists(f) else {}
    times = []
    for ch in chains:
        t0 = time.time()
        need = sorted({cell_of(a, b) for a, b in zip(st[st.chain == ch].lat, st[st.chain == ch].lon)} - {tuple(map(int, k.split(","))) for k in cells})
        with ThreadPoolExecutor(8) as ex:
            for (i, j), r in zip(need, ex.map(lambda c: cell_passes(*c), need)):
                cells[f"{i},{j}"] = {"years": r[0], "tracks": r[1]}
        json.dump(cells, open(f, "w"))
        times.append((ch, len(need), round(time.time() - t0, 1)))
        print(f"{ch}: {len(need)} new cells in {times[-1][2]} s")
    pd.DataFrame(times, columns=["chain", "new_cells", "seconds"]).to_csv(f"{CACHE}/coverage_times.csv", mode="a", index=False, header=False)


# ---------------- outline sample (step 5) ----------------
def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return (c - h, c + h)


def judge(point, els, floor, own_rx):
    """Pilot rules: building over the size floor near the point; own parking outline within 40 m of it;
    lot = parking minus 30 m around the building, shrunk 10 m; 1 ha or more. Returns (usable, shared, lot_ha)."""
    import geopandas as gpd
    from shapely.geometry import Point, Polygon
    pt = gpd.GeoSeries([Point(point[1], point[0])], crs=4326)
    utm = pt.estimate_utm_crs()
    P_ = pt.to_crs(utm).iloc[0]

    def poly(e):
        g = e.get("geometry", [])
        if e["type"] != "way" or len(g) < 4:
            return None
        p = Polygon([(a["lon"], a["lat"]) for a in g])
        return gpd.GeoSeries([p], crs=4326).to_crs(utm).iloc[0] if p.is_valid else None
    blds, parks, shops = [], [], []
    for e in els:
        t = e.get("tags", {})
        if "building" in t:
            p = poly(e)
            if p is not None and p.distance(P_) < 150:
                blds.append(p)
        if t.get("amenity") == "parking":
            p = poly(e)
            if p is not None:
                parks.append(p)
        if "shop" in t and not re.search(own_rx, t.get("name", ""), re.I):
            c = e.get("center") or (e.get("geometry") or [None])[0] or ({"lat": e["lat"], "lon": e["lon"]} if "lat" in e else None)
            if c:
                shops.append(gpd.GeoSeries([Point(c["lon"], c["lat"])], crs=4326).to_crs(utm).iloc[0])
    blds = [b for b in blds if b.area >= floor]
    if not blds:
        return False, False, 0.0
    b = min(blds, key=lambda x: x.distance(P_))  # nearest big building; USDA points are geocoded, often 40 to 150 m off
    near = [p for p in parks if p.distance(b) < 40]
    if not near:
        return False, False, 0.0
    lot0 = max(near, key=lambda p: p.area)
    lot = lot0.difference(b.buffer(30)).buffer(-10)
    ha = 0.0 if lot.is_empty else lot.area / 1e4
    shared = any(s.distance(lot0) < 40 and not b.buffer(5).contains(s) for s in shops)
    return ha >= 1.0, shared, ha


def stage_sample(chains, n=60):
    """Draw n random covered stores per chain, fetch buildings, parking and shops around them in one query, judge each."""
    st = all_stores()
    cells = json.load(open(f"{CACHE}/s1_cells.json"))
    out = []
    for ch in chains:
        t0 = time.time()
        g = st[st.chain == ch]
        g = g[[f"{i},{j}" in cells and covered(cells[f"{i},{j}"]["years"]) for i, j in (cell_of(a, b) for a, b in zip(g.lat, g.lon))]]
        g = g.sample(min(n, len(g)), random_state=20261224)
        if g.empty:
            continue
        u = "".join(f'way["building"](around:150,{a},{b});way["amenity"="parking"](around:300,{a},{b});'
                    f'nwr["shop"](around:250,{a},{b});' for a, b in zip(g.lat, g.lon))
        res = overpass(f"[out:json][timeout:240];({u});out geom tags;", f"{CACHE}/sample/{ch.replace(' ', '_').replace(chr(39), '').replace('&', 'and')}.json")
        own = re.escape(ch.split()[0].replace("'s", ""))
        k = sh = 0
        for a, b in zip(g.lat, g.lon):
            ok, shared, ha = judge((a, b), res["elements"], SIZE_FLOOR.get(ch, OSM[ch][1] if ch in OSM else 1500), own)
            k += ok
            sh += ok and shared
        lo, hi = wilson(k, len(g))
        out.append((ch, len(g), k, round(lo, 3), round(hi, 3), sh, round(time.time() - t0, 1)))
        print(out[-1])
    pd.DataFrame(out, columns=["retailer", "sample_n", "sample_usable", "ci_lo", "ci_hi", "sample_shared", "seconds"]
                 ).to_csv(f"{CACHE}/sample_results.csv", mode="a", index=False, header=not os.path.exists(f"{CACHE}/sample_results.csv"))

HL = {2017: ("20170701171851", "1 Jul 2017"), 2018: ("20180703231444", "3 Jul 2018"), 2019: ("20190629204036", "29 Jun 2019"),
      2020: ("20200612140057", "12 Jun 2020"), 2021: ("20210624123546", "24 Jun 2021"), 2022: ("20220627020632", "27 Jun 2022"),
      2023: ("20230621054944", "21 Jun 2023"), 2024: ("20240702045656", "2 Jul 2024"), 2025: ("20250702025746", "2 Jul 2025"),
      2026: ("20260708160134", "8 Jul 2026")}

# ---------------- hours proof (step 2) ----------------
WB = "https://web.archive.org/web/"
KIR = "costco.com/warehouse-locations/kirkland-wa-8.html"
HOURS = [  # retailer, year, usable_as_closing_time_proof, closes, link, quote (25 words or fewer), opened, note
    ("Costco", 2017, "no", "", "", "", "no", "no 2017 capture of the Kirkland page. Captures of 9 Nov 2016 and 14 Jan 2018 show the same Sunday close, so 2017 is bracketed, not proven"),
    ("Costco", 2018, "yes", "Sun 18:00; Mon-Fri 20:30", f"{WB}20180114225439/https://www.{KIR}", "Hours M-F 10:00am - 8:30pm Sat. 9:30am - 6:00pm Sun. 10:00am - 6:00pm", "yes", "one warehouse (Kirkland WA #8), capture of 14 Jan 2018. Hours differ by warehouse"),
    ("Costco", 2019, "no", "", "", "", "no", "no 2019 capture; 2018 and 2020 captures show the same hours"),
    ("Costco", 2020, "yes", "Sun 18:00; Mon-Fri 20:30", f"{WB}20201019105921/https://www.{KIR}", "Hours M-F 10:00am - 8:30pm Sat. 9:30am - 6:00pm Sun. 10:00am - 6:00pm", "yes", "capture of 19 Oct 2020"),
    ("Costco", 2021, "yes", "Sun 18:00; Mon-Fri 20:30; Sat 19:00", f"{WB}20211123121134/https://www.{KIR}", "Hours M-F 10:00am - 8:30pm Sat. 9:30am - 7:00pm Sun. 10:00am - 6:00pm", "yes", "capture of 23 Nov 2021; Saturday close already 19:00 here"),
    ("Costco", 2022, "yes", "Sun 18:00; Mon-Fri 20:30", f"{WB}20220409114517/https://www.{KIR}", "Hours M-F 10:00am - 8:30pm Sat. 9:30am - 6:00pm Sun. 10:00am - 6:00pm", "yes", "capture of 9 Apr 2022"),
    ("Costco", 2023, "yes", "Sun 18:00; Mon-Fri 20:30", f"{WB}20230420085137/https://www.{KIR}", "Hours Mon-Fri. 10:00AM - 08:30PM Sat. 09:30AM - 06:00PM Sun. 10:00AM - 06:00PM", "yes", "capture of 20 Apr 2023"),
    ("Costco", 2024, "yes", "Sun 18:00; Mon-Fri 20:30", f"{WB}20241128031810/https://www.{KIR}", "Hours Mon-Fri. 10:00AM - 08:30PM Sat. 09:30AM - 07:00PM Sun. 10:00AM - 06:00PM", "yes", "capture of 28 Nov 2024"),
    ("Costco", 2025, "partly", "Sun 18:00 at Kirkland (Nov 2024 capture); Sun 19:00 at Sunnyvale CA", f"{WB}20250114115509/https://www.costco.com/warehouse-locations/sunnyvale-ca-423.html", "Hours Mon-Fri. 09:00AM - 08:30PM Sat. 09:00AM - 07:00PM Sun. 09:00AM - 07:00PM", "yes", "no 2025 Kirkland capture. Sunnyvale (capture 14 Jan 2025) closes 19:00 on Sunday: closing time differs by warehouse, so a per-store check is needed"),
    ("Costco", 2026, "yes", "Sun 18:00; Mon-Fri 20:30", "https://www.costco.com/warehouse-locations/kirkland-WA-8.html", "Gold Star & Business Member Hours: Sun: 10:00 AM - 6:00 PM", "yes", "live page read on 24 Dec 2026"),
    ("Sam's Club", 2017, "not searched", "", "", "", "no", ""),
    ("Sam's Club", 2018, "no", "", "", "", "no", "one search found only a holiday-season schedule (Sundays 10 am to 7 pm) in a news item that was not opened"),
    ("Sam's Club", 2019, "not searched", "", "", "", "no", ""),
    ("Sam's Club", 2020, "yes", "Sun 18:00; Mon-Sat 20:00", f"{WB}20241206221213/https://corporate.walmart.com/about/samsclub/business/club-hours-update", "Our Sunday hours will remain 10 am - 6 pm.", "yes", "Walmart page dated March 2020 (opening hours 9 am to 8 pm Monday to Saturday from 17 March 2020), read in a Dec 2024 capture"),
    ("Sam's Club", 2021, "not searched", "", "", "", "no", ""),
    ("Sam's Club", 2022, "not searched", "", "", "", "no", ""),
    ("Sam's Club", 2023, "not searched", "", "", "", "no", ""),
    ("Sam's Club", 2024, "not searched", "", "", "", "no", ""),
    ("Sam's Club", 2025, "yes, until 11 Oct", "Sun 18:00 until 11 Oct 2025, then 20:00", "https://www.wsbtv.com/news/trending/sams-club-changes-sunday-operating-hours/RHUB2NEZLFB4BIOHZFRO6CBA3E/", "a majority of clubs will be open from 8 a.m. to 8 p.m.", "yes", "news item of 10 Oct 2025: change takes effect 12 Oct; old hours 10 a.m. to 6 p.m. Passes after 12 Oct 2025 are open at the pass"),
    ("Sam's Club", 2026, "no", "Sun 20:00", "https://www.wsbtv.com/news/trending/sams-club-changes-sunday-operating-hours/RHUB2NEZLFB4BIOHZFRO6CBA3E/", "a majority of clubs will be open from 8 a.m. to 8 p.m.", "yes", "open at the pass on Sundays; not a closing-time chain in 2026"),
]
for y in range(2017, 2027):
    ok = y in (2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2026)
    HOURS.append(("Hobby Lobby", y, "yes" if ok else "no", "closed all day Sunday" if ok else "",
                  f"{WB}{HL[y][0]}/https://www.hobbylobby.com/about-us/our-story" if ok else (f"{WB}{HL[y][0]}/https://www.hobbylobby.com/about-us/our-story"),
                  "All Hobby Lobby stores are closed on Sunday." if ok else "", "yes",
                  f"capture of {HL[y][1]}" if ok else f"capture of {HL[y][1]} is a redirect stub with no hours text; 2024 and 2026 captures say closed on Sunday"))
for r in ["Home Depot", "Lowe's", "Best Buy", "Kohl's", "Macy's", "Tractor Supply", "J.C. Penney", "Michaels"]:
    HOURS.append((r, "2017-2026", "not searched", "", "", "", "no", "no hours page opened; search budget used up before this chain"))


def stage_hours():
    pd.DataFrame(HOURS, columns=["retailer", "year", "proof_of_closing_before_pass", "closes", "link", "quote", "page_opened", "note"]
                 ).to_csv(f"{HERE}/outputs/hours_sources.csv", index=False)
    assert all(len(h[5].split()) <= 25 for h in HOURS)
    print(len(HOURS), "rows written")


def stage_table():
    """store_counts.csv: one row per retailer. Counts are counts only where the source lists stores; usable is an estimate."""
    cnt = pd.read_csv(f"{CACHE}/usda_counts.csv")
    cnt["source"] = "USDA SNAP file (counted, dated 1 Jan each year)"
    o = pd.DataFrame({"retailer": list(OSM)})
    tot, done = {}, {}
    for r in OSM:
        fs = [f"{CACHE}/osm/{r.replace(' ', '_').replace(chr(39), '').replace('&', 'and')}_{st}.json" for st in STATES]
        fs = [f for f in fs if os.path.exists(f)]
        done[r] = len(fs)
        tot[r] = sum(len(json.load(open(f, encoding="utf-8"))["elements"]) for f in fs)
    o["source"] = "OpenStreetMap today (features with the brand name, nodes and ways, not de-duplicated; no past years)"
    o["osm_features_today"] = o.retailer.map(tot)
    o["osm_states_done_of_50"] = o.retailer.map(done)
    t = pd.concat([cnt, o], ignore_index=True)
    st = all_stores()
    cells = json.load(open(f"{CACHE}/s1_cells.json")) if os.path.exists(f"{CACHE}/s1_cells.json") else {}
    cov, trk = {}, {}
    for ch, g in st.groupby("chain"):
        ks = [f"{i},{j}" for i, j in (cell_of(a, b) for a, b in zip(g.lat, g.lon))]
        known = [k for k in ks if k in cells]
        if len(known) == len(ks):  # only claim coverage when every store's cell was queried
            ok = [k for k in ks if covered(cells[k]["years"])]
            cov[ch] = len(ok)
            trk[ch] = len({tr for k in set(ok) for tr in cells[k]["tracks"]})
    t["stores_with_coordinates_2026"] = t.retailer.map(st.groupby("chain").size())
    t["coverage_passed"] = t.retailer.map(cov)
    t["tracks_in_covered_cells"] = t.retailer.map(trk)
    t["size_floor_m2_estimate"] = t.retailer.map(lambda r: SIZE_FLOOR.get(r, OSM[r][1] if r in OSM else 1500))
    f = f"{CACHE}/sample_results.csv"
    if os.path.exists(f):
        sm = pd.read_csv(f).drop_duplicates("retailer", keep="last").set_index("retailer")
        t["sample_n"] = t.retailer.map(sm.sample_n)
        t["sample_usable"] = t.retailer.map(sm.sample_usable)
        t["usable_share_est"] = (t.sample_usable / t.sample_n).round(3)
        t["usable_share_ci95"] = [f"{sm.ci_lo[r]:.2f}-{sm.ci_hi[r]:.2f}" if r in sm.index else "" for r in t.retailer]
        t["usable_stores_est"] = (t.coverage_passed * t.usable_share_est).round(0)
        t["usable_stores_est_range"] = [f"{c * sm.ci_lo[r]:.0f}-{c * sm.ci_hi[r]:.0f}" if r in sm.index and c == c else "" for r, c in zip(t.retailer, t.coverage_passed)]
        t["shared_share_of_usable_est"] = (t.retailer.map(sm.sample_shared) / t.sample_usable).round(3)
    t["note"] = "usable and shared are ESTIMATES from a random sample, not counts"
    t.to_csv(f"{HERE}/outputs/store_counts.csv", index=False)
    print(t.drop(columns=["note", "source"]).to_string(index=False))


def check():
    for s, want in [("Costco Wholesale #123", "Costco"), ("COSTCO", "Costco"), ("Sam's Club #6405", "Sam's Club"),
                    ("SAMS FOOD MART", None), ("Walmart Fuel Station 10", None), ("Target Store T-1234", "Target"),
                    ("Dollar General 12345", "Dollar General"), ("Lowes Foods 12", None), ("Costco Pharmacy 3", None)]:
        assert match_chain(s)[0] == want, (s, match_chain(s))
    d = pd.DataFrame({"auth": pd.to_datetime(["2016-05-01", "2018-01-01"]),
                      "end": pd.to_datetime(["2017-01-01", None]), "key": ["a", "b"]})
    assert list(open_on(d, pd.Timestamp(2017, 1, 1)).key) == [], "end date is the first day closed"
    assert list(open_on(d, pd.Timestamp(2018, 1, 1)).key) == ["b"]
    assert abs(wilson(30, 60)[0] - 0.376) < 0.005, wilson(30, 60)
    print("check ok")


if __name__ == "__main__":
    check()
    for a in sys.argv[1:] or []:
        if a == "usda":
            stage_usda()
        elif a == "table":
            stage_table()
        elif a == "hours":
            stage_hours()
        elif a.startswith("osm"):
            stage_osm(a.split("=")[1].split(",") if "=" in a else None)
        elif a.startswith("sample"):
            stage_sample(a.split("=")[1].split(","))
        elif a.startswith("coverage"):
            stage_coverage(a.split("=")[1].split(",") if "=" in a else ["Costco"])
