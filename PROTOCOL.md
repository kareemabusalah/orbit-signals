# Protocol

Fixed on 24 December 2026, before the shadow test was run and before any stock price was loaded. Tables below are never edited. A change is a new dated line at the end, with the reason.

## Rules for every project

1. **Measurement before money.** A project must pass a check against known facts before any price is loaded for it.
2. **One main test per price question.** Every other choice goes in a side table. Each run that touches prices adds a row to `trials.csv`, failures included.
3. **Only what was known at the time.** A prediction for a date uses only images and figures available before it.
4. **A simple guess next to every model,** such as last year's value.
5. **Controls.** Every test is repeated where nothing should happen.
6. **Events on the same day count once.** Results are clustered by date and by company.
7. **What the test could detect is shown before the result.**
8. **Failures stay in.** Bankrupt and delisted companies stay in the sample. Negative results are published.
9. **Predictions are about physical or official numbers,** published in the ledger before the figure comes out and never edited.
10. **Licensed data stays private.** It is never published and never loaded into an AI tool.
11. Research only. Nothing here is traded, and nothing here is investment advice.

## A. Heat ladder: what industrial heat can free satellites see?

Already known when this was fixed: the public Climate TRACE summary of Gary Works in 2020, press reports on the Dearborn and Cleveland furnaces in 2025, and Algoma's blast furnace closure in January 2026.

| ID | Claim | Pass | Odds |
|---|---|---|---|
| HA1 | Positive control | At Gary No. 6 and No. 8, share of clear scenes with hot pixels is 10% or less inside the reported idle window and 50% or more in the three months before and after | 80% |
| HA2 | Furnace state can be read from SWIR | State agreement of 85% or better per furnace-month at 8 or more of about 12 furnaces, 2017 to 2023, with placebo false-alarm rate of 5% or less | 70% |
| HA3 | The ladder is ordered | Median hit rate falls from rung 1 to rung 5 in the stated order (Spearman 0.8 or higher across the five rungs) | 65% |
| HA4 | Cement kilns are partly visible | Hot pixels in 30% or more of clear scenes at half or more of at least 8 operating kilns | 45% |
| HA5 | Enclosed heat is invisible in SWIR | Glass furnaces and aluminium smelters: under 5% hot scenes at 80% or more of sites | 70% |
| HA6 | Fab operating heat is below the limit | TSMC Arizona night plant-minus-surroundings change after Q4 2024 is under 1 °C or inside the placebo spread. The detection limit is reported either way | 70% |
| HA7 | Ordinary factories are invisible | No anomaly beyond the roof effect; false-positive rate of 5% or less | 85% |
| HA8 | The satellite is not later than disclosure | Median lead of detection over first disclosure is zero days or more for unplanned idlings and restarts, with at least 8 events | 30% |
| HA9 | Steel prices move on the announcement, in the fixed direction | Primary spec: mean sign-adjusted CAR[0,+1] of HRC futures on unplanned-event announcement dates is positive | Right sign 55%; significant at 5%: 10% |
| HA10 | Nothing moves on the detection date | Same test on detection dates is not significant, and the idling firm's absolute CAR on detection dates is not larger than on placebo dates | 85% |
| HA11 | (cut line) Furnace-days help the output nowcast | In weeks with a state change, MAPE at least 10% lower (relative) than persistence for AISI regional output, 2024 to 2026 | 40% |

## B. Reservoir levels from shadows

Already known when this was fixed: the lake levels themselves, which are public every day; that clear winter images exist every year (dates and sun angles were listed); and that reviewers disagreed on whether a shadow on dark water can be seen at all. No image of the test places had been looked at.

| ID | Claim | Pass | Odds |
|---|---|---|---|
| HB1 | The edge is visible (spike gate) | Shaded-to-sunlit difference at least 5 times along-edge noise in B3 or B2, in 2 or more of 3 scenes, and the level change has the right sign in every pair | 50% |
| HB2 | Enough usable scenes | After the screen, a usable edge on water in half or more of clear fixed-window scenes at Powell | 50% |
| HB3 | Level change is accurate at fixed geometry | RMSE of level change of 2.0 m or better against the Powell gauge, with at least 15 scenes. Also reported as a share of the level range | 35% |
| HB4 | Shadows beat the shoreline method on steep segments | Lower RMSE than shoreline-plus-DEM on the same dates at the screened Powell segments | 40% |
| HB5 | The error bars are honest | Between 55% and 80% of residuals inside ±1σ, and 90% or more inside ±2σ | 40% |
| HB6 | Pixel size is the limit | Landsat 30 m RMSE at least 1.5 times the Sentinel-2 RMSE at Powell with the same DEM | 50% |
| HB7 | Winter overshoot is real at Hetch Hetchy | The predicted edge misses the water in half or more of December and January scenes | 70% |
| HB8 | The radar waterline works on usable segments | Umbra waterline RMSE of 2.0 m or better against the gauge on collects with at least one usable segment, at least 15 collects | 35% |
| HB9 | Head matters to generation (sanity check, gauge data) | Glen Canyon MWh per acre-foot rises with elevation, significant at 5% | 90% |
| HB10 | The satellite level keeps most of the money information | Satellite level retains 80% or more of the gauge's explained variance in MWh per acre-foot (only if HB3 is scored) | 40% |
| HB11 | Less hydro, higher power price net of gas | Negative coefficient in the one regression of section 9 | Right sign 55%; significant at 5%: 15% |
| HB12 | No information beyond the gauge | Adding the satellite level to a gauge model does not improve out-of-sample error | 90% |
| HB13 | Hydro-heavy utility stocks do not react | The optional stock check is not significant at 5% | 85% |

HB11's regression is the monthly Palo Verde power price, less a gas-based cost, on how far Lower Colorado hydropower is above or below normal, 2015 to 2026.

### The shadow test (decides HB1)

