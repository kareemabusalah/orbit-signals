# Data center promises: working note

## Step HG1: can free images tell that a roof is on? Passed, 29 December 2026

Rule, marks and buildings were public before a test image was opened (`PROTOCOL.md`; commits a64d538 and 433ffe1). Scored once.

| Group | Right | Needed | Bright-only rule |
|---|---|---|---|
| Roof on, 30 buildings at 24 sites | 27 (90%) | 85% | 26 |
| No roof yet, 30 buildings at 19 sites | 30 (100%) | 85% | 30 |
| Matched empty land, 60 places | 0 false alarms | 10% or fewer | 4 false alarms |

Truth is Epoch AI's reading of sharper images (CC BY 4.0, <https://epoch.ai/data/ai-data-centers>). Separate code, using the whole outline, gave the same counts.

**What went wrong**
- Abilene 7 and 8: the roofs are covered in red dust and look like soil. The rule missed both.
- Los Lunas 2: a tent-like building with bright and dark strips, just under the brightness mark (0.444 against 0.45).

**What this does not show**
- Colour did most of the work. The bright-only rule would have passed too. Radar added one roof and removed four false alarms, all from snow.
- Most "no roof yet" cases are soil or foundations. Few are steel frames.
- In practice the rule called two half-covered roofs "on". It answers "mostly on", not "finished".
- It says nothing yet about late or on time. That is HG2.

**Open before HG2.** Several promise cases stand in dusty West Texas. A dusty roof read as "no roof" would be flagged late. That error would lean toward the result we hope for. It has to be settled before any promise building is opened.
