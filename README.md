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

24 December 2026, 12:51 UTC, rules and code for the winter lake series, before any of the 40 unseen images was downloaded:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `c0f71c8452aedd32c6b71958b4fa375457332a3e400a84f0a0749c8540063c3f` |
| projects/B_reservoir_shadows/03_align.py | `1b672be875d266b9393e0986e48103ddc5da34f5f3961d1c0767c68b1f7cb71e` |
| projects/B_reservoir_shadows/04_levels.py | `da20666fe9598eb7dde90c306628b36ecc8caa9379a1552204591f7aed405bec` |
| projects/B_reservoir_shadows/05_score.py | `ff27ed1da4d7c9485436437db0dcb632d38efb5b7cfbf577ba3123feaf501ce6` |
| projects/B_reservoir_shadows/outputs/series_scenes.csv | `594b3e03d617ed0d7b13957e83cd4eb56fc5f53677d91f2e1f0757efb5c172c3` |

24 December 2026, 13:24 UTC, rules, dates, outlines and code for the Gary Works 2020 check, before any short-wave infrared image of the plant was opened:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `589b4f3e6f4bb2f50a9e87668f5e34005043cc02f586d1b22dbf9dd145abbb1c` |
| projects/A_heat_ladder/01_gary_check.py | `b7731552ab756031ea825fece25048f27897ed4f62030adda424fb592ca99f91` |
| projects/A_heat_ladder/gary_windows.csv | `2ef86f8e427f440ffce53b090af86b6b7a6ec7c8e7afcd869945841466886ccc` |
| sites/gary_outlines.gpkg | `b3d4dc39e6b164a9cc6ec07aaaad1dae66f7f9545718eacc22e74608f002395f` |

24 December 2026, 15:47 UTC, snow rule for the winter lake series, after the alignment gate stopped the run and before any winter lake level was read:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `bf3b46e03a825a666d337dc53721522703c13bf12b1d9230dd59e2e9a920585f` |
| projects/B_reservoir_shadows/03b_snow.py | `c5919f61221f9c7539099ca5c960ddd8e16ff3eb60a581c08648a763e7639ccb` |
| projects/B_reservoir_shadows/04_levels.py | `da20666fe9598eb7dde90c306628b36ecc8caa9379a1552204591f7aed405bec` |
| projects/B_reservoir_shadows/05_score.py | `ff27ed1da4d7c9485436437db0dcb632d38efb5b7cfbf577ba3123feaf501ce6` |

24 December 2026, 16:47 UTC, winter lake levels from shadows, before any was compared with the gauge:

| File | SHA-256 |
|---|---|
| projects/B_reservoir_shadows/outputs/levels.csv | `5e0cbf62ebe9a83dbf552dbe8ba69a2232fc875d0a5e47d10f077989ead33977` |
| projects/B_reservoir_shadows/outputs/levels_loo.csv | `f3086adc62fd49c446d4315b747a844bd82d9177ba44c91bb95c59cb3bbc17b6` |
| projects/B_reservoir_shadows/outputs/alignment.csv | `5cec026c41759bd96181dbc894f2b5816bceeafda936077adb4fb3469a3a946f` |
| projects/B_reservoir_shadows/outputs/snow.csv | `456dbf6c045927032fea57aa4935298be21412bfe54f1a8675d39900d44c691d` |

24 December 2026, 17:26 UTC, marks for the oil tank test at Cushing (HE1), before any tank photo or radar image was opened:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `04a385d7baf268ff14b3664ee58720c049b5c73822fca2c8c5e5f46098b48bb2` |

24 December 2026, 17:58 UTC, marks for the cloud test (project F), before any oil price was loaded:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `438b3d1716257761081d350e51e8d37bf36ec1bf0b1345f75dc7f7aa990b8b7e` |

24 December 2026, 19:14 UTC, cloud test (project F), before any oil price was loaded:

| File | SHA-256 |
|---|---|
| projects/F_clouds_oil/03_price_test.py | `253a8f26eb368aa1f45c45ae3ccca4613ef91c60b821db60aefd470368900106` |
| projects/F_clouds_oil/outputs/cloud_weekly.csv | `8c0ca5531e6bddddc037e1b62536971ffd0eef9b3a30ac5daddf177885efab43` |
| projects/F_clouds_oil/outputs/airport_check.csv | `db3d00d5d8432437bbd14a4a8c109ab3b4a371ee86346c3ec58d41ac9b936fbb` |