Place: Padre Bay and Gunsight Butte, Lake Powell. Code: `projects/B_reservoir_shadows/01_spike.py`.

1. **Images.** Sentinel-2 L1C, one orbit (84), 5 December to 8 January, tile cloud under 20%, at least 95% clear over land. The three images are the ones with the highest lake level, the lowest, and the one closest to halfway. Levels come from the US Bureau of Reclamation's daily record.
2. **Where the shadow should fall.** One-metre lidar averaged to 5 m gives each water pixel a "shadow ceiling" S: the height the lake would have to be at for the shadow edge to sit exactly there. Ground below the highest lake level casts nothing.
3. **Water.** Only pixels that were water near the record low of 15 September 2026, that the long-term water map calls water at least 95% of the time, and that lie 20 m or more from shore.
4. **Places to measure.** Strips 100 m wide along the sun direction, with water from 40 m below the lowest level to 40 m above the highest in all three images. The ten largest, at least 300 m apart. Chosen from terrain and the water mask only.
5. **Contrast.** In each strip, sunlit water (S between 5 and 35 m below the lake level) minus shaded water (5 to 35 m above). Noise is the standard error across strips.
6. **Level.** The edge is found by fitting a ramp to brightness against S over the whole range, in the green band, without using the gauge.
7. **Pass:** in at least 2 of the 3 images the contrast in green or blue is at least 5 times the noise, **and** the change in level has the right direction for all three pairs. Anything else is a fail.
8. **Controls, reported but not part of the pass rule.** The same comparison wholly inside sunlit water, and at the same places in a summer image, when no shadow reaches them. Both should be near zero.

## C. The parking-lot trade, ten years later

Already known when this was fixed: the 2020 collapse and recovery, which retailers went bankrupt, the published result of Katona and others, reviewers' expected outcome, Kohl's jump on 24 November 2026, and a sensor pilot on 40 Costco warehouses run the same day (`docs/feasibility/README.md`).

| ID | Claim | Pass | Odds |
|---|---|---|---|
| HC1 | Free radar sees lot fill (gate) | GC1 passes as defined in section 8 | 80% (was 65% before the pilot; the precision and April 2020 parts are still open) |
| HC2 | The index agrees with finer imagery | Correlation of 0.5 or higher with NAIP car counts at the lot-average level, about 30 lots | 50% |
| HC3 | It tracks Costco's monthly traffic | Leg 1(b) positive and significant at 5%, and still positive with 2020 to 2021 removed | 20% (was 45%; the pilot says one retailer is too noisy) |
| HC4 | It tracks comps across retailers | Leg 1(a) positive and significant at 5% | 40% |
| HC5 | Nothing is left on earnings day | Leg 2 not significant at 5% and its absolute rank correlation below 0.07 | 80% |
| HC6 | It is priced before earnings | Leg 3 positive | Right sign 55%; significant at 5%: 15% |
| HC7 | Small lots do not work | Dollar-store lots fail controls (a) to (d) that big-box lots pass | 70% |
| HC8 | Placebos are clean | Shifted-index and random-date tests are not significant | 90% |
| HC9 | It knows more than analysts | Leg 1c positive | Right sign 55%; significant at 5%: 20% |

Tests named in the table. **Leg 1(a):** across retailers, the change in the lot index each quarter against reported sales growth. **Leg 1(b):** Costco's monthly index against its reported US traffic. **Leg 1c:** the index against the sales surprise relative to analyst forecasts quoted in the press. **Leg 2:** the index against the stock's move on results day and the day after. **Leg 3:** the index against the stock's move from the start of the quarter to two days before results. Retailers are ranked against each other within a quarter, and lots are compared only with other lots in the same satellite pass.

GC1 is the sensor check: a clear drop in April 2020 at chains that closed, emptying at stores that shut for good, noise small enough to compare two retailers, and either closing time or the holiday peak.

## Ledger

| ID | Claim | Pass | Odds |
|---|---|---|---|
| HL1 | The ledger reaches a useful size | 30 or more resolved rows by 23 May 2027 | 70% |
| HL2 | The predictions are calibrated | 80% intervals cover between 65% and 95% of resolved interval rows; Brier score on binary rows below 0.25 | 55% |
| HL3 | Satellite rows beat their baselines | Among rows that used imagery, `q50` has a smaller absolute error than the row's baseline in more than half | 45% |

## Changes

