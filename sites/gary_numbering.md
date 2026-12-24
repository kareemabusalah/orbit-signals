# Gary Works blast furnace numbering: documents found

Written 24 Dec 2026 by an agent (Sonnet 5.5). Not checked by a person. Outlines A to D are in `gary_outlines_sources.md` (EPSG:26916, one column, south to north; centres x 472685, y 4606892 / 4607042 / 4607204 / 4607692). Outline centres only were used here; the outline polygons were not opened. Numbering was not taken from appearance, heat or plumes. TransitionZero, Climate TRACE and thermal pictures were not opened.

## Verdict

- **One document ties numbers to positions, and it is good: an EPA-hosted state modeling inventory.** It lists the four furnaces' stove stacks by number with UTM coordinates. Stove stacks fall within 16 to 41 m (centre to point) of outlines A, B, C, D in order: No. 4 = A, No. 6 = B, No. 8 = C, northernmost (labelled "#13", which is No. 14) = D.
- **The rule needs two independent sources for No. 6 and No. 8. Only one was found.** The two tables used below (stove stacks and casthouse roof monitors) sit in the same inventory, prepared by one author from one plant submission, so they are not independent.
- The second lead (NEI 2020 release points) turned out to be uninformative: all of the plant's units share three coordinates.
- Result: **No. 4 / No. 6 / No. 8 / No. 14 = A / B / C / D is supported by one source family, not by two independent ones.** Keep it labelled single-source until a second is found.

## Source 1: Indiana Round 3 SO2 DRR modelling inventory (EPA-hosted)

