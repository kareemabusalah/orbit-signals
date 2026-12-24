# Prediction log

Predictions go in here before the official number is published. Rows are never edited; a correction is a new row that names the old one. The date of the commit on GitHub is the proof.

- `predictions.csv`: one row per prediction. Interval rows give a low (q10), middle (q50) and high (q90) value, so about 80% of results should land between low and high. Yes-or-no rows give a probability.
- `baseline` is the simple guess the prediction has to beat.
- `model_version` says `simple-rule` when no satellite data was used.
- Scores are filled in after the official figure comes out, for every row.

Research only. Not investment advice.

## Fixed in advance

SHA-256 fingerprints, published 24 December 2026, before the first shadow test was run and before any stock price was loaded. The files follow in the main branch; matching fingerprints show they were not changed.

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `b3e0a7476236404984495af1cb3196c3db3d44b0ad6f5dbc10c8eee1107ca9b7` |
| projects/B_reservoir_shadows/01_spike.py | `b117f3020671e193f4c5c5bee1ba548035798d14dbfd6a1aa5d4aa26d1b57301` |

Same day, after a crash fix found by the self-check on made-up data, still before any image was read (no rule changed):

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `8724313b37de0b622bceaf56bca98405e05036d3d4e1a3722eadf7b50c8c146a` |
| projects/B_reservoir_shadows/01_spike.py | `6fbef7b9a7eb1a734642181f0f2bf130694528e374e7849538b34410d99e5767` |

Same day, after widening the search area because the first bay held too few places to measure. Terrain and water maps only; none of the three test images had been opened, and the pass rule did not change:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `29fc4a5f52ee6d7c09450271bcaf0119ccf5db4b8ae6646cbb70e277db5f4d59` |
| projects/B_reservoir_shadows/01_spike.py | `9dd8ce9f3b4a2992bab82e49912928c10598a717643ec5d67669c8add1ff69b8` |
