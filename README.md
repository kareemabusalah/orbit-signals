# Orbit Signals

What can free satellite data see, and does it tell markets anything before the official numbers do?

| Project | Question | Status |
|---|---|---|
| **Heat ladder** | Which industrial sites show their heat from orbit, from blast furnaces down to ordinary factories? Do furnace shutdowns show up before companies announce them? | Not started |
| **Reservoir shadows** | Can the shadow a canyon wall casts on a lake give the water level? | Shadow test in progress |
| **Parking lots, ten years later** | Funds have counted cars at stores since about 2011. Is anything left in that signal, and when does it reach the price? | Sensor pilot done |

**First result.** Free radar can see an ordinary store lot empty out. At 38 of 40 Costco warehouses the lot is darker to Sentinel-1 on Sunday evenings, after closing, than at the same time on weekdays. The warehouse roofs show no change. Details and limits: [docs/feasibility](docs/feasibility/README.md).

## How it is done

- Hypotheses, odds and pass rules are fixed before results: [PROTOCOL.md](PROTOCOL.md).
- Predictions are published before the official figure and never edited: the [`ledger` branch](https://github.com/kareemabusalah/orbit-signals/tree/ledger).
- Failed tests are reported like the others.
- Free data only for anything that measures: Sentinel-1 and 2, Landsat, public gauges, company filings.

## Run it

```
conda env create -f environment.yml
conda activate orbit
earthengine authenticate
python common.py
python projects/B_reservoir_shadows/01_spike.py
```

Set your own Earth Engine project in `common.py`.

Code is written with Claude Code as an assistant. The questions, decisions, checks and claims are mine.

Research only. Not investment advice. Contains modified Copernicus Sentinel data. Store and lot outlines from OpenStreetMap contributors (ODbL).
