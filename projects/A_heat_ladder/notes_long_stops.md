# Long furnace stops, seen from orbit (HA12)

Run once on 30 December 2026. The rules were in `PROTOCOL.md` and on the ledger before any heat image of these plants was opened.

**Question.** When documents say a blast furnace stopped for 90 days or more, does its heat go away in free satellite images?

**Result: passed, all three marks.** 21 stops at 14 plants in the US, Europe and Japan.

| | Mark | Result |
|---|---|---|
| Stops that look cold | 70% or more | **81%** (17 of 21) |
| Same furnace, same days, other years, no stop known | 30% or fewer look cold | **12%** |
| Gap | low end of the 95% range above 20 points | **69 points** (47 to 86) |

"Cold" means heat in 10% or fewer of at least 5 clear images. Over all windows, 31 of 479 clear images showed heat during the stops and 774 of 1,560 in the other years.

![Share of clear images with heat, during the stop and in other years](outputs/long_stops.png)

## What was shown beside it

- **Telling furnaces apart matters.** Asking only whether any furnace of the plant is hot finds 7 of 21 stops, because the neighbours keep running. That would have failed.
- **Neighbour furnaces in the same weeks:** 2 of 15 were called cold (IJmuiden 7 and Dabrowa 3). Weather or season does not explain the result.
- Stops with a later restart: 9 of 11 found. Stops without one: 8 of 10.

## The four misses

- **Granite City A, 2020:** heat in 18 of 33 images. Its outline is 4 m from furnace B, which kept running. Most of these images have only one or two hot pixels, so spill-over from B is likely. It was not tested.
- **Indiana Harbor 3, from Dec 2019:** 4 of 16. Heat on 22 December, twice in early January and once on 15 March. The cause is not known.
- **Port Talbot 5, 2018:** 2 of 7. The outline is a box on a map point and could not be checked on a photo.
- **Gent B, 2020:** 1 of 8. With so few images, one is enough to miss.

## Weak points

- **Two of the 17 say nothing.** IJmuiden 6 and Kure 2 hardly ever show heat, running or not. They count as found, and their other years count against the test. Without them: 15 of 19 found, 3% of the other years called cold (worked out after the result).
- **A cold furnace is not proof of a stop.** Running furnaces show heat in anything from 1% to 94% of clear images. In Cleveland a few cold images in a row mean something. At Chiba or IJmuiden they do not.
- **These are known, long, reported stops.** The test does not say how fast a stop could be noticed, nor how many false alarms a live watch would give.
- **The test was written by Claude, who knew the stop dates.** The outlines were drawn by agents that were not given them, but some saw stop dates by accident in search results.
- **Some places are inferred.** Dunkirk's numbers come from a photo caption and from size. Great Lakes B2, Kokura 2 and Kure 2 are each read as two places together. Port Talbot and Dabrowa are boxes on OpenStreetMap points. Without all of these: 10 of 13 found, 12% called cold, gap 65 points (worked out after the result).
- **9 of 30 documented stops were left out** because the furnace could not be placed: Hamilton, Taranto, Krakow, Dunaujvaros, Monclova.
- Not every page behind a stop date was opened by the main session.

## Files

Rules and code: `07_long_stops.py`. Stop dates: `long_stops/stops.csv`. Outlines and their sources: `sites/bf/`. Every clear image: `long_stops/images.csv`. Every window: `long_stops/windows.csv`. All numbers: `long_stops/result.json`. Those marked "after the result" are not in it; they come from the same tables.

Contains modified Copernicus Sentinel data and Landsat data from the US Geological Survey, read through Google Earth Engine. Some furnace places are from OpenStreetMap (c) contributors, ODbL.