- Document: "Indiana's Preliminary Recommendations Concerning Round 3 Designations for the 2010 1-Hour SO2 NAAQS", Attachment 2 (IDEM air quality modelling TSD), Enclosure 2, "Lake County DRR Source Modeling Inventory", Point Sources and Volume Sources tables, PDF pp. 94 and 102 (printed "4 of 13" and "12 of 13").
- Link: https://www.epa.gov/sites/default/files/2017-01/documents/indiana_drr_round_3_transltrprelimdesignationrecs_usepa.pdf
- Saved: `data/gary_docs/epa_indiana_drr_round3.pdf` (text in `drr.txt`, page images `page94.png`, `page_vol.png`). Read as data only.
- Coordinates: "East (X) (m)", "North (Y) (m)". The document says AERMOD/AERMAP used UTM with NAD 1983 and does not print the zone. Zone 16N is inferred from the values (they match the outlines' EPSG:26916 frame to tens of metres), so no conversion was needed.
- Each unit has its own point. These are stove stacks and casthouse roof vents, not furnace bodies.

### Stove stack point sources (US Steel, "Point Sources" table, exact wording of the description column)

| Row / ID | Description | East | North | Offset from nearest outline centre | Nearest outline, distance |
|---|---|---|---|---|---|
| 104 / 94021 | No. 4 BF Stoves | 472694 | 4606861 | 31 m south | **A, 32 m** |
| 105 / 94022 | No. 6 BF Stoves | 472697 | 4607006 | 36 m south | **B, 38 m** |
| 106 / 94023 | No. 8 BF Stoves | 472701 | 4607166 | 38 m south | **C, 41 m** |
| 107 / 94013BFSTOVE | #13 BF Stoves | 472696 | 4607680 | 12 m south | **D, 16 m** |
| 101 / 94066 | No. 14 BF Casthouse | 472643 | 4607841 | 149 m north | D, 155 m |

Notes:
- "#13" is the old name of No. 14. The permit lists only Nos. 4, 6, 8, 14 and an AIST article says the rebuilt No. 13 was to be renamed No. 14 (https://www.aist.org/u-s-steel-to-rebuild-gary-no-13-blast-furnace, search snippet only, page not opened). Row 101 puts the "No. 14 BF Casthouse" 160 m north of the "#13 BF Stoves", so the inventory itself uses both names at the northern end.
- Stove stacks sit within 12 to 38 m north-south of the furnace outline centres, and the spacing matches: stoves 145 / 160 / 514 m apart vs outline centres 150 / 162 / 488 m.

### Casthouse roof-monitor volume sources (same inventory, "Volume Sources" table)

| ID | Description | East | North |
|---|---|---|---|
| 447110 / 447210 / 447310 | #4 BF Casthouse Roof M | 472679.5 / 472685.4 / 472691.3 | 4606687.4 / 4606667.7 / 4606648 |
| 447410 / 447510 / 447610 | #6 BF Casthouse Roof M | 472683 / 472688.9 / 472694.7 | 4606848 / 4606828.3 / 4606808.5 |
| 447710 / 447810 / 447910 | #8 BF Casthouse Roof M | 472686.7 / 472692.5 / 472698.4 | 4606991.9 / 4606972.2 / 4606952.4 |
| 448110 / 448210 | #13 BF Casthouse RM | 472710.6 / 472713.1 | 4607478.3 / 4607461.2 |

Means: #4 (472685, 4606668), #6 (472689, 4606828), #8 (472692, 4606972), #13 (472712, 4607470).

Caution: these casthouse points sit **64 to 224 m south of the outline centres**. Plain nearest-outline distance gives the wrong answer for two of them (the #6 mean is nearer A, 64 m, than B, 214 m; the #8 mean is nearer B, 70 m, than C, 232 m). The order and spacing still match A, B, C, D one-to-one (y offsets from A, B, C, D: -224, -214, -232, -222 m: constant to 18 m). No other one-to-one shift fits, since a shift leaves the fourth outline without a casthouse. But the 220 m offset is unexplained (roughly a casthouse south of the furnace, or modelling coordinates that are only approximate). So treat the casthouse table as supporting order only, not position.

## Source 2: NEI 2020 point release points (no help)

- File: EPA 2020 NEI SMOKE flat file, point sources, https://gaftp.epa.gov/air/nei/2020/doc/flat_files/SmokeFlatFile_POINT_20230330.zip (155 MB). Saved to `data/gary_docs/nei2020_point/`. Read as data only with Python `-I` (needed `pip install zipfile-deflate64` because the zip uses Deflate64).
- Gary Works (IDEM site 00121, "US STEEL   GARY WORKS"): about 68 unit / release-point / process rows, but only three distinct coordinates:
  - lon -87.32166, lat 41.61679 (many units, mostly fugitive, no stack data): EPSG:26916 about 473202, 4607280; nearest outline C, 522 m.
  - lon -87.3114, lat 41.6125 (stack-parameter rows): about 474055, 4606801; nearest outline A, 1373 m.
  - lon -87.31321, lat 41.61051: about 473903, 4606580; nearest outline A, 1257 m.
- **Whole units share one or two coordinates, so NEI cannot place any furnace.** None of these points is within 500 m of a furnace outline. The release-point ids were not mapped to furnaces. (Scratch extracts: `nei_gary_units.txt`.)

## Sources checked, no position data

| Source | Link | Finding |
|---|---|---|
| IDEM SPM 089-48719-00121 permit + TSD (2025) | https://permits.air.idem.in.gov/48719d.pdf | Lists Nos. 4, 6, 8, 14 with unit ids (IAST0360 etc.), no coordinates, no layout text. Saved `data/gary_docs/idem48719/`. |
| IDEM SPM 089-29236-00121 (2010) | https://permits.air.idem.in.gov/29236f.pdf | Already in `gary_outlines_sources.md`. No coordinates. |
| EPA Indiana source characterization (2016) | https://www.epa.gov/sites/production/files/2016-07/documents/indiana_source_characterization.pdf | Mentions four blast furnaces, no coordinates. |
| EPA Round 3 final TSD, Indiana | https://19january2021snapshot.epa.gov/sites/static/files/2017-08/documents/13_in_so2_rd3-final.pdf | No unit-level table. Refers to the May 2017 re-run, whose inventory was not found. |
| EPA-hosted consent-decree summary | https://api.ai-analytics.org/epa-case/1400008499.md | Names only No. 6 blast furnace (sheeting). No location. |
| IDEM Gary Works page | https://www.in.gov/idem/cleanwater/lake-michigan-sites-of-interest/u.s.-steel-gary-works | Links agreed order, NPDES permit, inspection summary; Virtual File Cabinet link (https://vfc.idem.in.gov/DocumentSearch.aspx?xAIID=11591) not opened. |
| Residual risk docket EPA-HQ-OAR-2002-0083 modelling files | not found | Searches returned only the Federal Register notices; no per-unit coordinate file located. Open. |
| Fence-line monitoring plan for Gary Works | not found | Searches returned only ELPC fact sheets and the Title V petition. Open. |
| HAER/HABS, U.S. Steel plant maps | not found | Not searched beyond the IU photo records already listed. Open. |

## Still needed

A second, independent document for each of Nos. 6 and 8, for example an IDEM or U.S. Steel plot plan with labelled furnaces, the May 2017 Lake County re-modelling files (IDEM was said to have submitted new inputs), the IDEM Virtual File Cabinet for site 00121, or the fence-line monitoring plan. Fence-line and residual-risk files were not reached.

## Summary table

| Furnace | Outline letter supported | By which sources | How sure |
|---|---|---|---|
| No. 4 | A | Source 1 stove stack (32 m); casthouse roof monitors by order only (224 m south) | Medium-high; one source family |
| No. 6 | B | Source 1 stove stack (38 m); casthouse roof monitors by order only (nearest-outline test fails) | Medium-high; one source family. **Not two independent sources.** |
| No. 8 | C | Source 1 stove stack (41 m); casthouse roof monitors by order only (nearest-outline test fails) | Medium-high; one source family. **Not two independent sources.** |
| No. 14 | D | Source 1 "#13 BF Stoves" (16 m) and "No. 14 BF Casthouse" 155 m north; old name #13 | Medium-high; one source family |
| Any | (none) | NEI 2020 | No information (shared coordinates) |