- 24 December 2026: fixed a crash in the shadow code on maps smaller than the longest shadow. The self-check on made-up data found it before any image was read. No rule changed.
- 24 December 2026, before any of the three test images was opened: Padre Bay alone held only 2 strips that meet rule 4, fewer than the 5 the test needs. The search was widened to every 10 km square of the same image tile with at least 2 km² of permanent lake. One rule was added: a strip is not used if its line toward the sun crosses a hole in the lidar, because a cliff could be missing there. 57 strips qualify and the ten that rule 4 picks are used. The pass rule did not change.
- 24 December 2026, 12:50 UTC, before any of the 40 unseen winter images was downloaded and before any gauge error was computed for them. Rules for the winter series (HB2, HB3, HB5). No hypothesis or pass mark changed.
  - **Scenes.** The 43 dates in `series_scenes.csv`: the shadow test's scene rule without its gauge check, which had left out 22 December 2026. Three were already seen in the shadow test. The other 40 decide the result; all 43 are reported beside it. A 10 km square is left out of a scene if under 95% of its land is clear. The shadow test checked cloud at Padre Bay only.
  - **Places.** All 57 strips that rule 4 allows, on 11 walls (strips linked at 500 m). In each scene a strip needs 3 pixels in every 10 m of shadow height. A wall counts for at most 5 strips.
  - **Alignment.** Each square of each image is matched to the sunlight pattern the lidar predicts on dry land, in the green band, to a fraction of a pixel. A square is dropped if the match is under 0.30, lies at the edge of a 30 m search, or differs by over 3 m between two halves of the land. The series stops if under 80% of squares pass, or if the shifts disagree with image-to-image matching by over 2 m (root mean square, along the sun).
  - **Level.** One edge per scene, least squares, green band, all walls together, with each strip's own brightness and linear trend removed. The gauge is not used.
  - **Usable scene (HB2).** At least 6 walls, a darkening at least 5 times its noise when walls are redrawn, and an edge inside the search range. HB2 counts usable scenes out of all listed scenes.
  - **Level change (HB3).** The root mean square error of the change between every pair of usable scenes. This equals 1.41 times the spread of single-scene errors, so 2.0 m needs a spread of 1.41 m or less.
  - **Error bar (HB5).** The spread when walls are redrawn 2,000 times, with the same draws in every scene, joined with the measured alignment error. It is compared with each scene's error after the mean error is removed. Both parts of the pass mark must hold.
  - **Heights.** The gauge (NGVD29) is raised by 0.888 m to match the lidar (NAVD88). Changes are not affected.
  - **Order.** Levels are committed and fingerprinted before they are compared with the gauge. After that nothing is tuned. Three variants are written at the same time and are exploratory: no alignment, no trend term, no limit per wall.
  - **Controls.** Summer images at the same places, each wall left out in turn, shuffled dates, and two simple guesses.
  - **HB6, if run.** Landsat 8 and 9 green band at 30 m, path 37 row 34, same days of year, land at least 95% clear. Same places, lidar, alignment, edge fit and usable rule. A pixel must lie wholly on strip water, and a strip needs 1 pixel in every 10 m of shadow height. Not scored with fewer than 10 usable Landsat scenes. Its error is compared with the 40-scene result.
  - **HB4** is not scored in this run.
- 24 December 2026, 13:24 UTC, before any short-wave infrared image of Gary Works was opened. Rules for HA1. No hypothesis or pass mark changed.
  - **Dates.** Two independent passes over filings and press. An exact date in a company filing or statement is used alone. Otherwise every source counts and its wording is turned into a range. The idle window runs from the day after the latest idle date to the day before the earliest restart date. "Before" is the three months ending the day before the earliest idle date, without the days up to the furnace's own previous restart. "After" is the three months from the day after the latest restart date.

    | Furnace | Before | Idle | After | Clear images |
    |---|---|---|---|---|
    | No. 6 | 30 Jan to 29 Apr 2020 | 1 May to 30 Jun | 1 Aug to 31 Oct | 9, 6, 13 |
    | No. 8 | 1 Jan to 29 Feb 2020 | 1 May to 31 Jul | 2 Aug to 1 Nov | 7, 10, 13 |
  - **Known in advance.** With 6 clear images while No. 6 was idle, the 10% mark allows no hot image. No. 8 may have one. The company release for the 1 August restart does not name No. 8; the press does.
  - **Images.** Sentinel-2 and Landsat 8 together, one per date. An image is clear if 80% of the land around the plant is clear. The furnaces are not part of that test, because steam can pass for cloud.
  - **Hot.** Either index of Marchese et al. (2019), on radiance, above zero in one or more pixels of the outline grown by 20 m. Pixels nearer to a slag pit or other hot area than to a furnace are left out.
  - **Score.** Idle share 10% or less, and before and after shares each 50% or more, at both No. 6 and No. 8. A window with fewer than 5 clear images is not scored.
  - **Controls.** No. 14, ten ordinary roofs, shuffled dates.
  - **Outlines** were drawn from public-domain aerial photos and checked by eye. Which furnace is which rests on one official source, a state emissions inventory with coordinates. Two were wanted; no second was found.
- 24 December 2026, 14:10 UTC, before any car was counted and before any count was set beside a radar value. HC2, which radar value is used. For each lot: mean brightness (averaged in linear power, then dB) over the 10 or more open weekday evening passes nearest the photo date and within 90 days, minus the same lot's mean over its closed Sunday evenings. Lots are Costco warehouses not used in the pilot, because only they have a regular closed evening. Photo value: hand-counted cars per hectare of the trimmed lot. One correlation, Pearson, about 30 lots. Reason: the pilot shows that one pass is too noisy and that empty lots differ in brightness. No hypothesis or pass mark changed.
- 24 December 2026, 14:39 UTC, before any stock price, reported sales figure or retail-panel lot index was loaded. Two extra tests for project C, approved by Kareem. Both are exploratory: they have no pass mark, count as trials, and change nothing in HC1 to HC9.
  - **EX-C2, weak and strong lots separately.** Retailers are ranked within each quarter by the index change of leg 1(a) and split into thirds. The mean abnormal return over CAR[0,+1] is shown for the bottom, middle and top third, with intervals clustered by announcement date. Reason: a Berkeley Haas article on the 2011 to 2017 study says that signal paid most on the short side.
  - **EX-C3, rival stores.** Two stores form a pair if they belong to different retailers of the same category, lie within 5 km of each other, and are seen in the same radar pass. For each retailer pair and quarter with 30 or more store pairs, the gap in index change is compared with the gap in reported comparable sales growth by rank correlation. The categories and the pair list are fixed in the coding manual before any sales figure is joined.
  - Both are read only if HC1 passes and leg 1(a) is positive.
- 24 December 2026, 15:47 UTC, after the winter lake series stopped at its alignment gate, and before any winter lake level was read. **The rules as locked stopped the series.** The lidar match worked on all 207 squares, but it disagreed with image-to-image matching by 13.4 m, against a limit of 2 m (commit 4d9512e).
  - **Cause.** All ten comparisons that were off by more than 1 m in either direction fall on four dates: 29 December 2018, 3 January 2019, 29 December 2019 and 2 January 2022. These are the four snowiest of the 43. Snow turns dark ground bright, so the images no longer match a snow-free one.
  - **Rule added, approved by Kareem.** A date is left out if 15% or more of the land is under snow (snow index of bands 3 and 11 above 0.4 and band 8 reflectance above 0.11, latitude 37.0 to 37.35, longitude -111.4 to -110.9). The gate is then worked out again with the same limits.
  - **Said plainly.** The 15% was chosen after seeing which dates failed: those have 17% to 42% snow and the next has 12%. It was not chosen with any lake level in view.
  - **Scoring.** The dates left out still count as listed and not usable in HB2. HB3 and HB5 use the usable scenes that remain. No pass mark changed. The level and scoring scripts are unchanged. Result files of the first run are kept.
