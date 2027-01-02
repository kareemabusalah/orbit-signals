# Orbit Signals

I test what free satellite data can see, and whether it tells you anything before the official numbers do.

Click a project name for its page, with the result on top. This repo keeps the rules, the history and the [ledger](https://github.com/kareemabusalah/orbit-signals/tree/ledger) of predictions.

| Project | Question | Status |
|---|---|---|
| **[Heat ladder](https://github.com/kareemabusalah/furnace-stops-from-orbit)** | Which industrial sites show their heat from orbit, from blast furnaces down to ordinary factories? Do furnace shutdowns show up before companies announce them? | You can see long stops: 17 of 21 look cold, against 12% of ordinary periods. I have not tested how fast a stop shows up |
| **[Reservoir shadows](https://github.com/kareemabusalah/lake-level-from-shadows)** | Can the shadow a canyon wall casts on a lake give the water level? | Eleven winters at Lake Powell: level changes to within 1 m |
| **[Parking lots, ten years later](projects/C_parking_lots/NOTE.md)** | Funds have counted cars at stores since about 2011. Is anything left in that signal, and when does it reach the price? | Radar sees a lot empty out, but did not pass its check: too noisy to compare two chains. No prices used. [Result](projects/C_parking_lots/NOTE.md) |
| **[Data center promises](https://github.com/kareemabusalah/data-center-promises)** | Do images show that a data center will be late before its due date? | Roof check passed on free images: 27 of 30 roofs found, no false alarms on 30 unfinished buildings. Main test: pictures read, score waits for one company's outcome. Nine [live predictions](projects/G_data_centers/NOTE.md) for 2027 are on the ledger |
| **[Clouds over oil hubs](projects/F_clouds_oil/NOTE.md)** | Are cloudier weeks over oil storage followed by lower oil prices? | Tested once on 2022 to 2026: did not pass. [Result](projects/F_clouds_oil/NOTE.md) |
| **[Muddy water near data centers](https://github.com/kareemabusalah/greenery-around-data-centers)** | Does clearing land for a data center muddy the pond downstream? | Tested on 14 ponds: did not pass. Again on ponds within 2 km at new sites: not decided, too few. [Result](projects/I_muddy_water/NOTE.md) |
| **[Greenery around data centers](https://github.com/kareemabusalah/greenery-around-data-centers)** | How far around a new data center does greenery fall? | Passed twice: the loss reaches 500 to 1,000 m from the roofs at 57 places, and 132 places where a data center was planned and dropped stayed green. About 55 ha extra goes per place within 1 km. [Result](projects/I_muddy_water/NOTE_GREEN.md) |
| **[Pixel position](https://github.com/kareemabusalah/pixel-position-from-lidar)** | How far off are raw satellite frames, and how much does a corrected camera model help? | About one pixel: 3.5 to 4.0 m. One plain shift brings it to 1.8 to 2.5 m, a more flexible correction made it worse. [Result](projects/H_geometry/NOTE.md) |

**First results (December 2026)**

- **Shadows show how far a lake rises and falls.** In free images of Lake Powell from eleven winters, the edge of the canyon-wall shadow gave the change in level to within 1.0 m (root mean square) over a 30 m range. I had set the mark at 2.0 m. The absolute level is 2.4 m too low, and I had to add a snow rule on the way. [Result and weak points](projects/B_reservoir_shadows/notes_series.md), [first test on three images](projects/B_reservoir_shadows/notes_shadow_test.md)
- **Free radar sees a store lot empty out.** At 38 of 40 Costco warehouses the lot is darker to Sentinel-1 on Sunday evenings, after closing, than at the same time on weekdays. The roofs show no change. [Details and limits](docs/feasibility/README.md) A larger check in January found the same drop at 32 other Costco stores, but too much noise to compare two chains: [result](projects/C_parking_lots/NOTE.md).

- **You can see long blast furnace stops from orbit.** 21 reported stops of 90 days or more at 14 plants in the US, Europe and Japan: 17 look cold in free heat images. Of the same weeks in other years, 12% do. It met all three marks I had set. Some running furnaces hardly ever show heat, so cold alone does not prove a stop. [Result and weak points](projects/A_heat_ladder/notes_long_stops.md)
- **Furnace shutdowns show up as cold, but running furnaces do not always show up as hot.** At Gary Works in 2020, two furnaces showed no heat in any clear image while shut down (0 of 6 and 0 of 10). After the restarts, No. 6 was hot in 6 of 13 images where the pass mark needed 7, so the check failed. [Result and limits](projects/A_heat_ladder/notes_gary.md)

![Eleven winters of Lake Powell from shadows](projects/B_reservoir_shadows/outputs/series.png)

## How it is done

- I fix the question, the odds and the pass rules before I see a result: [PROTOCOL.md](PROTOCOL.md).
- I publish predictions before the official figure and do not edit them: the [`ledger` branch](https://github.com/kareemabusalah/orbit-signals/tree/ledger).
- I report failed tests like the others.
- Mostly free data: Sentinel-1 and 2, Landsat, public gauges, company filings. The data center and pixel position projects use Planet images through its education and research program. I do not share those here.
- Tests run on Linux at every push. Functions I still have to write are marked as expected failures.

## Run it

```
conda env create -f environment.yml
conda activate orbit
earthengine authenticate
python common.py
python projects/B_reservoir_shadows/01_spike.py
```

Set your own Earth Engine project in `common.py`.

Research only. Not investment advice. Contains modified Copernicus Sentinel data. Store and lot outlines from OpenStreetMap contributors (ODbL).
