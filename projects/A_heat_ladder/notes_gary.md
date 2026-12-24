# Gary Works 2020: heat images of four blast furnaces (HA1)

Run once on 24 Dec 2026 with the rules locked in `PROTOCOL.md`. Numbers come from `outputs/gary_result.json` and `outputs/gary_scenes.csv`; those not in the json are printed by `02_gary_figure.py`. 

![Gary Works in 2020](outputs/gary_2020.png)

## 1. Clear images and the score

36 distinct dates were clear: 22 Sentinel-2, 14 Landsat 8. Clear images per window (hot in brackets):

| Furnace | Before | Idle | After |
|---|---|---|---|
| No. 6 | 9 (7 hot) | 6 (0 hot) | 13 (6 hot) |
| No. 8 | 7 (7 hot) | 10 (0 hot) | 13 (8 hot) |

**HA1 missed its pass mark (FAILED).** Both furnaces must pass. The sample is too small to say that the method does not work: 6 of 13 is compatible with a true rate anywhere from 23% to 71% (95% interval), and a furnace that really showed heat 60% of the time would miss the mark about one time in four. Allowing windows of 5 to 13 images was a weakness of the test. A larger study over many furnaces is planned.

- **No. 8 passed:** 7 of 7 hot before, 0 of 10 during the idle window, 8 of 13 after.
- **No. 6 failed on one mark:** 6 of 13 hot after the restart, where 7 were needed. Before was 7 of 9 and idle was 0 of 6, both inside the marks.
- With 6 clear idle images at No. 6, the 10% mark allowed no hot image. It had none.

## 2. Controls

- **Roofs:** 0 hot in 360 roof images (10 roofs, 36 dates). Expected 5% or less.
- **Shuffled dates:** with the before, idle and after labels shuffled 10,000 times, 0.0017 of shuffles at No. 6 and none at No. 8 showed a drop as large as the real one.
- **Earth Engine cross-check:** on 1 Jan 2020 the script's hot-pixel count for No. 14 was 8, and Earth Engine's own count on the same pixels was 8.
- **No. 14:** the sources give no shutdown for it in 2020. It was hot in 5 of 36 distinct dates (14%). In No. 6's windows: 1 of 9, 0 of 6, 1 of 13. In No. 8's windows: 3 of 7, 1 of 10, 1 of 13.
- **What No. 14 means:** heat is strong evidence that a furnace is on. No heat does not show that it is off. A furnace that runs all year can show heat in few images, and furnaces show their heat very differently. No. 4 was hot on 4 of 9 dates before No. 6's idle window and on none of the 13 after, so it shows heat when it runs.
  So one cold image shows little. The test asks for a drop in the idle window and heat on both sides of it.

## 3. Seen afterwards, not part of the test

Found after the score, from the longest run of cold images at each furnace. It decides nothing. Image dates against reported dates:

| Furnace | Last hot image | Cold image after it | Hot again | Reported shutdown | Reported restart |
|---|---|---|---|---|---|
| No. 4 | 15 Mar | 5 Apr | none to 9 Oct | March (AIST, 2 Dec; S&P Global, 27 Mar) or April (Inside Indiana Business, 2 Dec). A company 8-K exhibit of March 2020 was read as March in one pass and April in the other | 7 or 8 Dec (Inside Indiana Business, Argus, AP) |
| No. 6 | 20 Apr | 2 May | 9 Jul | 30 Apr (company Form 8-K, 30 Apr) | planned 5 to 11 Jul (AIST and Inside Indiana Business, 1 Jul); done by 23 Jul (AIST) |
| No. 8 | 5 Apr | 9 Apr | 13 Aug | mid-March (S&P Global); idled by 13 Apr (SteelOrbis), banked 14 Apr (Steel Market Update); March to April (company offering memorandum, 20 May) | 1 Aug planned (Steel Market Update, SteelOrbis, company Q2 release); S&P Global says before 31 Jul |

- **No. 8, shutdown:** the images fit the April reports better than mid-March. The last hot image is 5 Apr; one Landsat image on 15 Mar was cold, but it sits between hot images on 1 Mar and 5 Apr.
- **No. 8, restart:** no image lies between 14 Jul and 13 Aug, so 1 Aug and a late-July restart fit equally well.
- **No. 6:** both ends fit the reported dates. The hot image on 9 Jul fits the planned 5 to 11 Jul restart. It falls before the "after" window, so it is not in the score.
- **No. 4:** the March reports (21 to 31 Mar) sit inside 15 Mar to 5 Apr. The April reports overlap it only on 1 to 5 Apr. The December restart is after the last image.

**Why No. 6 missed (recounted with separate code, `03_recount.py`).** The recount gives the same 6 of 13. On two of the seven cold dates, 15 August and 16 September, there was heat in the slag pits beside the furnace. The rule leaves those pixels out. With the pits counted, No. 6 is hot in 8 of 13 images after the restart and still in 0 of 6 while idle. Fresh slag means a furnace is running, so a better rule may count a furnace together with its own pits. That has to be tested on furnaces not yet looked at.

## 4. Limits

- One plant, one year, few images: 6 to 13 per window. One image more or less moves a share a lot. No. 6 missed by one image.
- Furnace numbers rest on one official source (a state emissions inventory with coordinates); a second was wanted and not found.
- A scene counts as hot with one hot pixel. A single stray pixel can make a cold furnace look hot.
- Slag pits and other hot areas were marked from their look in aerial photos. Pixels nearer to them than to a furnace are left out.
- Sentinel-2 against Landsat 8: in the running windows (before and after) of Nos. 6 and 8 together, Sentinel-2 was hot in 17 of 25 images (68%) and Landsat 8 in 11 of 17 (65%). Per furnace: No. 6, 7 of 12 against 6 of 10; No. 8, 10 of 13 against 5 of 7. The numbers are small; no gap is shown.
- Side results in the json (Sentinel-2 only; the opening 7 days of the idle window left out): No. 8 passed both. No. 6 failed with the 7 days left out, and with Sentinel-2 alone it had too few idle images to score.
- The likely reason for the No. 6 miss is in section 3. The score above stands.

## 5. Sources and credits

- Marchese et al. (2019), Normalized Hotspot Indices, Remote Sensing 11(23):2876, https://doi.org/10.3390/rs11232876.
- NAIP aerial photos (USDA), used to draw the outlines.
- Landsat 8 Collection 2: USGS. Contains modified Copernicus Sentinel data (2020), Sentinel-2 via Google Earth Engine.
- Reported dates: U.S. Steel Form 8-K (30 Apr 2020), Q1 2020 guidance exhibit, Q2 2020 release, offering memorandum (8-K exhibit, 20 May 2020); Steel Market Update (14 Apr, 23 Jul 2020); SteelOrbis (13 Apr, 22 Jul 2020); AIST (1 Jul, 23 Jul, 2 Dec 2020); Inside Indiana Business (1 Jul, 2 Dec 2020); S&P Global (March and July 2020 stories, seen only in search results); Argus Media and Associated Press (Dec 2020, seen only in search results). Two independent passes are in `dates_pass1.csv` and `dates_pass2.csv`.
- Furnace numbering: Indiana Round 3 SO2 modelling inventory, hosted by the U.S. EPA (`sites/gary_numbering.md`).
