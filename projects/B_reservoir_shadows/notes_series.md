# Lake Powell from shadows: eleven winters, 24 December 2026

**Question.** Can the shadow of a canyon wall on the water tell how much a lake has risen or fallen, without looking at the gauge?

**Answer.** Yes, at Lake Powell in winter. The change in level between two images was off by **0.98 m** (root mean square) over a range of 30 m. The mark set beforehand was 2.0 m. All three tests passed, after one rule had to be added on the way (below).

![Eleven winters of shadow levels](outputs/series.png)

## Score

Rules in `PROTOCOL.md`. The levels were published with fingerprints before they were compared with the gauge, and scored once. The 40 images not seen before decide.

| Test | Needed | 40 unseen images | All 43 |
|---|---|---|---|
| HB2, images that can be used | 50% or more | **80%** (32 of 40) | 81% (35 of 43) |
| HB3, error of a level change | 2.0 m or less | **0.98 m** | 0.96 m |
| HB5, errors inside one error bar | 55% to 80% | **69%** | 63% |
| HB5, errors inside two error bars | 90% or more | **97%** | 97% |

**Against simple guesses, same images.** Same level every day: 12.9 m. Level of the previous winter: 12.0 m, where the shadows give 0.99 m. Shadow levels given to random dates: 15.7 m or more in 95% of 10,000 shuffles.

## A rule was added on the way

The series first stopped at its own alignment check: two ways of lining up the images disagreed by 13.4 m, against a limit of 2 m. The cause was snow on four dates. Dates with 15% or more of the land under snow are now left out, and the check then gives 0.15 m.

- The 15% was chosen after seeing which dates failed, but before any winter level was read.
- Those four dates count as not usable in HB2.
- The files of the first run are kept as `alignment_first.csv` and `alignment_summary_first.json`.

## What is wrong with it

- **The level itself is too low by 2.4 m.** Changes are good, absolute heights are not. The cause is not known. Without a gauge reading to correct it, the method gives changes only.
- **Changes come out about 4% too large.** The slope against the gauge is 1.043, with a standard error of 0.011. Over 30 m that is a little more than 1 m. The view angle of the satellite could explain part of it (up to about 0.4 m, a planning estimate). It was not corrected.
- **Eight images could not be used.** Four had snow. In four the shadow was too faint: 13, 18 and 23 December 2020 and 28 December 2023.
- **One lake, one season.** Only places with a tall wall over wide water work, and only with a low winter sun. Nothing here says it works elsewhere.
- **Images from the same winter are not independent.** There are 11 winters, so the sample is smaller than 32 sounds.

## Checks

- The gauge was locked out of the script that reads the levels.
- In June there is no shadow at these places. None of 11 June images gave a level.
- Leaving out any one of the 11 walls gives 0.92 to 1.31 m.
- Separate code gives the same 0.98 m from the published levels.
- A second full run, to show that the files come out the same, has not been done.

## Exploratory, no pass mark

| Variant | Error of a level change |
|---|---|
| Images not lined up | 2.05 m |
| No trend term in each strip | 1.16 m |
| No limit on how much one wall counts | 1.01 m |

Lining the images up mattered most: without it the error would have been over the mark.

## Run it

`03_align.py winter`, `03b_snow.py`, `06_alignment_check.py`, `04_levels.py winter`, `05_score.py`, `07_series_figure.py`. Numbers are in `outputs/score.json` and `outputs/alignment_summary.json`.

Contains modified Copernicus Sentinel data. Terrain: USGS 3DEP lidar. Lake level: US Bureau of Reclamation.
