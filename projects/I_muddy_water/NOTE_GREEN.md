# How far around a new data center does the greenery go?

**Result, 30 December 2026: passed.** Rules were published first (GR1 in PROTOCOL.md) and the land was scored once.

Between 500 and 1,000 m from the roofs, summer NDVI fell by 0.030 more than on land that looked the same far from any data center (57 cases, 86 US campuses, 95% range -0.040 to -0.021). The mark was -0.02, and lower than 95% of draws with fake data centers (-0.006). From 2013-14 to 2015-16, before any was built, the same ring did not change (-0.001).

![Change by distance](outputs/green_rings.png)

| Distance from the roofs | Change while they were built | 95% range | Before anything was built |
|---|---|---|---|
| Roof | -0.456 | -0.514 to -0.396 | -0.007 |
| 1 to 100 m | -0.240 | -0.286 to -0.195 | -0.011 * |
| 100 to 250 m | -0.126 | -0.158 to -0.095 | -0.012 * |
| 250 to 500 m | -0.064 | -0.084 to -0.046 | -0.007 * |
| **500 to 1,000 m (the test)** | **-0.030** | -0.040 to -0.021 | -0.001 |
| 1 to 2 km | -0.012 | -0.021 to -0.005 | -0.002 |

\* Already falling a little more than fake places do. The numbers next to the building therefore hold a small older trend.

Boosted trees said what each place would have done without a data center. The plain mean of land with the same land cover gives nearly the same (-0.031 in the tested ring), so the machine learning was not needed for the answer. It made the test a little sharper.

## What this does not say
**It does not say that data centers caused the loss.** They go where towns are growing. A loss at 500 to 1,000 m can be a later part of the same campus, houses, warehouses, roads or power lines.

Where the clearing date is known (30 campuses), the tested ring was already 0.006 to 0.010 below expectation in the five years before the clearing, and 0.008 to 0.026 below in the five years after. So at those campuses only part of the loss came with the data center.

## How much green land goes? US, 2016 and 2017 to 2025 and 2026
80 new campuses in 51 cases. Share of the open land that was built on or cleared, by distance from the middle of the site (`16_impact.py`, described afterwards, not a test):

| Distance | Gone | 95% range |
|---|---|---|
| Under 500 m, mostly the site itself | **50%** | 44 to 55 |
| 500 m to 1 km | **23%** | 17 to 28 |
| 1 to 2 km | 14% | 10 to 18 |
| 2 to 3 km | 10% | 7 to 13 |
| 3 to 6 km | 8% | 6 to 10 |

Within 1 km, 55 ha more per case than at the rate 3 to 6 km away (44 to 66). 55% of what went was farmland, 28% trees, 17% shrubs and grass.

**Size decides:**

| Roof | Extra land gone within 1 km |
|---|---|
| Under 2 ha | 30 ha (16 to 46) |
| 2 to 5 ha | 51 ha (33 to 71) |
| 5 to 10 ha | 62 ha (48 to 78) |
| Over 10 ha | 103 ha (80 to 126) |

Ten small US sites that were not part of this (GR4) lost less: 12 ha extra (2 to 28), 4 in the middle. The campuses above were found on a map by their large roofs, so they lean towards big projects. This counts all clearing, whoever did it.

## Compared with places where a data center was planned and dropped (2 January 2027)
**Passed.** The same ring, 500 to 1,000 m out, around 139 places where a project was cancelled or suspended (132 cases): **-0.001, against -0.030 around built data centers.** Gap -0.029 (95% range -0.039 to -0.018). Rules were published first (GR2 in PROTOCOL.md).

| Land already developed in 2016, within 2 km | Built | Dropped |
|---|---|---|
| Under 10% | -0.027 (9 places) | +0.011 (29) |
| 10 to 25% | -0.039 (22) | -0.003 (49) |
| 25 to 50% | -0.047 (21) | -0.007 (32) |
| Over 50% | -0.019 (34) | +0.002 (27) |

Before anything was built, the two groups did not differ (-0.002, range -0.008 to 0.005).

So the loss comes with the data center and not only with the kind of place. It still does not say that each plot was cleared because of one. Most dropped projects date from 2024 on, and a place that could be offered then had to be still empty, so the gap may be somewhat too large.

## What stands there now?
77 plots in this ring that lost their green, drawn by area, looked at in photos and in summer 2026 (one reader, Claude, not blind):

| Now | Share of the land |
|---|---|
| Big buildings: data center halls or warehouses, which look alike | 28% (16 to 42) |
| **Still farmland: only the crop or the harvest changed** | **28%** (10 to 49) |
| Cleared, not built yet | 24% (11 to 39) |
| Houses | 7% |
| Shops and offices | 4% |
| Substations | 4% |
| Roads, other | 4% |

At least 9% lies on a data center listed on public maps, which miss some. **So "cleared" was too strong a word for about a quarter of these plots.** The comparison with dropped places holds the same kind of farmland and still shows the gap.

Dropped projects: FracTracker Alliance, National Data Centers Tracker, non-commercial use.

## How much land will a new one clear? (2 January 2027)
**In the US, about 67 ha within 1 km of the middle of the site** (80 campuses). Land 3 to 6 km away changed at a rate that would give about 11 ha.

Rule of thumb, learned on US campuses: hectares = exp(0.197 + 0.372 ln(roof in ha) + 0.626 ln(open land within 1 km in ha)) - 5. Example: 5 ha of roof and 250 ha of open land give about 65 ha, range 29 to 130.

Tested once on 110 new sites outside the US (GR3 in PROTOCOL.md):

| Sites | Formula misses by | Always say 67 ha | 27% of the open land | 11.4 times the roof | In the stated range (80% meant) | Result |
|---|---|---|---|---|---|---|
| All, 98 cases | **26 ha** | 39 | 33 | 34 | 68% | **Passed** (65% needed) |
| Global South, 35 cases | 39 ha | 36 | **33** | 60 | 55% | **Failed** |

**Do not use it in the Global South.** 85% of the sites there lost more land than it says. The likely reason, seen afterwards: land there changes faster anyway (10% of the open land 3 to 6 km away, 3.5% in high income countries).

In the US a test on sites it never saw is **not decided**: 10 usable new sites, 20 needed (GR4). Its miss there was 13 ha, the best simple guess 17.

It counts all clearing near the site, whoever did it. It answers "if it is built". The roof is the one on the map today, not the one on a permit.

## Does the green come back?
Not under the roofs. In the first 100 m the loss was 0.26 one year after the clearing and 0.19 to 0.24 in years 3 to 7. That is little, and later years hold fewer campuses.

## Looked at after the result
- Whole plots were cleared, green did not get thinner everywhere: 9.5% of the tested ring lost more than 0.2 in NDVI, against 3.8% around fake places. The rest did not fall (+0.004, fake places +0.012).
- Not only northern Virginia: -0.021 there (10 cases), -0.032 elsewhere (47 cases).
- Larger half of the campuses -0.039, smaller half -0.023. Without the five campuses that lost most: -0.023.

## Data
Landsat 8 and 9 surface reflectance and the National Land Cover Database 2016, US Geological Survey, through Google Earth Engine. OpenStreetMap (c) contributors, ODbL. Outlines from Epoch AI, CC BY 4.0. Three campuses near the places of the data center promise test are left out.