- 24 December 2026, 17:25 UTC, before any tank photo or any radar image of Cushing was opened. **New project E, oil tanks at Cushing, Oklahoma, approved by Kareem.** Project B stops after Lake Powell; no other lake is measured.
  - **HE1.** Free Sentinel-1 radar can measure how far the floating roofs of large oil tanks move. Truth is the shadow inside the tank on free aerial photos (NAIP) of 12 August 2019 and 6 May 2021. The radar passes are the ones nearest each photo, 1 and 2 days away.
  - **Pass, both.** (1) The error of the change in roof height between the two dates is 1.5 m or less, root mean square over tanks. (2) That error is at least 40% smaller than the error of guessing "no change", and the 95% interval of the gap, redrawing tanks, lies above zero.
  - **Tanks.** 60 drawn with a fixed seed from those wider than 60 m with a visible floating roof and no near neighbour on the radar side. With fewer than 40 usable on both dates it is not decided.
  - **Truth check.** The shadows are read twice without sight of the radar. If the two readings differ by more than 0.5 m on average, the test stops.
  - **Order.** The radar rule is fixed on the 2017 photos and on made-up tanks. The rule and the shadow heights are committed and fingerprinted before the radar of the two test dates is read, once.
  - **Controls.** Fixed-roof tanks must show no movement. Heights shuffled between tanks must fail.
  - **Reported apart, no mark.** Photos of 15 June 2023, 4 days from a pass.
  - **HE2, only if HE1 passes.** Radar change added to last week's official stock figure, against last week's figure alone: average error at least 10% smaller, 95% interval of the gap above zero, redrawing blocks of weeks. Weeks 2018 to 2019 build, 2020 to 2021 decide. Its details are locked before it is run. No oil price is loaded before HE2 is scored.
  - **Not blind.** A public student project (karkor18, MIT licence) already tried weekly stocks from free data for 2020 to 2026, and its scores have been read: 1.10 million barrels average error for last week's figure, 1.18 with satellite data added.
- 24 December 2026, 17:58 UTC, before any oil price was loaded and before the cloud numbers were set beside any other data. **New project F, clouds over oil hubs, approved by Kareem.** Oil in tanks can be read from space, and clouds hide it. Hao and Wang (2023) report that a cloudier week is followed by a lower oil return.
  - **Order changed, approved by Kareem.** The 17:25 UTC entry says no oil price is loaded before HE2 is scored. Project F may load one sooner. HE1 and HE2 use roof heights and stock levels, not prices. Nothing else in that entry changes.
  - **Cloud number.** Mean cloud share (MODIS Terra and Aqua daytime flag, cloudy 1, mixed 0.5) in a 20 km box at each of ten hubs: Cushing, Patoka, Clovelly, Saint James, Houston, Beaumont-Nederland, Corpus Christi, Midland, Wink, Wichita Falls. Averaged over satellites, then hubs, then Saturday to Friday. From each day is taken the mean of the same calendar month over all earlier years from 2003.
  - **HF0, before any price.** The weekly number matches sky reports from the airports nearest the hubs (NOAA hourly data, 8:00 to 17:00 local standard time, highest cloud layer reported) in 2022 and 2023, after the calendar-month mean of the two years is taken from both. Pass: Pearson correlation 0.7 or more. If it fails, no price is loaded.
  - **HF1, the test.** Return: log change of the daily WTI spot price at Cushing (US energy agency), from the last price on or before one Friday to the last on or before the next. Regression of next week's return on this week's cloud number, cloud weeks ending 7 January 2022 to the last week with a known return. Pass: the slope is negative and the 95th percentile of its bootstrap (10,000 draws, blocks of 8 weeks, fixed seed) is below zero.
  - **Shown beside it.** The same on 2014 to 2021. If it is not negative there by the same rule, we say that we could not reproduce the finding.
  - **Controls, should show nothing.** 2007 to 2012, before such data was widely sold. And 2022 to 2026 with clouds over ten places without oil hubs: Spokane, Boise, Reno, Fresno, Phoenix, Duluth, Albany, Bangor, Raleigh, Savannah.
  - **What it can detect.** 259 weeks. At the published strength (t of -2.6 over 2014 to 2021) the chance of a pass is about 66%, at half strength 27%. A miss does not show that the effect is gone.
  - **Not blind.** The paper itself could not be opened (its site gave an error); its result is known from its abstract and from search summaries. This is our own version, not a copy.
