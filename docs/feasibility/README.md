# Feasibility checks, 24 Dec 2026

Small checks run before committing time to a project. Earth Engine project `orbit-signals`, metadata and a few small polygons only. **No sales, comps, price or return was touched.** The April 2020 and holiday controls of the parking-lot project were not looked at.

Run with the `gaza` conda environment until `orbit` exists. `costco_pilot.py` and `weather.py` fetch store and lot outlines from OpenStreetMap (ODbL) and cache them; the extracted values are in `data/`.

## 1. Where does free radar pass over in the evening? (`s1_coverage.py`)

60 large US metros, 2017 to 2026, passes per year from Sentinel-1 metadata.

- **Dawn passes exist all ten years at only 16 of 60 metros**: the West, plus Houston. Most of the East, the Midwest and the rest of Texas have none. Dawn images cannot serve as an empty-lot reference there.
- Evening passes reach 20 or more a year in every year at 48 of 60. The count is steady (no change after Sentinel-1B failed) at 27, all in the East, the South, Texas and the eastern Midwest: about 30 a year, or 50 to 60 where two tracks overlap.
- No evening passes from 2022 to 2024: Phoenix, Las Vegas, Salt Lake City. Practically no usable coverage ever: Chicago.
- Local clock time of the evening pass: about 18:00 in winter and 19:00 in summer (17:35 to 19:40 across cities).

## 2. Can it see parked vehicles at all? (`speedway.py`)

Kentucky Speedway, where Ford stored thousands of unfinished trucks. The lot area was chosen from one contrast only (summer 2021 against summer 2019).

| Period | Lot | Ground around it |
|---|---|---|
| 2018 to 2020, empty | -12.0 dB | -9.2 dB |
| May to August 2021, full | about -3.5 dB | -9.1 dB |
| December 2021 to July 2022, empty | about -11.2 dB | -9.3 dB |
| September 2022 to March 2023, full again (not used to choose the area) | about -3.5 dB | -9.0 dB |
| May to December 2023, empty (not used) | about -11.2 dB | -9.4 dB |

A rise of about 8 dB. This is a tightly packed storage lot, not a shop. The lot was already brightening from October 2020 (about -9.5 dB); the cause is not known.

## 3. Can it see an ordinary store lot empty out? (`costco_pilot.py`)

Test written down before any result was seen. US Costco warehouses close at 18:00 on Sundays and 20:30 on weekdays; the pass is at about 19:20. Same store, same orbit, same clock time. 40 warehouses drawn at random in Texas and from Florida to New York, 2017 to 2026.

| Contrast | dB | 95% interval | t | Expected |
|---|---|---|---|---|
| **Primary: lot, Sunday (closed) minus weekday (open)** | **-1.85** | -1.96 to -1.73 | -31 | Negative |
| Placebo: warehouse roof, same days | -0.01 | -0.11 to +0.08 | -0.2 | Zero |
| Second placebo: lot, Mon-Tue minus Wed-Fri | -0.24 | -0.34 to -0.12 | -4.5 | Near zero: **it was not** |
| Lot, other polarisation (VH), Sunday minus weekday | -1.68 | -1.78 to -1.59 | -32 | Negative |
| Lot, Saturday (closed at 18:00 until June 2025) minus weekday | -1.55 | -1.66 to -1.44 | -27 | Negative |

The Sunday lot is darker at 38 of 40 stores. The second placebo missed zero. Friday evenings are the brightest (+0.8 dB) and Monday and Tuesday the dimmest weekdays (+0.3 dB), which fits quieter early-week evenings, but that reading came after the fact.

## 4. Is it precise enough to see growth? (`weather.py`, `passes.py`)

- An open lot is about 53% brighter than a closed one. If brightness rises in line with cars, **5% more cars is about 0.075 dB**. That conversion is an assumption.
- One lot scatters by about 1.3 dB from pass to pass. About 23% of that variance is **shared by every lot in the same pass**. Averaging more stores does not remove it. Rain in the previous 3 or 12 hours explains little (rank correlation about 0.1). Roofs show almost none of it (4%), so it is not calibration.
- Left in, the shared part gives the 40-store index a year-over-year drift of about 0.24 dB a quarter, three times a 5% change in cars. **A single retailer followed through time is too noisy.**
- **Comparing retailers inside the same pass cancels it.** Noise in a year-over-year gap between two retailers: 0.16 dB with 40 lots each, 0.10 with 100, 0.07 with 200.

## 5. Did radar beat the insurance industry's first estimate? (`d_timing.py`)

Days from landfall to the first free radar pass over a hit place, against the day trade press reported Karen Clark & Company's first loss figure, 11 US hurricanes. Landfall times are from memory; pass times are from image metadata.

| Storm | Led by | First radar pass over any hit place | Range across places | First industry estimate | Image first? |
|---|---|---|---|---|---|
| Harvey 2017 | Flood | 2.9 | 2.9 to 9.9 | about 6 (1 Sep) | Yes |
| Irma 2017 | Wind and surge | 0.2 | 0.2 | about 4 (14 Sep) | Yes |
| Florence 2018 | Flood | 0.0 | 0.0 | about 3 (17 Sep) | Yes |
| Michael 2018 | Wind | 0.8 | 0.8 | about 1 (11 Oct) | About the same day |
| Laura 2020 | Wind and surge | 4.8 | 4.8 | 4 or less (by 31 Aug) | No |
| Ida 2021 (Gulf) | Wind | 4.3 | 4.3 to 11.3 | about 3 (1 Sep) | No |
| Ian 2022 | Surge and wind | 4.2 | 4.2 | about 2 (30 Sep) | No |
| Idalia 2023 | Surge | 4.5 | 4.5 to 9.5 | about 2 (1 Sep) | No |
| Beryl 2024 | Wind | 2.6 | 2.6 | about 3 (11 Jul) | By hours |
| Helene 2024 | Surge and flood | 6.9 (Asheville) | 6.9 to 11.9 | about 5 (2 Oct) | No |
| Milton 2024 | Wind and surge | 1.5 | 1.5 | about 4 (14 Oct) | Yes |

Radar was first at 5, about the same day at 1 and later at 5. Of the 5, only Harvey and Florence were mainly floods, the damage this radar can see. A project on disaster losses was dropped on this evidence.

## 6. Can it be done without Earth Engine?

Yes. Microsoft's Planetary Computer serves terrain-corrected Sentinel-1 (`sentinel-1-rtc`) through a public STAC search. A read token was issued without an account and a file opened. Dallas had 24 to 30 scenes a year there, close to Earth Engine's count.

## What this means for pre-registration

These results are known before the parking-lot project's protocol is frozen. `PROTOCOL.md` must say so: the 40 pilot warehouses, the Sunday contrast, the weekday profile and the noise figures.
