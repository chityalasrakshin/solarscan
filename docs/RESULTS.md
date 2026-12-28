# Release results · 28 December 2026

[Command evidence](RELEASE_CHECKS.md) · [Calculation choices](METHODS.md) · [Field protocol](FIELDWORK.md)

## A–C · Provisional technical estimates

| Historical ward | Mapped | Default heights | External casters | Ranked per case | MWp | GWh/year | kt CO₂/year |
|---|---:|---:|---:|---:|---:|---:|---:|
| 98 Ameerpet | 1,967 | 152 | 718 | 1,920 | 65.254 | 94.749 | 63.955 |
| 97 Somajiguda | 1,651 | 154 | 980 | 1,596 | 61.400 | 89.151 | 60.177 |

Ameerpet has 4,393 bounding-box candidates, 2,421 outside or touching and five slivers. The 54 clips changed shapes. No repairs or high-IoU duplicates were counted. One empty inset remains. The input inventory can omit and merge buildings. The historical boundary is retained for reproducibility.

Mapped area totals 954,732.26 m². The inset retains 826,343.29 m² and annual light weighting leaves 820,803.86 equivalent m². The provisional obstruction assumption leaves 652,539.07 m². Low and high pair alternative obstruction losses with weather extremes, giving 79.99–103.33 GWh/year. The CEA factor estimates gross operational displacement. Adoption, grid marginal effects and embodied emissions are unknown.

## D · What changes against a simpler baseline?

Apply the same mean AC yield and 10 m²/kWp everywhere. Gross area alone gives 138.63 GWh/year. After the 0.75 m inset this becomes 119.99, then 119.18 with annual direct-light loss, then 94.75 with provisional obstacles. This is an ablation of simulated output. It cannot establish measured accuracy.

For 1,966 nonempty insets, compare annual equivalent shade loss against a 144-bearing run using the same 3 × 3 probe grid, height inputs and 120 m cutoff. Report unweighted mean absolute difference across roofs. The twelve-position comparator uses exact polygon sweeps with the new height and exterior inputs.

| Variant | Difference in percentage points | Kernel time |
|---|---:|---:|
| Assume no shade | 1.6699 | No ray tracing |
| Mean of 12 geometric positions | 2.3016 | 14.05 s |
| Annual irradiation, 72 bearings | 0.0125 | 1.13 s |
| Annual irradiation, 144 bearings | Reference | 1.50 s |

Annual horizon computation fell from 18.28 s to 1.13 s for 72 bearings by reusing candidate edges and enumerating subtended rays. Maximum absolute per-roof change versus the initial indexed ray implementation was 0 in this run. Angular agreement does not check grid density, height bias, true shade or obstructions. The 99 exterior height defaults use the same median. All 7,868 primary scenarios have a guide in both languages. Tests compare template numbers with row values at display precision. There was no household comprehension study.

## E · Economics

The medium top 50 starts at 4.47 years, conditional on a domestic account using 250 kWh/month. A total of 1,866 roofs tie at rank 55 because they all fit the same 2 kWp target. ID order resolves list cutoffs. All 47 below-minimum roofs remain in exports. No footprint has verified eligibility. The 100-unit zero-bill case earns only assumed monthly surplus credit. Realised payback is unverified.

For ms-123301331-551904 the estimated 81.26 m² gross roof has 56.42 m² inset and 26.99% annual direct-light loss relative to total POA. The provisional 32.75 m² equivalent area gives 3.27 kWp and 4,755 kWh/year. A 2 kWp medium scenario projects 2,904 kWh, ₹17,150 bill savings and ₹262 surplus per year. A ₹100,000 reference cost gives 5.74 years without subsidy. If eligible for ₹60,000 CFA it becomes 2.30 years. Neither is a quote.

## F · Both accuracy checks

**Roof area pending.** Zero of 24 gross validation slots and zero of 24 calibration slots are filled. No MAE, MAPE or signed bias can be reported. Validation requires at least 20 independent positive measured areas. The CLI reports the measured and unmeasured counts and reserve substitutions. No field data were used to choose modelling settings.

**Specific yield.** Against Global Solar Atlas the Ameerpet difference changed from −253.43 (−15.96%) to −136.00 kWh/kWp/year (−8.56%). The second ward gives 1,451.97 versus 1,587 (−8.51%). Ameerpet yearly yields were 1,460.55, 1,480.98 and 1,414.47 for 2022–24.

| Ameerpet mean stage | Annual value | Change |
|---|---:|---:|
| POWER horizontal resource | 1,831.52 kWh/m² | supplied diffuse plus horizontal direct fell short by 159.49 |
| Closed components, south latitude tilt | 1,873.27 kWh/m² | +41.75 from transposition |
| Temperature-adjusted DC per kWp | 1,711.15 kWh | −162.12 from nominal irradiance conversion |
| Other system losses | 1,515.77 kWh | −195.38 |
| AC after inverter and clipping | 1,452.00 kWh | −63.77 |

Enforcing horizontal energy balance added 117.43 kWh/kWp/year in the final AC result without changing hardware. Absolute conversion losses are not differences from the Atlas assumptions. Atlas uses longer-term weather and optimal tilt. There is no matched reference input series to allocate the remaining discrepancy uniquely. This compares models, not electricity meters.

## Compute and delivery

Windows, AMD Ryzen 7 7735HS, CPython 3.13.17, same host and separate single runs with other workloads. Baseline clean checkout with cached Microsoft tile, boundary and POWER plus online height tile took 96.39 s and 249.12 MiB peak worker working set. The uncached original tile fetch timed out. The release from checked extracts took 33.30 s and 247.93 MiB for Ameerpet, 23.86 s and 238.71 MiB for Somajiguda. Timings include launch through web export and exclude setup and upstream extract preparation. Input scope changed, so the full time difference is not purely algorithmic. No power meter readings are available. Desktop and phone-width browser checks passed. Physical low-end phone performance remains unmeasured.