- 29 December 2026, 20:02 UTC, before any satellite image of a data center was opened and before any stock price was looked up. **New project G, data center promises, approved by Kareem.** A listed builder promises a date. Can free satellite images tell six months before it that it will be late?
  - **Companies, fixed now.** CoreWeave, Core Scientific, Applied Digital, IREN, Cipher, TeraWulf, Nebius, Galaxy Digital, Hut 8, Riot, CleanSpark, Bitdeer, Bitfarms, WhiteFiber, Soluna. Sites in the United States, for AI or other high-performance computing, not coin mining. Promises made from 2023 to 2026.
  - **Case.** One building, or one phase that was promised on its own. **First promise** is the earliest public statement by the company or its tenant that names the site and a delivery period. Later restatements are recorded and not scored.
  - **Due date** is the last day of the promised period. Early means to 30 April, middle to 31 July, late or end means to 31 December; a quarter, half or year means to its last day.
  - **Delivered** is the company's own words for the first capacity of that case handed over, ready for service or running for the customer. **Late** is delivery after the due date, or a due date that has passed without delivery. A case whose scope changed after the promise stays in and is marked; results are shown with and without such cases.
  - **G0, the count.** Two separate searches, on-time cases looked for as hard as late ones. A case counts if the page for the promise and the page for the outcome were both opened. The project stops with fewer than 30 outcomes or fewer than 10 late.
  - **HG1.** Sentinel-1 and Sentinel-2 date "land cleared" and "roof on" at 30 finished US buildings, against the dates of Epoch AI. Pass: 70% within 45 days, and false alarms at matched empty land in 10% or fewer.
  - **HG2, the main test.** Flag "late" if the roof is not on six months before the due date. Only cases promised at least six months ahead and with new construction. Pass, all three: 60% or more of the late cases caught, 25% or fewer of the on-time cases flagged, and a smaller Brier score than the usual late rate of the other cases. With fewer than 10 late cases that can be used, it is not decided.
  - **HG3, live.** The chance of "late" for each open promise goes on the ledger before its due date and is scored when due, against the usual late rate, by Brier score.
  - **EX-G4, exploratory, no mark.** Stock return on the day a slip was first disclosed, and whether the flag came first. Kareem runs it outside Claude Code. Only after HG2 is scored.
  - The image rule is locked in a later dated line, before it is joined to any outcome.
  - **Not blind.** A pilot of 31 rows was read: 8 on time, 5 late, 3 unclear. Several of its on-time cases are late restatements.
- 29 December 2026, 20:58 UTC, before any satellite image of a data center was opened. **Two definitions for project G, approved by Kareem.** Both were missing from the entry above and were noticed during the count.
  - **New construction** includes a building put up where an old one was demolished. Known when this was decided: it adds two cases to HG2, Moses Lake and Wenatchee, both due 31 December 2026 with a later date already announced.
  - **Summer** ends on 30 September. Known when this was decided: it touches one case, Vineland, which is late on any reading.
  - **G0 is decided on or after 1 January 2027.** On 29 December there are 27 outcomes, 13 of them late. Eight more cases are due on 31 December. No mark changed.
- 29 December 2026, 21:06 UTC, before any satellite image of a data center was opened. **HG1 is replaced, approved by Kareem. As first written it could not be scored.** It asked for roof and land-clearing dates within 45 days of Epoch AI's. Most of Epoch's roof dates are the day of a photo that already shows a roof. Only one building has a range of 60 days or less. Most land-clearing dates name no source, and three name Sentinel-2, the sensor to be tested. This should have been checked before the mark was proposed.
  - **HG1, new.** On the day of Epoch's statement: is the roof on, yes or no? Truth is Epoch's words for a numbered building at a US site: "roof on" (roof or shell complete) or "no roof yet" (land clearing, pads, foundation or steel frame only). Half, partly, almost and estimated are left out.
  - **Draw.** 30 of each, fixed seed, at most two of each kind from one site. The statements are read by hand, and unclear ones are removed, before the draw. A building that cannot be told apart from its neighbours is left out and the next in the draw takes its place.
  - **Images.** Free Sentinel-1 and Sentinel-2 within 15 days of the date.
  - **Pass, all three.** 85% or more right among "roof on", 85% or more right among "no roof yet", and false alarms at matched empty land in 10% or fewer. With fewer than 20 buildings in either group it is not decided.
  - The land-clearing check is dropped: HG2 does not use it. The marks of HG2 do not change.
- 29 December 2026, 21:22 UTC, before any image of a test building was opened. **The image rule for project G is locked.** Code: `projects/G_data_centers/04_chips.py`, `05_practice.py` (`features`), `06_roof_rule.py` (`roof_on`).
  - **Images.** Median of clear Sentinel-2 pixels and mean of Sentinel-1 within 15 days, inside Epoch AI's numbered outline.
  - **Roof on** if either holds. (1) Bright: visible reflectance 0.45 or more. (2) Grey and full of metal: radar VV -1 dB or more, and red over blue 1.35 or less. If bright but short-wave infrared over visible is under 0.35 it is snow, and the roof is on only if VV is -4 dB or more. Without a clear Sentinel-2 image only VV -1 dB or more counts.
  - **Empty land.** The outline of each test building, moved 1.5, 2.5 or 3.5 km to the nearest of 24 places with no building or water within 50 m in ESA WorldCover 2021. Same dates.
  - **No answer counts as wrong.** Buildings and draw: `outputs/hg1_split.csv`, commit a64d538. No test site was used for practice.
  - **Practice, not evidence.** The numbers were chosen on these: 57 of 58 roofs, 28 of 30 without a roof, 0 false alarms in 87 empty places. Of nine half-built roofs it called two "on", both about half covered.
  - **Next to it:** the bright-only rule. In practice it found 37 of 58 roofs.
  - **What 30 buildings can show.** 26 of 30 are needed. A rule that is truly right 95% of the time passes with chance 0.98, one that is right 75% of the time with chance 0.10. Most "no roof yet" cases are bare ground or foundations and few are steel frames, so a pass says little about frames.
- 30 December 2026, 01:07 UTC, before any Planet image was opened and before any promise building was opened in any image. **Planet images for project G, approved by Kareem.** Reason: HG1 passed on free images, but red dust hid two roofs in Abilene. Several promise cases stand in West Texas, where a dusty roof read as "no roof" would be flagged late, toward the result we hope for. Planet has 3 m pixels.
  - **HG1-P.** The same question and marks as HG1, for a rule on PlanetScope images within 15 days: 85% or more right among "roof on", 85% or more among "no roof yet", 10% or fewer false alarms at matched empty land. No answer counts as wrong. With fewer than 20 buildings in either group it is not decided. Scored once.
  - **Buildings.** All that were left over from the first draw and have an outline: 34 with a roof at 14 sites, 30 without at 15 sites. List: `projects/G_data_centers/outputs/hg1p_test.csv`.
  - **Weaker than the first check.** These buildings stand at sites already seen in HG1, often next to a scored building, and many share a site and a day. The Abilene dust is known. Abilene is reported on its own line.
  - **Practice** uses only the practice sites of HG1. The rule is locked in a later dated line before a test image is opened.
  - **If it passes,** HG2 uses the Planet rule. **If it fails,** HG2 uses the free-image rule, and a red roof-like outline is "can't tell" and is left out, not called late. That wording is fixed before a promise building is opened.
  - The marks of HG2 do not change.
