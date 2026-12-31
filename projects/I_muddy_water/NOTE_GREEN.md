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

## Does the green come back?
Not under the roofs. In the first 100 m the loss was 0.26 one year after the clearing and 0.19 to 0.24 in years 3 to 7. That is little, and later years hold fewer campuses.

## Looked at after the result
- Whole plots were cleared, green did not get thinner everywhere: 9.5% of the tested ring lost more than 0.2 in NDVI, against 3.8% around fake places. The rest did not fall (+0.004, fake places +0.012).
- Not only northern Virginia: -0.021 there (10 cases), -0.032 elsewhere (47 cases).
- Larger half of the campuses -0.039, smaller half -0.023. Without the five campuses that lost most: -0.023.

## Data
Landsat 8 and 9 surface reflectance and the National Land Cover Database 2016, US Geological Survey, through Google Earth Engine. OpenStreetMap (c) contributors, ODbL. Outlines from Epoch AI, CC BY 4.0. Three campuses near the places of the data center promise test are left out.