24 December 2026, 19:22 UTC, cloud test result (does not pass):

| File | SHA-256 |
|---|---|
| projects/F_clouds_oil/outputs/hf1.csv | `e6a13579e42f006d127afcd3acaf06188eb1a78a9b911911a37323ce2ef17ef0` |
| trials.csv | `3bf0c6003004572be36a925c74e8989505740e95d9116f565089a012dc43ec48` |

29 December 2026, 20:02 UTC, marks for the data center test (project G), before any image or stock price:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `46761c767441ceec2d9851c93a1ab1fca006abe2f54df5ac88fd3b1906fd349b` |

29 December 2026, 20:58 UTC, two definitions for the data center test, and the case list as it stood:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `6b8130c0b429e242e8b15cf527b89429357af7257e1a4b331eb24b7b44bea169` |
| data/datacenters/cases.csv (not published) | `201b0205bbef1480f8e1eca80c2688b93f8be103e9c7cefa164880ed24e3657e` |

29 December 2026, 21:06 UTC, HG1 replaced, before any image of a data center:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `696d41409ccf3049d9c4fead76b35b2bd12364799713b4d1637e20278c9e2151` |

29 December 2026, 21:22 UTC, image rule for data center roofs, before any test image:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `e7bf341bca8b3ab69f0b647137f0228eb241efd429de393487cb2f4414ecd55b` |
| projects/G_data_centers/04_chips.py | `b9ccde739b3c890375f15c4e12b4b113401268cff8afce25b4a05c8257426ffd` |
| projects/G_data_centers/05_practice.py | `86e28abb0a0cc4ca6b4f02fbc91001390c58f3654651be6e91ef6d9a68c8f937` |
| projects/G_data_centers/06_roof_rule.py | `09196a0c433b47855e1531480913cd336b1d8e0ea69d2615ddb6df626fac18a2` |
| projects/G_data_centers/outputs/hg1_split.csv | `2a3b622ed385a8fac7c3afb3649a01f52c2d74fb9010445f26203aba5b7175c8` |

29 December 2026, 21:25 UTC, result of the roof check (HG1), scored once:

| File | SHA-256 |
|---|---|
| projects/G_data_centers/outputs/hg1_test.csv | `73fcdc363bfeef977da4d0717358b1f97cf961bda44fd6f240b1b66dd7bab60f` |
| projects/G_data_centers/NOTE.md | `9d6b4f182674af77fe8f61b331167a4185496b2172a71f815d07052a52649763` |

30 December 2026, 01:07 UTC, roof check with Planet images, before any is opened:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `577f4a4abdc97aa050450dc8ac3c73ab6aad539fac1e449c2cb60a65362cd101` |
| projects/G_data_centers/outputs/hg1p_test.csv | `74d10ccb6b99b18477e41ed9211a31d52291337120462a458193c538fef53808` |

30 December 2026, 01:28 UTC, Planet image rule, before any test image:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `1a27bc308ef4e0bbb863a982d6eef51aa9b0e78f3b5a9fae858bd9552c34b8e5` |
| projects/G_data_centers/07_planet.py | `1f385ec9a7d23710e41326575e40c7752a241e6f410cf953964c56f9efbfe536` |
| projects/G_data_centers/08_planet_look.py | `d6a11ff8ad9e5b2e03568d1d57e0f1e236e99e1516c5b9a48dd06b1c7856b274` |
| projects/G_data_centers/09_planet_rule.py | `b8e1f214d052a494cc1e2caf593a774fdca2a9dd85d83504392863aa93343538` |

30 December 2026, 01:46 UTC, result of the Planet roof check (HG1-P), scored once, failed:

| File | SHA-256 |
|---|---|
| projects/G_data_centers/outputs/hg1p_test_scored.csv | `51ae4b07ab0ca5e55e58b5104233d879ebed125952e67e7861d403d77166ae89` |
| projects/G_data_centers/NOTE.md | `5845bee8f24eeaf53e781a4dcbcb6ba3f71db9e1e509814c00734fd71170a7fd` |

30 December 2026, 01:48 UTC, "can't tell" defined, before any promise building:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `b9fe5b62a14f0335491e5c230069746067f8459e067f2c148523200d50a313fa` |

