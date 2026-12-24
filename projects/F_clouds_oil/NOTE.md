# Do clouds over oil hubs predict oil prices?

**Result: not in 2022 to 2026. The locked test did not pass.** Rules: PROTOCOL.md, 24 December 2026, project F.

Oil in floating-roof tanks can be read from space and clouds hide it. Hao and Wang (2023) report that a cloudier week is
followed by a lower oil return. This is our own version, built from the abstract and summaries: the paper could not be opened.

| Period | Weeks | Next-week return for a cloudier week* | 5% to 95% | Passes |
|---|---|---|---|---|
| **2022 to 2026, the test** | 258 | -0.54% | -1.17 to +0.08 | **No** |
| 2014 to 2021, the period studied before | 418 | -0.91% | -1.79 to -0.16 | Yes |
| Control: 2007 to 2012 | 313 | **+0.96%** | +0.45 to +1.46 | No, but not zero either |
| Control: ten places without oil hubs, 2022 to 2026 | 258 | +0.24% | -0.32 to +0.81 | No |

*One standard deviation cloudier.

- The satellite cloud number is sound: it matches airport sky reports at 0.86 (mark 0.70, 105 weeks).
- **A control failed.** Before such data was widely sold there should be no link. There is one as large as the published
  effect, with the opposite sign. So this method can show a "link" of that size where the story says there is none.
- **Looked at after the result:** without 2020, the year of the oil crash, 2014 to 2021 falls from -0.91% to -0.14% (-0.57 to +0.28).
  In our version the earlier finding rests on one year. This was not planned, so it is a lead and not a test.
- The test could miss a real effect: about 66% chance of finding it at the published strength, 27% at half.
- The public price file lacks some days in 2011 and one week in 2015. No gap falls in 2022 to 2026.
- This does not show that the paper is wrong. Its data and method may differ from ours.

Run: `01_clouds.py`, `01_clouds.py control`, `02_airports.py`, `03_price_test.py real`.
