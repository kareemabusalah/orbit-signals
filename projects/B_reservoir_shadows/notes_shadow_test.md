# Shadow test: passed, 24 December 2026

**Question.** Can the shadow a canyon wall casts on the water be seen in free 10 m images, and does it move with the lake level?

**Answer.** Yes, at Lake Powell in winter. Rules and pass mark were fixed first (`PROTOCOL.md`, fingerprints on the `ledger` branch).

![Shadow test](outputs/shadow_test.png)

| Image | Official level | Level from the shadow | Off by | Sunlit against shaded, green band | Needed |
|---|---|---|---|---|---|
| 9 Dec 2017 | 1104.8 m | 1102.1 m | -2.7 m | 14.6 times the noise | 5 |
| 7 Dec 2024 | 1089.5 m | 1093.1 m | +3.6 m | 10.2 times | 5 |
| 7 Jan 2023 | 1074.3 m | 1072.1 m | -2.2 m | 9.5 times | 5 |

| Change | Official | From the shadow |
|---|---|---|
| Dec 2017 to Dec 2024 | -15.3 m | -9.0 m |
| Dec 2017 to Jan 2023 | -30.5 m | -30.0 m |
| Dec 2024 to Jan 2023 | -15.2 m | -21.0 m |

All three changes have the right direction. The rule asked for a contrast of 5 in two of three images and the right direction in all three pairs.

**What the numbers mean**

- The method did not use the official level to find the edge. It searched a 90 m range and landed within 2 to 4 m.
- An error of 2 to 4 m of level is 4 to 7 m on the water, about half an image pixel. That is the size of the known misplacement between Sentinel-2 images, so lining the images up is the next thing to fix. The aim is 2 m or better over at least 15 images (HB3).
- Shaded water is only about 0.003 darker in reflectance. Green and blue show it. Near infrared shows nothing.

**Weak points**

- Three images, one lake, one season. This says the shadow can be read, not how well in general.
- The ten places sit on about five separate walls, so they are not ten independent tests.
- The control inside sunlit water was not quite zero in two images: about a sixth of the real contrast. Water just outside the shadow is slightly darker than water further out, probably because the edge is blurred. The summer control showed no shadow, as it should (-0.0008, less than its noise).
- Changes between neighbouring images were off by about 6 m.
- Places were chosen where a tall wall stands over wide water. Most shorelines are not like that.
- The gauge and the lidar may use different height references. That could add up to about 1 m to every level here and has not been checked yet. It does not affect the changes.

**Corrections, 24 December 2026.** Found while planning the full winter series. The pass and its rule do not change. The text above is left as first published.

- **Walls.** By a 500 m rule the ten places sit on 4 walls, not about five. They are less independent than assumed, so the 9 to 15 times ratios are probably too high.
- **Height reference.** Checked now ([notes](notes_datums.md)): the gauge uses NGVD29 and the lidar NAVD88, which is 0.89 m higher here. With that included, the three errors are about -3.6, +2.7 and -3.1 m. The changes stay the same.
- **Clear images.** 43 winter images qualify, not the 42 listed for the test. The gauge file had ended a day before the last one.
- **Blur.** The widest blur the search allowed was 25 m, and two of the three images reached it. The real blur may be wider.
- **Cloud** was checked at Padre Bay only, though some places are more than 20 km away. The three images turned out at least 99% clear at all of them.

**What changed on the way,** all before any test image was opened: a crash fix, lidar downloaded in smaller tiles, and the search widened from one bay to the whole image tile because the bay held only 2 usable places. The log is in `PROTOCOL.md`.

Run `01_spike.py`, then `02_spike_figure.py`.