30 December 2026, 05:49 UTC, blind check by eye (HG1-E), before its pictures were ordered:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `a507368a54fd82812e9fdbcddd560f9a65fbf5c9bad187d802b5484854d6c984` |
| projects/G_data_centers/13_eye.py | `9490352cda901a16bd3acb5d325d9f519e663a5f6454c3a45d1b3a3b2d10e87e` |
| projects/G_data_centers/EYE_GUIDE.md | `3e27e5c113b1e986b45924c19dc0eccce110818790645288eb9f96d651d364bd` |
| projects/G_data_centers/outputs/hg1_split.csv | `2a3b622ed385a8fac7c3afb3649a01f52c2d74fb9010445f26203aba5b7175c8` |

30 December 2026, 06:23 UTC, answers of both readers (HG1-E), before scoring:

| File | SHA-256 |
|---|---|
| projects/G_data_centers/outputs/eye_reader1.csv | `90b29037e3798c1371217169f317e2e97ad0e2b11e0e1b2277c6922ae0ea08c5` |
| projects/G_data_centers/outputs/eye_reader2.csv | `c9e777bd56d1b41d2a3654ae68c2e65f4d02c70b666f079c4c154384c807666a` |

30 December 2026, 06:24 UTC, result of HG1-E:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `05671b4236b46cf7af1889751fb43a33eceacc767ee86abdb7a7efb7de39e586` |
| projects/G_data_centers/outputs/eye_scored.csv | `5245f48aa4d83b0cb2aeb0653f3cd00a88bb3041b67ad3d091556c33318da419` |

30 December 2026, 07:56 UTC, long stops of blast furnaces (HA12), before any heat image of these plants was opened:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `46cf139b30d859a5bad705abfd021df4cba8daf6c1f509c7d2c7730732f0ba51` |
| projects/A_heat_ladder/01_gary_check.py | `b7731552ab756031ea825fece25048f27897ed4f62030adda424fb592ca99f91` |
| projects/A_heat_ladder/07_long_stops.py | `2eeea9f036561fd90c501193790282af5015f39c17f95e3256c13da25a9ceed2` |
| projects/A_heat_ladder/long_stops/stops.csv | `c7626934c6c98f10233bfd09680c35a69591f1bac252aa7fa48d21820148505f` |
| sites/bf/AHMSA.geojson | `afcbdfc856814a9aeacf5771424b25967afd20b854ca4f19f315254b15af8a7d` |
| sites/bf/Chiba.geojson | `f383fa15b9db3d58a9a7aa661dabb5dfca3242b88ddccf6058a6d7e2ea3cc9fd` |
| sites/bf/Cleveland.geojson | `27233bde3e6b81fcabe372b53ffc5a04a1dfe74b7d14dcab76db9c9547d750ee` |
| sites/bf/Dabrowa.geojson | `13fadddc05d41ca302a4149ff594b09f71070da641b48911da74c29cff243c47` |
| sites/bf/Dofasco.geojson | `4b1ee973b1154ff5df86f41dcf06daec89464c83325f89d5beb0c69f5bc953a8` |
| sites/bf/Dunaferr.geojson | `69cde169c2d0a59dfa48873c43a1c2b764838565bfe30027a7da556d43d1eeee` |
| sites/bf/Dunkirk.geojson | `acd4bdeb7beb6b3b0177e8e95e6750c3088edacf4c3aecc975e6f2328833c9df` |
| sites/bf/EdgarThomson.geojson | `3a68d00e56397c25e907ca8e358acfbb60d6081f4832c3764521bff45f6ca03b` |
| sites/bf/Gent.geojson | `fa1af499a89e9ea48c35ac4bc9bd1ddab4affb02a62302a55d38b69b00ee7e73` |
| sites/bf/GraniteCity.geojson | `ebc65bf9c06624f2899ca3988b927c9d24b6e97bb7c8f5f2206cdc7b52e922a0` |
| sites/bf/GreatLakes.geojson | `02c41eb7ad587cea404a4ba0dd5898a08e7719250d18135fe7d23bc25b15274a` |
| sites/bf/IJmuiden.geojson | `b7f2711524ddaa4f4c6f40bc81c7a22c4c87ce052f0d6f0916d5742dfba45747` |
| sites/bf/IndianaHarbor.geojson | `773d198367cb5dd7ec2bc8ad9597ea36b0440093f57fe0e647ad8ddf4ce78f7b` |
| sites/bf/Kokura.geojson | `e16d1cd9aa4fbb4de04755603805ea180eb5ff7a363957ec63b9245f5bddfff5` |
| sites/bf/Krakow.geojson | `69cde169c2d0a59dfa48873c43a1c2b764838565bfe30027a7da556d43d1eeee` |
| sites/bf/Kure.geojson | `74d34878c8d9fef2efaf1e5bc53c463b17e245880f193689174a6633a935a286` |
| sites/bf/Nagoya.geojson | `a90acfbc4e4ee5910dbad21ce3daf2baa25a6576e937031437af0c076a713a6f` |
| sites/bf/PortTalbot.geojson | `85b23ffd53c51dabb89f8e16c21ed5a1a4be5e603f0041982fc89b99960befc1` |
| sites/bf/Taranto.geojson | `8bcb6f38010d1be9c4160ad045b8779d67e45a625faa8c7e83621909de970736` |

