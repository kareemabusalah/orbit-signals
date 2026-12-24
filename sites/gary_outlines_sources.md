# Gary Works outlines: sources and status

Drafted 24 Dec 2026 by an agent (Sonnet 5.5) from NAIP visible bands. **Not checked.** `checked_by` is empty in every layer.

## Verdict on numbering: NOT SUPPORTED

Nos. 6 and 8 each need two independent documents that say where the furnace stands. None was found. The four furnace outlines are therefore labelled **A, B, C, D**, placeholders only. They run **south to north**, not west to east as the plan says, because all four furnaces sit in one north-south column (centroid x within 8 m of each other, 472682 to 472690 in EPSG:26916), so west-to-east gives no order. Which letter is No. 4, 6, 8 or 14 is unknown. Do not read any number into A to D. The numbering was not taken from appearance, heat or plumes.

## What the documents say

| Source | Link | What it says | Use |
|---|---|---|---|
| IDEM Significant Permit Modification 089-29236-00121 (Title V T089-7663-00121), 24 Aug 2010, pp. 24-25 | https://permits.air.idem.in.gov/29236f.pdf | Four blast furnaces, Nos. 4, 6, 8, 14, each with its own stoves, casthouse and slag pit. No. 4 built 1917 (200 t/h), No. 6 1910 (200 t/h), No. 8 1909 (183 t/h), No. 14 1974 (450 t/h). Unit ids IABF0308, IBBF0341, ICBF0354, IDBF0369. No coordinates, no positions. | Confirms the four units and that each has a casthouse and its own slag pit. No location. |
| CLUI, Old Steel, Gary Works | https://clui.org/projects/old-steel/old-steel-site-map/gary-works | "On the west side of the canal are the four blast furnaces at the plant, and the basic oxygen furnace shop." | Says only that the four furnaces are west of the canal (the slip). Matches the photo. No order. |
| Industrial History blog, "US Steel: Gary Works", reader comments (undated, private individuals) | http://industrialscenery.blogspot.com/2015/11/us-steel-gary-works.html | One comment: "4 south most, 6 middle, 8 north". Another: "lower right #8, next in the middle #6 and in the background #4", and "14 is just to the right out of this picture". Photo direction not given, so the two comments do not settle the order. | Single informal source, unverified, conflicting. Not enough. |
| Steel Market Update, 14 Apr 2020 | https://steelmarketupdate.com/2020/04/14/u-s-steel-idles-gary-works-bf-8 | Dates for No. 8 and No. 4 idling. Nothing on position. | Dates only (task A1). |
| Wikipedia, Gary Works | https://en.wikipedia.org/wiki/Gary_Works | "Four blast furnaces", no numbers or positions. | None. |
| Global Energy Monitor, U.S. Steel Gary Works | https://gem.wiki/U.S._Steel_Gary_Works | Returned HTTP 403, not read. | Open. |
| IU U.S. Steel Gary Works photo collection | https://digital.library.in.gov/Record/IU_USSteel-2147 | Photo record with no furnace number; the collection uses older numbering (12 furnaces). | Not usable. |
| Indiana IDEM, EPA petitions and ELPC comments on the 2025 Title V renewal | e.g. https://www.epa.gov/system/files/documents/2025-07/us-steel-gary-works-petition_7-4-25.pdf | Downloaded and searched: no furnace positions. | None. |

Not opened, by rule: TransitionZero polygons, Climate TRACE pages and pictures. OpenStreetMap was not used. No infrared band, heat map or thermal picture was opened.

To settle the numbering Kareem or the main session needs two independent documents with positions, for example an IDEM or EPA plot plan with stack coordinates, a U.S. Steel site map, or a dated aerial photo with labelled furnaces. Candidates not tried: IDEM Virtual File Cabinet plot plans, EPA RCRA corrective-action maps (facility IND005444062), GEM page when it is readable.

## Imagery

USDA NAIP via Earth Engine `USDA/NAIP/DOQQ`: `m_4108730_nw_16_060_20200606` (and the ne and sw quads of the same date) for drawing, `m_4108730_nw_16_060_20180707_20181211` to compare (clearer light). Bands R, G, B only; NIR band never fetched. Tiles in `projects/A_heat_ladder/outputs/cache/naip_*.tif` (gitignored). Public domain.

## How the outlines were drawn

Vector outlines were typed as coordinates in EPSG:26916 (geopandas/shapely) after viewing enlarged crops with a metre grid, then drawn over the photo and corrected (2 rounds). QGIS was not used (not running).

- `furnaces` A to D: rectangles around the furnace body and the structures beside it. Medium confidence on where the furnace body is, low on how far the cast house reaches. Stoves, ore yard and coke ovens were meant to be outside, but the rectangles are crude, and stoves may be partly inside A to D. The photo is oblique-looking because tall structures lean and cast long shadows.
- `other_hot`: three candidates identified by appearance only: H1 a steaming gravel area, H2 a large roofed building that may be the steelmaking (BOF) shop, H3 a gravel pad that may be a slag pit. Types are unconfirmed. Slag pits at the furnaces (one per furnace in the permit) and any coke plant or sinter plant were not outlined, because they could not be told apart from the photo. This layer is incomplete.
- `roofs` R1 to R10: plain warehouse roofs in Merrillville (R1 to R6, about 12 to 13 km south-southeast) and Portage (R7 to R10, about 14 to 15 km east-southeast). All inside Sentinel-2 tile 16TDM, all larger than the largest furnace outline (9,450 m2; smallest roof 11,700 m2). Away from steel mills, refineries, foundries and power plants. Roof edges were read from NAIP 2020 at 1 m and checked in overlay; edges are good to a few metres.

## 2026-12-24: slag pits added to `other_hot` (H3 reshaped, H4 to H10 new)

Close-up crops of NAIP 2018-07-07 (clearest) and 2020-06-06, visible bands only, with a 5 to 10 m grid, x 472560 to 472800, y 4606760 to 4607860. Outlines drawn on the 2018 photo, then checked over both dates (`projects/A_heat_ladder/outputs/gary_pits.png`).

- **H3 replaced.** The first-draft H3 was a loose gravel box. It is now the white, steaming, walled pit just north of the furnace 4 box. H1 and H2 untouched.
- **H4 to H10 new**, all `drawn_by` "agent draft from NAIP", `checked_by` empty, from appearance only. Pale grey or white pits with dark walls, three with a metal grid over them (H5, H7, H9). Pairs: H3+H4 and H5+H6 sit between furnaces 4/6 and north of 6; H7+H8 north of furnace 8; H9+H10 north of furnace 14. No pit was found south of the furnace 4 box (only coal/ore ground and one round pale pad, not outlined) or between furnaces 8 and 14.
- No outline overlaps a furnace box (checked in code). `furnaces` and `roofs` layers unchanged (compared before and after).
- **Caveats.** The 2020 photo sits about 4 to 5 m east of the 2018 photo on these ground features, so edges match 2018 and sit a few metres off on 2020. Whether the pits are used for slag (not water, scrap or coke) is from appearance only. H8 north half and H4 are low-to-medium confidence. Grid-covered pits and open pits next to each other may be one pit or two.
