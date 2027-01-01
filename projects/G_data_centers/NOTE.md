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

## Step HG1-P: the same check with Planet images (3 m). Failed, 29 December 2026

Rule public before a test image was ordered (commit 4e2268e). Scored once.

| Group | Planet rule | Needed | Free rule, same buildings |
|---|---|---|---|
| Roof on, 34 | **26 (76%)** | 85% | 29 (85%) |
| No roof yet, 30 | 30 (100%) | 85% | 29 |
| Empty land, 64 | 0 false alarms | 10% or fewer | 0 |

Abilene: 1 of 4 roofs found. The free rule found 2 of 4. The free rule was run on these buildings after the Planet score, for comparison only.

**Why it missed eight roofs** (pictures looked at after scoring)
- Three in Abilene are partly or fully orange, as bright as the soil beside them.
- Two in Shackelford have an outline drawn wider than the roof, so under 80% of it was bright.
- Two in New Albany have snow on roof and ground.
- One in Kansas City is black. Epoch AI says so too.

**What it means.** Most of these roofs are easy to see by eye. The rule failed, not the images. It asked for a roof brighter than the ground, and that is not always so. On nine half-built practice buildings it said "not finished" each time, where the free rule said "on" for two.

**What follows, as fixed beforehand.** HG2 uses the free-image rule, with a red roof-like outline as "can't tell". The rule is not repaired and scored again on these buildings.

## Step HG1-E: the same check with Planet pictures read by eye. Passed, 30 December 2026

Rules and code public before a picture was ordered (fingerprint on the ledger branch), answers public before scoring. Scored once.
The 60 buildings of HG1, never seen in a Planet picture before. Two Claude agents read numbered pictures. An answer counts only if both agree.

| Group | Both agree and right | Needed | Reader 1 | Reader 2 | Free-image rule, same buildings |
|---|---|---|---|---|---|
| Roof on, 30 | **29 (97%)** | 85% | 29 | 29 | 27 |
| No roof yet, 30 | **28 (93%)** | 85% | 28 | 30 | 30 |

**The three misses.** Meta Prometheus 20: both readers said not finished, the free-image rule said on. Goodnight 3 and 4: one reader could not tell a dusty roof from a slab.

**What is weak about it**
- The readers are two copies of one kind of model and may share mistakes. They agreed on 58 of 60. A person read them afterwards, see below.
- They were shown the project's general rules and five commit titles, so they knew the subject was data centers. No tested site, date or answer was in them.
- Most "no roof yet" cases are bare ground. Few are steel frames, so little is known about that harder kind.

### A person reads the same 60 pictures, 30 December 2026

Kareem read them after the scoring, knowing the totals but not which pictures were missed. His answers were committed before they were compared. This is an extra check. It does not change the result above.

| Group | Kareem right | Both agents agree and right |
|---|---|---|
| Roof on, 30 | 29 (97%) | 29 |
| No roof yet, 30 | **17 (57%)** | 28 |

By the marks set for the agents (85% in each group), his reading would not pass. He gave the agents' joint answer on 46 of 60.

- **Eight pictures without a roof read as "on".** Seven are flat pads or foundations. On the eighth, part of the building is covered. A smooth pale pad with straight edges looks much like a roof at 3 m. The agents named the missing shadow as their reason on several of these.
- **Three "can't tell" and two left blank** (11 and 52) count as wrong. Picture 54 had no button pressed; his note, written before the comparison, says "no roof", and it is counted as "not on". Without it he has 16.
- **Picture 40** (Meta Prometheus 20) was read as "not on" by him and by both agents. Epoch AI says the roof is complete. Only one of its three days is clear. Not settled.
- **Picture 52 has the wrong outline, as he noticed.** Epoch AI's outline for Microsoft Fairwater Wisconsin 3 does not fit the pad in the picture of September 2025. Epoch AI says that part of the site was redesigned in 2026, so the outline is probably the newer plan. No roof is seen either way. The score stays; without this building the agents have 27 of 29.

**What it means.** The agents' good score does not show that the pictures are easy. Telling a finished pad from a roof is the hard part, and one person with a one-page guide often got it wrong. If a pad is read as a roof, a late building looks on schedule. He used a shortened guide, and this is one person, so it says little about trained readers.

## The main test (HG2): read, not scored yet, 1 January 2027

Two blind readers judged pictures from about six months before the due dates of 17 past promises, mixed with 24 known buildings. Their answers are public: `outputs/hg2_reader1.csv`, `hg2_reader2.csv`.

- Known buildings: both right on 23 of 24. The miss is Meta Prometheus 20 again.
- Promise pictures: they agree on 17 of 20. Which buildings the other three are was not looked at.
- **Not scored,** because IREN has not said whether Horizons 2 to 4 were delivered in 2026. The rule was published before any picture was opened.
- It may end without a verdict: 11 late cases are left and 10 readable ones are needed.

## Live predictions (HG3), 1 January 2027

Nine buildings with a standing promise for the first half of 2027. Two blind readers, all 12 known buildings right. The chance of "late" follows from the roof by a rule set beforehand. The simple guess is 60% for every building. Rows G-01 to G-09 on the `ledger` branch.

| Building | Promise | Roof | Chance of late |
|---|---|---|---|
| IREN Childress Horizon 2, 3 and 4 | end of February | on | 45% each |
| Cipher Barber Lake Phase I, all halls | end of March | on | 45% |
| TeraWulf Lake Mariner CB-5 | end of March | readers disagree | 60% |
| Core Scientific Pecos | end of June | on | 45% |
| Galaxy Helios Phase II | end of June | not finished | 80% |
| Hut 8 River Bend | end of June | not finished | 80% |
| Cipher Stingray | end of June | not finished | 80% |

- At the last three, most of the building is covered and one end is still open. By the guide that counts as not finished. So 80% may be too high there.
- A late building here is one that misses the newest date the company gave, in the company's own words. It is not a judgement about the company.
- Nine cases at seven places prove little.

Imagery used for the measurements: Planet Team (2026). Planet Application Program Interface: In Space for Life on Earth. San Francisco, CA. https://api.planet.com. No Planet image is in this repository.