30 December 2026, 07:59 UTC, readings of every clear image (HA12), before scoring:

| File | SHA-256 |
|---|---|
| projects/A_heat_ladder/long_stops/images.csv | `50974140e1eb9079b7978af6c45b86fdce547bdee61f95b62a8d75c4bb0dbccf` |

30 December 2026, 08:00 UTC, result of HA12:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `eaed1c0ff7d26a79d6e587c1a16fd4afaae67b473c6e1205434e6dc23b4079f0` |
| projects/A_heat_ladder/long_stops/windows.csv | `1e7c615e8fa00bb8e6beb3fcf212a27b471a3c64f45f4965f7a1b8094b7048f7` |
| projects/A_heat_ladder/long_stops/result.json | `e510c05cdbd588191f34da347a8ec469e87c63f91808c3fcd6976c6458570a2b` |

30 December 2026, 22:33 UTC, ponds downstream of data centers (HI1), before their colour was looked at:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `269add9905ca05b0e17290e2d2cd2ba84d064f7d07b625c3b9c4f6b8bb40c761` |
| projects/I_muddy_water/02_ponds.py | `454835ced49b388198178d099a1eafadaa21cd2539003ca510b1d3e590b421c2` |
| projects/I_muddy_water/03_clearing.py | `c9a270a02c84b7056b6724e0b6f5330056311dd6efac3adec40ae550e2d1060b` |
| projects/I_muddy_water/06_pond_colour.py | `500c3aac8c9a5c2b4090399e5b94401aca3d8baffbc78812e1eed744cd54e281` |
| projects/I_muddy_water/outputs/ponds.json | `7692067e0d8c8eefba5916fdbbeeeccfc8d259708e6a6e92104af40f786bef92` |
| projects/I_muddy_water/outputs/clearing_dates.json | `e2a903a12c387b768f307353a45675bec81fc04a1aa05332ecf0f5c94b6fa31f` |
| projects/I_muddy_water/outputs/pond_noise.json | `cd79f8f1ced544beb7fb250a0b472786308ef00902c6b84a4feb1cdf6b557b07` |

30 December 2026, 22:33 UTC, correction to the HI1 line, before scoring:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `e19695910d85ff87e5ef8d55d97d1a1a4fc6d2fd8dbcfec19256180bbbb02ec1` |

30 December 2026, 03:39 UTC, greenery around data centers (GR1), before that land was looked at:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `d59d4fcd35619c08eb2075b6f51b97fcdabaab016cd7882aed6fff683043a7f0` |
| projects/I_muddy_water/02_ponds.py | `454835ced49b388198178d099a1eafadaa21cd2539003ca510b1d3e590b421c2` |
| projects/I_muddy_water/03_clearing.py | `c9a270a02c84b7056b6724e0b6f5330056311dd6efac3adec40ae550e2d1060b` |
| projects/I_muddy_water/08_green.py | `a4c2ac665c39251cd85c2594f568f8f3dda0443aac28c5e12bdfeedd213f0a02` |
| projects/I_muddy_water/outputs/campuses.geojson | `013bacea44f7ee0136fcb350d27fe6d51d0ceff24b1457734b2722e53187b5ce` |
| projects/I_muddy_water/outputs/clearing_dates.json | `e2a903a12c387b768f307353a45675bec81fc04a1aa05332ecf0f5c94b6fa31f` |
| projects/I_muddy_water/outputs/green_fakes.json | `faa6d31adc4a239826a24f1eb8a4ad7565d4e1e84d0ade3a1fb5b048af3c8951` |

