# Orbit Signals

[![tests](https://github.com/kareemabusalah/orbit-signals/actions/workflows/tests.yml/badge.svg)](https://github.com/kareemabusalah/orbit-signals/actions/workflows/tests.yml)

**Satellite images can follow a lake's rise and fall to within 1 m and show how much open land goes when a data center is built. This repo tests what else they can tell, and what they cannot.**

The eight studies use **Google Earth Engine**, **computer vision**, **machine learning** and **statistics** in Python. For each one, the question and the pass mark were published before the result, and the tests that failed are here too.

## The three best

### [Pixel position from lidar](https://github.com/kareemabusalah/pixel-position-from-lidar)
Raw satellite frames were 3.5 to 4.0 m off. Matching them to lidar terrain with **FFT correlation** brings that to 1.8 to 2.5 m.

![Where each place lies in the four frames](projects/H_geometry/outputs/offsets.png)

### [Green land around data centers](https://github.com/kareemabusalah/greenery-around-data-centers)
About 55 ha of extra open land goes around each new US data center site. **Boosted trees** and a comparison with 139 sites that were never built show that ordinary growth does not explain it.

![New Albany, Ohio from 2017 to 2026: a data center campus is built and greenness within 1 km falls from 0.75 to 0.40](projects/I_muddy_water/outputs/timelapse.gif)

### [Lake level from shadows](https://github.com/kareemabusalah/lake-level-from-shadows)
The shadow of a canyon wall gives Lake Powell's level changes to within 1 m, over eleven winters. **Lidar**, sun geometry and a **least-squares fit** do the work.

![Eleven winters of Lake Powell from shadows](projects/B_reservoir_shadows/outputs/series.png)

## The other tests

| Question | Answer |
|---|---|
| [Do long blast furnace stops show from orbit?](projects/A_heat_ladder/notes_long_stops.md) | **Yes.** 17 of 21 look cold, against 12% of the same weeks in other years |
| [Is a data center roof on yet?](projects/G_data_centers/NOTE.md) | **Yes.** 57 of 60 right with free images. Nine predictions for 2027 are on the ledger |
| [Did two furnaces at Gary Works show as running again?](projects/A_heat_ladder/notes_gary.md) | **Failed by one image:** hot in 6 of 13, and 7 were needed |
| [Can radar compare two store chains by their parking lots?](projects/C_parking_lots/NOTE.md) | **No.** It sees a lot empty out, but it is too noisy to compare chains |
| [Do cloudy weeks over oil hubs come before lower oil prices?](projects/F_clouds_oil/NOTE.md) | **No,** not in 2022 to 2026 |
| [Does clearing land for a data center muddy the next pond?](projects/I_muddy_water/NOTE.md) | **No clear sign** at 14 ponds |

## How each study works

```mermaid
flowchart LR
    A["Write down the question and pass mark"] --> B
    B["Publish them"] --> C
    C["Collect the images"] --> D
    D["Score once"] --> E
    E["Report it, pass or fail"]
    E ~~~ Z[" "]
    style Z fill:none,stroke:none
```

- **Rules:** [PROTOCOL.md](PROTOCOL.md). Old lines are not edited; changes are added with a date and a reason.
- **Predictions:** the [`ledger` branch](https://github.com/kareemabusalah/orbit-signals/tree/ledger), published before the outcome.
- **Code:** one folder per study in `projects/`, scripts numbered in run order. Tests run on every push.

**Tools:** Python, Google Earth Engine, NumPy, SciPy, pandas, scikit-learn, PyTorch, GeoPandas, Rasterio, Shapely, Matplotlib

Research only, not investment advice. Contains modified Copernicus Sentinel data. Store and data center outlines from OpenStreetMap contributors (ODbL). Planet images were used through its education and research program and are not shared here.