- 30 December 2026, 01:28 UTC, before any HG1-P test image was ordered. **The Planet image rule is locked.** Code: `projects/G_data_centers/07_planet.py`, `08_planet_look.py`, `09_planet_rule.py` (`planet_on`).
  - **Images.** Up to three PlanetScope surface reflectance scenes on different days, nearest to the date. Scenes with cloud or snow on the ground beside the outline are dropped. Medians over the rest. With none left, the locked free-image rule answers.
  - **Roof on** if either holds. (1) Bright against the ground beside it: ratio 1.5 or more, reflectance 0.28 or more, and at least 80% of the outline 1.3 times brighter than that ground. (2) Grey and busy with cooling units: roughness 0.06 or more, spread 0.7 or more, red over blue 1.35 or less, vegetation index 0.15 or less.
  - The floor of 0.28 was set low because of dust, knowing from HG1 that the two dusty Abilene roofs read 0.31 and 0.41 on free images.
  - **Practice, not evidence:** roofs 48 of 53, no roof 12 of 12, empty land 64 of 64, half built read as not finished 9 of 9.
- 30 December 2026, 01:48 UTC, before any promise building was opened in any image. **HG1-P failed (26 of 34 roofs), so HG2 uses the free-image rule. "Can't tell" gets its number.**
  - **Can't tell:** the free rule says "not on", radar VV is -1 dB or more, and red over blue is above 1.35. Metal is there but the surface is red. The case is left out of HG2 and counted openly. Seen before this was written: it catches the two dusty Abilene misses and 2 other(s) among 304 windows already scored.
  - **Second reading, no mark:** Planet or other sharp pictures read by eye. It is reported next to HG2 and never replaces it.
  - **Outlines** for sites Epoch AI does not cover are drawn from the newest picture, which shows whether the building stands today. They are drawn before the image from the deciding date is opened.
- 30 December 2026, 01:52 UTC. **A slip in the order of looking, project G.** While checking photo dates in Esri's archive, the Childress campus was seen in a photo of 13 or 14 July 2025, two weeks after the deciding date of IREN Horizon 1 (30 June 2025), before its outline was drawn. No building was identified as Horizon 1 and nothing was scored. The by-eye reading of Horizon 1 is therefore not blind and will say so. The free-image rule is unchanged, so the main reading is not affected.
- 30 December 2026, 05:00 UTC. **Two additions to HG2, project G, before the image of any deciding date is read.** (1) A building only counts if the rule can see it finished. Each building whose roof is on by eye in the Planet picture of November 2026 must also read "on" with the free-image rule in the newest free images. If it does not, the case is left out and counted openly. Reason: the four buildings at Childress are narrow roofs with machines between them. If the rule can never call them finished, it would call them late every time, and be right for the wrong reason. (2) IREN Horizons 1 and 2 are the southern pair and 3 and 4 the northern pair (Baxtel, read 29 December). Which of a pair is which is not known. A pair gets an answer only if both buildings give the same one; otherwise both are left out.
- 30 December 2026, 05:02 UTC. **Result of the added check, project G. No deciding date read.** At Childress the free-image rule says "can't tell" for three of the four IREN buildings, finished or nearly so by eye in November 2026: red dust and narrow roofs. By the lines above, all four Horizons leave HG2. That leaves at most 9 late cases, and HG2 needs 10. **With the free-image rule HG2 can only end as "not decided".** Values: `projects/G_data_centers/outputs/can_see.csv`. The rule is not repaired on these buildings.
- 30 December 2026, 05:49 UTC. **Planet pictures read by eye may become the main reading of HG2, approved by Kareem. First a blind check, HG1-E.** Written before any of its pictures was ordered and before the image of any deciding date was read. This replaces the line that a reading by eye never replaces the free-image rule. Reason: with free images HG2 can only end as "not decided" (line above).
  - **Buildings.** The 60 of HG1: 30 with a roof, 30 without. They were scored on free images; none was seen in a Planet picture. Truth and dates are unchanged. Nobody chose them for this check.
  - **Pictures.** Up to three PlanetScope scenes within 15 days, drawn the same way for all, in a random order (`13_eye.py`). No name, date, company or answer on them.
  - **Readers.** Two separate Claude agents that have seen nothing of this project. They get the numbered pictures and `EYE_GUIDE.md`, nothing else. Each answers on, not_on or cant_tell. The answer counts if both say the same; otherwise it is cant_tell.
  - **Pass, both.** 85% or more right among "roof on" and 85% or more right among "no roof yet". Cant_tell and a missing picture count as wrong. Scored once. Empty land is not tested: HG2 only looks at building sites.
  - **If it passes,** HG2 is read this way: same guide, same kind of readers, promise pictures mixed with others so that the reader cannot tell which is which. Cant_tell is left out and counted openly. The marks of HG2 do not change, the limit of 10 late cases included. The free-image answer is reported next to it. The rule for the Childress pairs stays.
  - **If it fails,** HG2 ends as "not decided" and no deciding date is read.
  - **Known weak points.** The readers are language models of one family, so they may share mistakes. Most "no roof yet" cases are bare ground and few are steel frames, the harder kind. The guide was written by the main session, which has seen Planet pictures of other buildings.