30 December 2026, 03:45 UTC, ponds within 2 km at new sites (HI2), before their colour was looked at:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `94c20e20b95d5c94df6a0ebad181a82ec9ab6f26d0e99f33b753229594ac5b79` |
| projects/I_muddy_water/02_ponds.py | `454835ced49b388198178d099a1eafadaa21cd2539003ca510b1d3e590b421c2` |
| projects/I_muddy_water/03_clearing.py | `c9a270a02c84b7056b6724e0b6f5330056311dd6efac3adec40ae550e2d1060b` |
| projects/I_muddy_water/06_pond_colour.py | `500c3aac8c9a5c2b4090399e5b94401aca3d8baffbc78812e1eed744cd54e281` |
| projects/I_muddy_water/07_world.py | `4527480ce220f141f6900aade97164618e4cee9aa5fd4259337fa3eb6e09b689` |
| projects/I_muddy_water/outputs/world/near/ponds.json | `95afc9ffc44782206a1073006fcd75e59d29c67078f699a9228a93597d179c7e` |
| projects/I_muddy_water/outputs/world/near/clearing_dates.json | `ccf22842e595e28dbcb96e406144052d106c3187395255392a0aa19fd75cf396` |
| projects/I_muddy_water/outputs/world/near/pond_noise.json | `695e385fbec73a58eb1ee02d23d7951050e0c3fff6cb731abbfc9100452531f5` |

1 January 2027, 01:04 UTC, last rules for the data center promises (HG2), before any picture of a deciding date:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `5e12d0a4237f8a94960a435e54b44ced1634a54926504ce17a1b428cd00ed8be` |
| projects/G_data_centers/07_planet.py | `1f385ec9a7d23710e41326575e40c7752a241e6f410cf953964c56f9efbfe536` |
| projects/G_data_centers/13_eye.py | `9490352cda901a16bd3acb5d325d9f519e663a5f6454c3a45d1b3a3b2d10e87e` |
| projects/G_data_centers/14_hg2.py | `20e5d074afc33c0af13bc4d749883fe8724aa53fd961f9b88c9b6aa92e1a73fc` |
| projects/G_data_centers/EYE_GUIDE.md | `3e27e5c113b1e986b45924c19dc0eccce110818790645288eb9f96d651d364bd` |
| projects/G_data_centers/outputs/outlines.geojson | `14678ad9700c89107a9ce05d71626900919268b5c13fa5a50dff7bd5df63dc13` |
| projects/G_data_centers/outputs/outlines_drawn.geojson | `442e438abba118c53aa28f9cb6e4fcaaadbb6beb14cc5bf959bb27cffaaf494e` |

1 January 2027, 01:08 UTC, additions to the last rules for HG2, before any picture of a deciding date was opened:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `cf9c7a34412c7c39aa1b731857f204ef3ce0e8defa61b4af426e13c4588928f1` |

1 January 2027, 01:59 UTC, answers of the two blind readers for HG2, before they were joined with the places or outcomes:

| File | SHA-256 |
|---|---|
| projects/G_data_centers/outputs/hg2_reader1.csv | `bb4fa834059160533d9e84578162fb049902879dd17e99f5c7da09e1c55b4710` |
| projects/G_data_centers/outputs/hg2_reader2.csv | `8207aec3b4b9569974fe5b19308ff135358ae1893442fd61f9a4a04a28547b93` |

1 January 2027, 05:17 UTC, rules for the live predictions (HG3), before their pictures were ordered:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `0afc1e902b83082e9b4732b286b5c5cb13b743f4ceffde8829816491e1403701` |
| projects/G_data_centers/15_live.py | `2ae9193eb96799c07db2481285f9c87253dacb5201e5caf933ef32512b62e958` |

