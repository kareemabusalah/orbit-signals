# Parking lots from free radar: it sees an empty lot, it cannot compare two chains

Scored once, January 2027. Rules, sites and code were public before any radar value of these stores was read ([PROTOCOL.md](../../PROTOCOL.md), ledger branch).

**Result: the sensor check did not pass.** Three of its five parts were met. Parts (d) and (e) were needed and were missed. As announced, the project stops here: no sales figure and no stock price was loaded.

![How much darker lots and roofs get](outputs/gate.png)

| Part | Needed | Found | Met |
|---|---|---|---|
| (a) April 2020, chains shut to shoppers | 2 standard deviations darker at 3 of 4 | Macy's 4.1, Best Buy 3.1, Kohl's 2.04, J.C. Penney 1.5 | yes, just |
| (b) Sunday after closing | darker, p below 0.01, at two chains | Costco -1.82 dB, Hobby Lobby -0.79 dB, both p 0.001 | yes |
| (c) Holiday peak | brighter than the yearly mean | +0.49 dB (0.39 at the low end), +0.57 against the roof | yes |
| (d) Stores closed for good | 70% of them darker | 51% of 55 stores; 49% at open stores with random dates | no |
| (e) Noise between two chains, year over year | 0.10 dB or less at 6 of 8 | 0.15 to 0.34 dB, 0 of 8 | no |

840 of 1,126 stores were used: 202 share a lot with another store and 84 have too few radar passes.

**What holds up**
- Costco's Sunday drop came back at 32 stores that were not in the pilot: -1.82 dB against -1.85 dB there.
- Roofs barely move on Sundays (-0.04 and 0.01 dB). In April 2020 the roofs moved by 0.0 to 0.3 dB, and not downward.

**What it cannot do**
- The noise between two chains is 1.5 to 3 times what the pilot suggested, also with 140 to 170 lots per chain. The pilot had one chain and estimated this; it did not measure it.
- In one quarter, a gap of about 0.3 dB between two chains would stand out. At Costco that is about 20% more or fewer cars. This assumes that brightness rises in line with cars and that a closed lot is empty. Real differences between retailers are a few percent.
- Stores that closed for good look no darker. Possible reasons, none tested: new tenants, neighbours using the lot, closing dates that come from a licence list, and a comparison year in which shoppers were already few.

**Limits**
- Passes come at about 18:00 to 19:00, not at the busiest hour.
- Store lists are today's, except for the closed stores. Outlines are from OpenStreetMap.
- Hobby Lobby and the closing test were set up on 1 January 2027, after the plan of December. The reasons are in the protocol.

Code: `02_sites.py`, `03_radar.py`, `04_gate.py`, `05_figure.py`. Contains modified Copernicus Sentinel data. Outlines from OpenStreetMap contributors (ODbL). Store closings from the USDA SNAP retailer list.
