# Phase 7 results

## Independent roof-area validation

The Ameerpet validation sheet has 24 assigned slots and zero recorded gross
roof areas. MAE, MAPE and signed bias are pending. The separate calibration
sheet has zero completed inset and obstruction pairs across 24 assignments.
Expected usable area, capacity, generation and payback rankings therefore
remain pending for roofs with positive unshaded inset area. Human observations
belong in working copies of the sheets. [Field instructions](FIELDWORK.md)

## Review against the project brief

- Inventory covers mapped Microsoft footprints in the historical DataMeet
  ward polygons. Missing buildings, merged roofs and the effect of clipping
  on boundary roofs have no independent coverage estimate.
- Setbacks and shadows are calculated per roof using sampled building heights
  and representative sun positions. Missing heights use the ward median.
  Neighbours outside the ward and hardware-specific shade losses are omitted.
- Annual generation uses PVWatts and NASA POWER. The Atlas comparison tests
  annual specific yield at an interior point per ward. Metered generation
  and the accuracy of per-building energy estimates remain unmeasured.
  The low and high outputs describe modelling scenarios.
- Payback uses household-load scenarios. Actual customer bills, residential
  eligibility, installer quotes and realised savings remain unverified.
- The static explorer supplies English and Telugu advice, per-scenario CSV
  and GeoJSON, totals and a ranking restricted to assessed paybacks. Phase 6
  exercised a phone-width browser. Readability in field use remains untested.
  [Map checks](../PROGRESS.md#phase-6-complete)

## Clean rebuilds on 2026-12-26

Both fresh checkouts used the same scripts, locked dependencies, Python
3.13.17, Windows build 26300 and an AMD Ryzen 7 7735HS with 13.69 GiB
of physical memory available to Windows. Only the configuration changed
between wards. Wall time covers Python launch through map export, including
online boundary, height and POWER access. The timed runs used the locally
cached Microsoft tile verified against its configured SHA-256 digest.
Setup time is excluded. Other workloads overlapped these single runs.

| Historical ward | Roofs | Default heights | Export rows | Wall time | Model yield | Atlas yield | Difference |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 98 Ameerpet | 1,967 | 111 | 7,868 | 139.81 s | 1,334.57 | 1,588 | −15.96% |
| 97 Somajiguda | 1,651 | 123 | 6,604 | 136.47 s | 1,334.58 | 1,587 | −15.91% |

Yields are in kWh/kWp/year. The comparison uses the 2022–2024 POWER mean
and the [Global Solar Atlas reference](SOURCES.md). In each ward all four
scenario CSV and GeoJSON exports matched the unique inventory IDs. Exported
geometries matched the generation layer and the available ward totals
matched CSV sums. Each scenario had 1,913 conditional estimates and 54
unsuitable roofs in Ameerpet, and 1,604 conditional estimates and 47
unsuitable roofs in Somajiguda. Both wards had zero ranked roofs.

The Ameerpet Python process reached a peak working set of 258.33 MiB.
A separate Somajiguda run including the Microsoft tile download took
376.50 s and reached 218.41 MiB. These are Windows PeakWorkingSet64
readings for the Python worker, polled every 50 ms through exit.
The cached Somajiguda run recorded elapsed time only.
