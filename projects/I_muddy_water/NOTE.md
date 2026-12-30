# Does building a data center muddy the water downstream?

Started 30 December 2026. **No pond downstream of a data center has been looked at yet.** This page covers the preparation only.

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
