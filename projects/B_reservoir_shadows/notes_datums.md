# Heights: gauge and lidar on one datum

Checked 24 Dec 2026. Links opened that day; one needed a second route (see the table).

**Rule used in `05_score.py`:** gauge level in lidar heights = feet x 0.3048 + 0.888 m. The lidar is NAVD88; the gauge is taken to be NGVD29.

## Ways to get the offset (NAVD88 minus NGVD29)

| Source | What it says | Offset | Opened |
|---|---|---|---|
| USGS map service, Lake Powell layer ([link](https://grandcanyon.usgs.gov/server/rest/services/LakePowell/LakePowellTierElevations/MapServer/0)) | One feature pairs `elev_ft_ngvd29` = 3370.0 ("BOR Elevation") with `elev_ft_navd88` = 3372.91308594 (1028.06384 m). Layer height model: NAVD88 | 2.913 ft = **0.888 m** (the value used) | Yes, JSON read |
| USGS gauge 09379900 ([link](https://waterservices.usgs.gov/nwis/dv/?format=rdb&sites=09379900&parameterCd=62614,62615&startDT=2026-12-17&endDT=2026-12-22)) | Codes 62614 and 62615 on 20 Dec 2026: 3541.6 and 3544.6 ft. The file itself does not say which code is which datum; I read 62614 as NGVD29 and 62615 as NAVD88 from the plan's earlier note and from the sizes. Not confirmed from the file | 3.0 ft = 0.914 m, with 0.1 ft rounding on each value (2.9 to 3.1 ft, 0.88 to 0.94 m) | Yes |
| NOAA NCAT converter ([link](https://geodesy.noaa.gov/api/ncat/llh?lat=37.05&lon=-111.30&orthoHt=1100&inDatum=NAD83(2011)&outDatum=NAD83(2011)&inVertDatum=NGVD29&outVertDatum=NAVD88)) | 1100.000 m NGVD29 becomes 1100.990 m NAVD88 at 37.05 N, 111.30 W (VERTCON 3.0, sigma 0.006 m) | **0.990 m** | Yes |
| USGS report SIR 2022-5017 ([link](https://www.usgs.gov/publications/elevation-area-capacity-relationships-lake-powell-2018-and-estimated-loss-storage)) | Full pool "3702.91 feet above NAVD 88" and a 2018 survey in NAVD88 | 3702.91 - 3700 = 2.91 ft = 0.887 m, **if** Reclamation's full pool of 3700 is NGVD29 | Direct fetch got HTTP 403 from the command line. The page text was read through a different fetch tool, which returned the quotes above. I did not try to work around the block further |

The USGS map and the full-pool figure agree (2.91 ft). The gauge pair and NOAA are 0.03 m and 0.10 m away. All four agree to about 0.1 m. The NOAA value is a model for one point near Padre Bay; the lake spans a larger area.

## What is not settled

- **Reclamation's daily file does not state its datum.** The CSV has two columns, `datetime` and `pool elevation`, and no header text. The 0.888 m rule assumes it is NGVD29. Supporting evidence: on 20 Dec 2026 Reclamation reads 3541.93 ft, USGS NGVD29 reads 3541.6 ft (0.33 ft = 0.10 m apart) and USGS NAVD88 reads 3544.6 ft (2.67 ft apart). Reclamation is far closer to the NGVD29 column, so the assumption is probable. Not confirmed by Reclamation.
- **USGS and Reclamation differ by about 0.1 m on the same day** (3541.6 against 3541.93 ft). That is a different gauge reading or timing, not a datum. It goes into the gauge error and is small against the 2 m pass mark.
- **The lidar is NAVD88: stated by the catalog, not by a survey report.** The Earth Engine catalog for USGS/3DEP/1m says "All bare earth elevation values are in meters and are referenced to the North American Vertical Datum of 1988 (NAVD88)" (https://developers.google.com/earth-engine/datasets/catalog/USGS_3DEP_1m, read 24 Dec 2026). I did not open a project report for the Lake Powell tiles (surveys dated 2019, 2022, 2023). Mark as **not confirmed at survey level**.
- Cheapest remaining check: the project report or metadata for each Powell lidar survey on the USGS 3DEP site, if reachable.

## Changes in level

A constant offset cancels in a change between two dates, so HB3 (pair RMSE) and HB5 (error minus its mean) do not depend on 0.888. `05_score.py check()` asserts this: adding 5 m to every level leaves both unchanged. The offset only moves the mean error, which is printed both with and without it.
