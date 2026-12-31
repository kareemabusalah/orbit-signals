# Does building a data center muddy the water downstream?

**Result, 30 December 2026: did not pass.** Rules were published first (HI1 in PROTOCOL.md) and the ponds were scored once.

After the ground was cleared, the first pond downstream sent back 0.8% more red light than the other ponds nearby said it should (14 cases, 95% range -2.9 to 4.5). It had to be 5% or more, and higher than 95% of draws with comparison ponds. A large average effect, 10% or more, would have been noticed 94% of the time. An effect of 5% would have been missed more often than not, so a small one is not ruled out.

| Beside the test | Cases | Change | 95% range | Needed to stand out |
|---|---|---|---|---|
| First pond within 2 km | 5 | +4.9% | 0.2 to 10.3 | 7.0% |
| First pond farther than 2 km | 9 | -1.4% | -5.6 to 2.9 | 4.9% |
| Plain difference in differences | 14 | +1.4% | -2.3 to 5.3 | 4.5% |
| Support vector machine | 14 | +0.8% | -2.2 to 4.0 | 4.0% |
| All ponds on the way down | 14 | +0.9% | -2.3 to 4.3 | 4.0% |
| Fake date, one year too early | 12 | +3.0% | -1.1 to 6.8 | 3.4% |

The near ponds point the expected way, but five cases are too few, and the fake date gives a rise of about the same size where nothing should happen. That is a question for new sites, not a finding.

## Each pond
One pond drifts by about 10% on its own, so no single row shows that a site did or did not muddy its pond.

| Campus | Name on OpenStreetMap | Cleared (model) | Pond, km down | Pond, ha | Change |
|---|---|---|---|---|---|
| 94 | Amazon IAD-105 | 2021-08 | 0.07 | 0.6 | +6.6% |
| 123 | Meta Sarpy Data center | 2019-05 | 0.44 | 1.3 | +15.6% |
| 353 | DC BLOX Myrtle Beach Cable Landing Station | 2022-09 | 0.61 | 0.3 | -1.0% |
| 140 | QTS | 2024-02 | 0.96 | 0.9 | -1.2% |
| 90 | Amazon Web Services | 2018-11 | 1.31 | 0.4 | +5.6% |
| 317 | no name on the map | 2022-01 | 2.04 | 2.9 | +8.9% |
| 40 | Douglasville 1 | 2021-06 | 2.32 | 1.7 | -10.7% |
| 266 | Iron Mountain VA-6 | 2023-08 | 2.66 | 1.3 | +4.3% |
| 60 | Google | 2019-01 | 3.16 | 6.9 | -7.0% |
| 313 | DataBank | 2020-11 | 3.51 | 2.1 | +1.4% |
| 136 | QTS | 2023-04 | 3.72 | 13.1 | -3.5% |
| 273 | no name on the map | 2019-01 | 4.11 | 12.0 | +5.9% |
| 96 | Amazon Web Services | 2023-06 | 4.43 | 2.7 | -9.1% |
| 101 | Atlanta III | 2023-05 | 4.99 | 0.4 | -1.1% |

Two of the 16 campuses dropped out: their small ponds had too few clear months (campus 196 four before the clearing, campus 218 one before and one after). The scoring script writes every pond twice into `mud_cases.json`; the second copies were removed by hand. The averages do not use that file.

Weak points: clearing months come from models, storm drains are not on the flow map, and red light also holds haze and algae.

## Second try: ponds within 2 km, new sites
**Result, 30 December 2026: not decided.** The near ponds above pointed up, so ponds within 2 km were tested again at data centers outside the US that the first test had not used (HI2 in PROTOCOL.md, rules published first). 12 sites were usable, 9 had enough clear months, and 10 were needed.

The 9 ponds changed by +0.3% (95% range -4.1 to 5.5). The rise of 4.9% did not come back. All 14 near ponds together average +2.0%, worked out afterwards. Ponds this few cannot show a rise of 5%, so a small effect stays open. A plain difference in differences gives +3.6%, a support vector machine +1.7%, neither near the 6.5 to 7.7% needed.

| Campus | Name on OpenStreetMap | Cleared (model) | Pond, km down | Pond, ha | Change |
|---|---|---|---|---|---|
| 10288 | no name on the map | 2023-10 | 0.09 | 4.4 | +2.4% |
| 10087 | Google Datacenter | 2024-03 | 0.28 | 0.3 | +1.0% |
| 10121 | 각 세종 | 2020-12 | 0.52 | 17.4 | -6.7% |
| 10277 | 综合实验楼 | 2019-11 | 0.52 | 0.5 | -9.3% |
| 10305 | 成都超算中心 | 2019-01 | 0.54 | 0.6 | +12.0% |
| 10024 | Microsoft | 2019-08 | 1.29 | 33.6 | +14.4% |
| 10271 | CPH01 | 2022-04 | 1.6 | 0.6 | -4.0% |
| 10120 | Amazon Web Services  DUB62 | 2020-04 | 1.72 | 0.6 | -0.4% |
| 10402 | Digital Realty PAR12 | 2019-12 | 1.72 | 2.0 | -3.9% |

The clearing models learned on US sites and were not checked abroad.

## Sites
436 US campuses with 5,000 m2 of roof or more in OpenStreetMap. 86 were mostly not built in summer 2017 and are built in 2025. 43 of them have open water within 5 km down the slope that was already there in summer 2017. Some share a pond: 36 separate groups, 27 if only waters up to 100 ha count. Companies of the data center promise test are left out.

## When was the ground cleared?
Truth: 38 dates written down by Epoch AI. Whole sites are held out.

| Method | Within 60 days | Within 120 days |
|---|---|---|
| Greatest fall in NDVI, 12 months before and after | 34% | 47% |
| Same step in "bare or built" from Dynamic World | 26% | 34% |
| Logistic regression | 45% | 58% |
| Support vector machine | 50% | 60% |
| Boosted trees | 50% | 68% |
| Neural network | 45% | 63% |
| Convolutional network | 60% | 68% |

38 sites cannot separate 60% from 50%. Two rules that took the first lasting change did worse (39% and 16%): bare fields fooled them. Where the convolutional network and the trees agree within 60 days (23 of 38 sites), 87% are within 120 days of the truth, against 40% at the other sites. This filter was found on the same 38 sites, so it may do somewhat worse elsewhere. Some "errors" may be in the truth: at campuses built in steps, the written date can be that of a later building.

## Reading mud from colour
4,013 field samples, 30 organisations, tested only on organisations that a model had not seen. Typical error: average 2.30 times, red band alone 1.79, regression 1.76, boosted trees 1.71, neural network 1.71, support vector machine 1.67. The gain over one straight line is small. Five colour groups found without labels explain 30% of the differences in mud. These are clean spectra taken at the water. Satellite pixels over small ponds will be worse.

## Data
OpenStreetMap (c) contributors, ODbL. GLORIA, Lehmann and others 2023, doi 10.1594/PANGAEA.948492, CC BY 4.0. Epoch AI, CC BY 4.0. Dynamic World, CC BY 4.0. MERIT Hydro, Yamazaki and others 2019. Contains modified Copernicus Sentinel data.
