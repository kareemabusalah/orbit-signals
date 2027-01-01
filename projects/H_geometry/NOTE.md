# How far off are raw satellite frames?

Scored once, 1 January 2027. Rules and code were public before the three test frames were downloaded ([PROTOCOL.md](../../PROTOCOL.md), ledger branch).

**Result: raw PlanetScope frames over steep mountains were 3.5 to 4.0 m off, about one pixel. One plain shift per frame brings that to 1.8 to 2.5 m. A more flexible correction made it worse.**

![Where each place lies in the four frames](outputs/offsets.png)

| Frame (Nov 2026) | Looking to the side | Good matches of 74 | As supplied | After a shift | Six numbers | Frame camera |
|---|---|---|---|---|---|---|
| Practice, 23rd | 3.9° | 65 | 2.73 m | 1.54 m | 1.51 m | 1.60 m |
| Test, 27th, 18:30 UTC | 0.8° | 53 | 3.95 m | **1.84 m** | 2.06 m | 1.90 m |
| Test, 27th, 18:48 UTC | 7.2° | 53 | 3.54 m | **2.48 m** | 2.94 m | 2.56 m |
| Test, 4th | 10° | 59 | 3.53 m | **2.05 m** | 2.21 m | 2.03 m |

Misses are root mean square, east and north together, at places the correction did not see.

| Mark | Needed | Found | Met |
|---|---|---|---|
| HP1, miss after a shift | 3.0 m or less in all three | 1.84, 2.48, 2.05 m | **yes** |
| HP2, six numbers better than a shift | in two of three | in none; worse in all three | **no** |
| Control, sun on the wrong side | 5% or fewer match | 0 of 74 in every frame | yes |

- All four frames lie north of the lidar, by 2.3 to 3.6 m. East to west they are within 0.6 m. The cause is not known. If the two sides count pixels from the corner and from the middle, half a pixel (1.9 m) of it would be bookkeeping; this was not settled.
- No clear link with the side look: the frame at 10° is no worse than the one at 0.8°. Three frames cannot show more.
- The frame camera repeats Planet's own camera file only to 10 to 17 pixels, because these frames are stitched from strips. It was used for small changes only.

**Looked at after the result.** In the 7.2° frame the offset to the north goes 3.8, 4.1, 0.9, 1.6, 2.7, 4.3 m from top to bottom. It jumps by 3 m and then grows again. A smooth correction cannot follow a jump. That could be a seam between strips, which was not tested.

**Limits**
- One mountain range, one month, four frames.
- The miss includes the error of the matching itself and of the lidar (0.25 m). So the frames may be a little better than these numbers.
- Steep places only. Flat ground gives the matching nothing to hold on to.
- These are raw (basic) frames placed with their supplied camera file. Planet's finished map products were not tested.

**Steps:** `01_frames.py`, `02_match.py`, `03_correct.py`, `04_figure.py`. Lidar: USGS 3DEP. Image © Planet Labs PBC 2026, used through its education and research program; no image is shared here.