- 30 December 2026, 06:24 UTC. **HG1-E passed, scored once.** Both readers right: 29 of 30 with a roof, 28 of 30 without. 26 of 30 were needed in each group. HG2 is read by eye as fixed above. No deciding date has been read.
  - **Not as blind as written.** The line above says the readers had seen nothing of this project. The program showed each of them the project's standing rules and five recent commit titles, which speak of data centers, Planet pictures and a blind check. They name no tested site, no date, no answer and not the 30 and 30. The logs show that each reader opened its 60 pictures and the guide, and nothing else.
  - **For HG2 this must be closed,** because commit titles name promise sites. The readers of HG2 must be started so that they see no project rules and no commit titles.
- 30 December 2026, 07:56 UTC, before any short-wave infrared image of these plants was opened (Gary Works, open since HA1, is not in the sample). **HA12: a blast furnace that documents say stopped for 90 days or more looks cold from orbit.** Marks set by Claude at Kareem's request; they are the marks drafted on 24 December.
  - **What it tests.** Known, reported, long stops. Not live detection, not short stops, not stops nobody wrote about.
  - **Sample.** 30 stops at 19 plants in the US, Canada, Mexico, Europe and Japan have documents (`long_stops/stops.csv`). 21 stops at 14 plants are scored. 9 stops are left out because the furnace could not be placed: Dofasco, Taranto, Krakow, Dunaferr, AHMSA.
  - **Stop window.** From the day after the latest possible start to the day before the earliest possible restart, 90 days or more, cut at 180 days and at 31 December 2023. **Matched windows:** the same furnace and calendar days in the other years of 2017 to 2023, if they touch no listed stop. None after a closure.
  - **Images.** Sentinel-2 L1C and Landsat 8 and 9, one a day, 80% or more of the land around the plant clear. Hot pixels, 20 m margin and nearest-outline rule as in HA1. New here: a slag pit within 100 m of one furnace, and twice as far from the others, counts as part of it.
  - **Idle** means 10% or fewer of at least 5 clear images are hot. This is the limit of HA1, so nothing was tuned.
  - **Pass, all three:** 70% or more of the stop windows are idle; 30% or fewer of the matched windows are (average per stop); the low end of the 95% range of the gap, drawing whole plants again 2,000 times, is above 20 points. **Fewer than 20 stops or 12 plants with enough images: not decided.** Scored once.
  - **What it can show.** On made-up furnaces with the real windows (hot in 15% to 75% of clear images while running, an assumption) it passes 99% of the time, 78% if one stop date in four is wrong, 0% if stops do not show. With half as many clear images it is usually not decided.
  - **Shown beside it, not part of the pass:** any furnace of the plant hot (does it help to tell furnaces apart?), other furnaces of the plant in the same stop windows, and stops with and without a later restart.
  - **Known weak points.** Claude, who wrote the test, knew the stop dates. The outlines were drawn by agents that were not given them, but some saw stop dates by accident in search results. Claude numbered the Dunkirk furnaces itself: the order from a photo caption, which end from size. Great Lakes B2, Kokura 2 and Kure 2 are each read as two places together, because it is not proven which one is the furnace. Port Talbot and Dabrowa are boxes on OpenStreetMap points. Not every page behind a stop date was opened by Claude itself.
  - **HA2 is not decided for lack of labels.** 6 of 20 US and Canadian furnaces have 60 labelled months, and 10 are needed. No image was used to find this out. **A test on Chinese plants, planned as HA13 and never registered here, is dropped:** 1 of 20 stops checked had a clean document.
- 30 December 2026, 08:00 UTC. **HA12 passed, scored once.** 17 of 21 stops look cold (81%, 70% needed), 12% of the matched windows do (30% allowed), gap 69 points, 95% range 47 to 86 (above 20 needed). 21 stops at 14 plants, all with enough images. Two of the 17, IJmuiden 6 and Kure 2, hardly ever show heat at all and say nothing. Details: `projects/A_heat_ladder/notes_long_stops.md`.
- 30 December 2026, 22:33 UTC, before the colour of any pond downstream of a data center was looked at. New project I, asked for by Kareem ("impact in water", "use ML methods"). **HI1: after the ground of a data center is cleared, the pond downstream sends back more red light than the other ponds nearby say it should.** Red light stands for mud.
  - **Sites.** US campuses from OpenStreetMap, not built in summer 2017 and built in 2025, no company of the promise test. Clearing month from a convolutional network and boosted trees, trained on 38 dates of Epoch AI; used only where both agree within two months. Three years of images before (from 2016) and up to two after. **16 campuses** drain within 5 km into open water of up to 100 ha that was there in summer 2017. The pond that counts is the first one on the way down. Campuses with the same first pond are one case.
  - **Measure.** Monthly median, April to November, of log10 red (Sentinel-2 top of atmosphere, clear pixels one pixel off the shore). A regression learns before the clearing how the pond follows up to 14 other ponds within about 6 km and the season. The change is the mean of what is left after the clearing minus the mean left before it (left out in turn).
  - **Pass, both:** the mean change over the cases is higher than 95% of 10,000 draws in which a comparison pond takes the place of each downstream pond, and it is 5% or more. **Fewer than 12 cases with enough months: not decided.** Scored once.
  - **What it can show.** On the comparison ponds, one pond drifts by about 10% on its own. A real mean rise of 5% is noticed 68% of the time, 10% 99%. The method was chosen on the comparison ponds only.
  - **Shown beside it, not part of the pass:** ponds within 2 km and farther, all ponds on the way down, plain difference in differences, a support vector machine, and a fake date one year too early, where nothing should happen.
  - **Known weak points.** Clearing months are guesses of models: on known sites 87% are within 120 days where both agree. The flow map has cells of 90 m and does not know storm drains. Red light at the top of the atmosphere holds haze as well as mud, so the change in mud itself is larger and not measured. Algae can also change red light. Other building work upstream is not ruled out, and Virginia has much of it. Ponds dug for the site are left out if they lie within 60 m of a roof or were not there in 2017.