1 January 2027, 05:26 UTC, rules for the parking lot gate GC1, before any radar value of these stores was read:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `8b6869b299c6dfa902c9c9033c77a93a6925bc44dab9a16983b782a3b948ba24` |
| projects/C_parking_lots/02_sites.py | `6a6ea295aa197ebff1ef5ef60ee8ec55d20589650caed73c98d01cdf2d8e46b3` |
| projects/C_parking_lots/03_radar.py | `8baa2b49ce282ac3f18de85bf9f71c4dbc2d0cfe463549eaecbbe82205dd62d5` |
| projects/C_parking_lots/04_gate.py | `795f8239b9171ad1affc41baee4c6dc0a5d4463993b7a517853dcebddd0a9561` |
| projects/C_parking_lots/outputs/lots.geojson | `da8d9af4d1db856d0659fc863406accff6d325fa1b77407a5c962a27a099694b` |
| projects/C_parking_lots/outputs/pilot_stores.json | `b2ade50fa20d90d8143ffdf68b8afa1e4037481c37efd3c0cb2c773a8de0c78a` |

1 January 2027, 05:28 UTC, rules for the pixel position test, before its three frames were downloaded:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `81d84a8de18d05b66c54757a5546b9baee108c5cfde9241cd7a6ee7458dacb70` |
| projects/H_geometry/camera.py | `728b4cdcee311b39a256e4aefeeac8e6fe60af422f8ab5fb1a40eb9c4f3877ac` |
| projects/H_geometry/01_frames.py | `6a80261d1b42b08148a232619479be652390c303f3c822929f1047ad168acd57` |
| projects/H_geometry/02_match.py | `b2e1e6b761bdcfe720403ba478e59dbca6dda416b4812569a325026ce84715fd` |
| projects/H_geometry/03_correct.py | `82fa53a1f70356fc59849c82b5d2e0f6b3d9ffbe72fcf73ca2930bba8a445dae` |

2 January 2027, 05:18 UTC, rules for the comparison with dropped data centers (GR2), before any land near them was looked at:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `3b227817cf760638e524a7270fb1523d58f0d8635bf688f6c87df97fb3b55240` |
| projects/I_muddy_water/08_green.py | `fe1ba05c2b9379d5f5749f60dceaa2cc93ebc2ba19b065420fb69048a919b07f` |
| projects/I_muddy_water/12_planned.py | `b106ed32c45806b473e35cbda345cd0f5864c6175633ec5edda08eff808a02c9` |
| projects/I_muddy_water/13_compare.py | `fb560537663fcdbba8a6042560a3df0020c70237ed482b3b81188ba1f1386cf4` |
| projects/I_muddy_water/outputs/planned.geojson | `80434988ff95c923bda9e435c0b67dbb7ef0a90a2cda640aeadedfce4cb087e6` |

2 January 2027, 05:51 UTC, rules and formula for predicting cleared land abroad (GR3), before those land maps were read:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `f18c91c4e416265d7b39cc6593a4ce4d9f626efb75eaacdcb231f92b1cce3340` |
| projects/I_muddy_water/15_predict.py | `5fe9a1b7b5bb6123c0dceaa0ecfdafc44dbe27041140bb3b3bf046c8156be65e` |
| projects/I_muddy_water/outputs/predict_model.json | `49f2d1577e43e8aa18a69f353bf972ca7edaa3c25d9706beb74195bad57d2a21` |
| projects/I_muddy_water/outputs/world/campuses.geojson | `1d9e4b3c30ed01908770ab7834528ebb129d63b5b53259d537b3502de99a1910` |
| projects/I_muddy_water/outputs/world/built.csv | `ea0be5e3dd2c8683b0ddd45ac1dca234430be078341831d9e8977e7d2c016816` |

2 January 2027, 05:56 UTC, rules for the test on unseen US sites (GR4), before those land maps were opened:

| File | SHA-256 |
|---|---|
| PROTOCOL.md | `12d3ae719eced3e269813c8c2498e2d73b4567e8b5f433c5378d5b1e336564f6` |
| projects/I_muddy_water/15_predict.py | `8cd8a53abc44003b44a0f848e538bbc95b4040011cf5fe18bd0240b873c4e0a6` |
| projects/I_muddy_water/outputs/predict_model.json | `49f2d1577e43e8aa18a69f353bf972ca7edaa3c25d9706beb74195bad57d2a21` |
| projects/I_muddy_water/outputs/predict_floor.json | `b3a7bec6f349450f589061cd1343ccc8ad50a1e72e8c0140b62c03340ffa05dc` |
| projects/I_muddy_water/outputs/unseen.geojson | `b131c98fc95568565669165b238000f83137f2934c6fcfb650f840459825f4c7` |
