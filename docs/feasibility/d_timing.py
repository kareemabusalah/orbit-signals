"""First Sentinel-1 passes after each US hurricane landfall, at flooded places. Metadata only.

Landfall times are from memory of the NHC reports (UTC) and must be confirmed before use.
"""
import datetime as dt

import ee

ee.Initialize(project="orbit-signals")
U = dt.timezone.utc

EVENTS = [
    ("Harvey 2017", dt.datetime(2017, 8, 26, 3, tzinfo=U),
     {"Rockport (surge/wind)": (28.02, -97.05), "Houston (rain flood)": (29.76, -95.37), "Beaumont (rain flood)": (30.08, -94.13)}),
    ("Irma 2017", dt.datetime(2017, 9, 10, 19, tzinfo=U),
     {"Naples (surge)": (26.14, -81.79), "Jacksonville (river)": (30.33, -81.66)}),
    ("Florence 2018", dt.datetime(2018, 9, 14, 11, tzinfo=U),
     {"Wilmington (rain/river)": (34.23, -77.94), "Lumberton (river)": (34.62, -79.01), "New Bern (surge)": (35.11, -77.04)}),
    ("Michael 2018", dt.datetime(2018, 10, 10, 17, tzinfo=U),
     {"Mexico Beach (surge/wind)": (29.95, -85.42)}),
    ("Laura 2020", dt.datetime(2020, 8, 27, 6, tzinfo=U),
     {"Cameron (surge)": (29.80, -93.33), "Lake Charles (wind)": (30.23, -93.22)}),
    ("Ida 2021", dt.datetime(2021, 8, 29, 17, tzinfo=U),
     {"Houma (surge/wind)": (29.60, -90.72), "LaPlace (surge)": (30.07, -90.48)}),
    ("Ida NE flood 2021", dt.datetime(2021, 9, 2, 2, tzinfo=U),
     {"Central NJ (flash flood)": (40.50, -74.55)}),
    ("Ian 2022", dt.datetime(2022, 9, 28, 19, tzinfo=U),
     {"Fort Myers Beach (surge)": (26.45, -81.95), "Arcadia (river)": (27.22, -81.86), "Orlando (rain flood)": (28.54, -81.38)}),
    ("Idalia 2023", dt.datetime(2023, 8, 30, 12, tzinfo=U),
     {"Steinhatchee (surge)": (29.67, -83.39), "Crystal River (surge)": (28.90, -82.60)}),
    ("Beryl 2024", dt.datetime(2024, 7, 8, 9, tzinfo=U),
     {"Matagorda (wind/surge)": (28.70, -95.97), "Houston (wind)": (29.76, -95.37)}),
    ("Helene 2024", dt.datetime(2024, 9, 27, 3, tzinfo=U),
     {"Steinhatchee (surge)": (29.67, -83.39), "St Petersburg (surge)": (27.77, -82.64), "Asheville (river flood)": (35.57, -82.54)}),
    ("Milton 2024", dt.datetime(2024, 10, 10, 0, 30, tzinfo=U),
     {"Sarasota (surge/wind)": (27.27, -82.55), "Lakeland (rain flood)": (28.04, -81.95)}),
]

iw = (ee.ImageCollection("COPERNICUS/S1_GRD")
      .filter(ee.Filter.eq("instrumentMode", "IW"))
      .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV")))

firsts = {}
for name, t0, places in EVENTS:
    print(f"\n{name}  landfall {t0:%d %b %H:%M} UTC")
    for place, (lat, lon) in places.items():
        col = iw.filterBounds(ee.Geometry.Point([lon, lat])).filterDate(
            t0.strftime("%Y-%m-%dT%H:%M"), (t0 + dt.timedelta(days=20)).strftime("%Y-%m-%dT%H:%M"))
        ts = sorted(set(col.aggregate_array("system:time_start").getInfo()))
        lags, prev = [], None
        for t in ts:
            when = dt.datetime.fromtimestamp(t / 1000, U)
            if prev is None or (when - prev).total_seconds() > 3600:
                lags.append((when - t0).total_seconds() / 86400)
            prev = when
        firsts.setdefault(name, []).append(lags[0] if lags else None)
        print(f"  {place:28s} days after landfall: " + (", ".join(f"{x:.1f}" for x in lags) or "none in 20 days"))

print("\nBest first pass per event (days):")
for k, v in firsts.items():
    good = [x for x in v if x is not None]
    print(f"  {k:20s} {min(good):.1f} (range across places {min(good):.1f} to {max(good):.1f})" if good else f"  {k:20s} none")