- 30 December 2026, 22:33 UTC, correction to the HI1 line, before any downstream pond was scored (their images were being downloaded). The chances given there, 68% for a real rise of 5% and 99% for 10%, count only the first mark. **The chance to pass both marks is 42% for a real mean rise of 5%, 73% for 7%, 95% for 10% and 100% for 15%** with 16 cases, and nearly the same with 12 or 14. With no rise it is 1 to 2%. So a fail does not rule out a rise of about 5%. Worked out on the comparison ponds only. The marks and the method stay as they are.
- 30 December 2026, 22:38 UTC. **HI1 did not pass, scored once.** Over 14 cases the red light of the first pond downstream rose by 0.8% after the clearing (95% range -2.9 to 4.5). The marks needed more than 4.0% (95% of the draws) and 5% or more; 35% of the draws with comparison ponds reach 0.8%. Two of the 16 campuses had too few months (196 and 218). Beside it: ponds within 2 km +4.9% (5 cases, range 0.2 to 10.3, 7.0 needed), farther ones -1.4% (9 cases), plain difference in differences +1.4%, support vector machine +0.8%, all ponds on the way down +0.9%. The fake date one year too early gave +3.0% (12 cases, 3.4 needed), as large as anything seen at the true date. Details: projects/I_muddy_water/NOTE.md.
- 30 December 2026, 03:39 UTC, before any greenery (NDVI) of land around these data centers was looked at. The ground under the roofs had been seen while dating the clearing (HI1). Asked for by Kareem. **GR1: around a new data center, greenery falls beyond the building site itself, 500 to 1,000 m from the roofs, by more than on land that looked the same.**
  - **Sites.** 86 US campuses of project I: not built in summer 2017, built in 2025, no company of the promise test. Campuses closer than 4 km to each other are one case: 57 cases.
  - **Measure.** Median NDVI of 1 June to 15 September, Landsat 8 and 9, 30 m. Change from the mean of 2015 and 2016 to the mean of 2025 and 2026. Boosted trees learn, for every campus, how land changed that lies 3 km or more from any mapped data center, in a square of 16 km, from what it looked like at the start (greenness here and around, land cover and sealed share of 2016). What is left at the campus after this expectation is the change that counts. Water is left out, and so is land nearer to another data center.
  - **Pass, all three, at 500 to 1,000 m:** (1) the mean over the cases is lower than 95% of 10,000 draws with fake data centers, the same roofs put down on open land far away; (2) it is -0.02 or lower; (3) in the time before, 2013 and 2014 to 2015 and 2016, the same ring did not already fall below the 5% line of its own draws. **Fewer than 30 cases: not decided.** Scored once.
  - **What it can show.** Fake data centers: one place drifts by 0.03 on its own, the mean of 57 cases stands out from -0.006. In a rehearsal with stand-ins a planted loss of 0.03 was read as 0.029. Mark 3 stops a true effect wrongly in about 1 of 20 tries, and did so in the rehearsal.
  - **Shown beside it, not part of the pass:** the roof itself, 1 to 100 m, 100 to 250 m, 250 to 500 m, 1 to 2 km; the plain mean of land with the same land cover; year by year from the clearing at campuses where both models agree on its date, to see whether green comes back.
  - **Known weak points.** Data centers go where towns are growing, and the comparison land cannot fully copy that; mark 3 covers only a two-year change. A loss at 500 to 1,000 m can be a later part of the same campus, houses, roads or power lines: the test does not say who caused it. In deserts there is little green to lose.
- 30 December 2026, 03:44 UTC. **GR1 passed, scored once.** At 500 to 1,000 m from the roofs NDVI fell by 0.030 more than expected (57 cases, 95% range -0.040 to -0.021; marks: below -0.006 and -0.02 or lower). In the time before, the same ring changed by -0.001 (line -0.004). Nearer rings: roof -0.456, 1 to 100 m -0.240, 100 to 250 m -0.126, 250 to 500 m -0.064; 1 to 2 km -0.012. The three rings from 1 to 500 m were already falling slightly before. Plain mean of the same land cover: -0.031. The test does not say who caused the loss. Details: projects/I_muddy_water/NOTE_GREEN.md.
- 30 December 2026, 03:45 UTC, before the colour of any pond downstream of these new sites was looked at. **HI2: after the ground of a data center is cleared, a pond within 2 km downstream sends back more red light than the other ponds nearby say it should.** A second try at the water question, asked for by Kareem after HI1 did not pass. The 2 km comes from looking at the HI1 result (+4.9% at 5 ponds), so only sites that HI1 did not use count here. HI1 stands as failed, and both are reported together.
  - **Sites.** Data centers outside the US from OpenStreetMap: 503 campuses, 112 not built in summer 2017 and built in 2025, 20 with open water of up to 100 ha within 2 km downstream. **12 campuses** in 9 countries have a clearing month on which both models agree, with enough years around it. No company of the promise test.
  - **Measure and marks as in HI1:** mean change higher than 95% of 10,000 draws with comparison ponds, and 5% or more. **Fewer than 10 cases with enough months: not decided** (HI1 had 12; lowered here before any of these ponds was opened, because only 12 sites exist). Scored once.
  - **What it can show.** One comparison pond drifts by 11% on its own. The mean of 12 must rise by about 6.5% to pass. A real mean rise of 5% passes 35% of the time, 10% 93%. **So a fail does not rule out a rise of the size seen in HI1.** In the rehearsal with stand-ins 11 of 12 had enough months; a planted rise of 15% passed, none planted failed.
  - **Shown beside it:** plain difference in differences, support vector machine, all ponds within 2 km on the way down, the fake date one year too early.
  - **Known weak points.** Those of HI1. Also: the models that date the clearing learned on US sites only and were not checked abroad; OpenStreetMap is uneven between countries; the season April to November is winter in Sydney.
