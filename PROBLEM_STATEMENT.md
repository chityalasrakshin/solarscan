# SolarScan: implementation specification

Source: docs/original_problem_statement.pdf (nVisionX '27). This file is the build scope.

## Goal
Estimate rooftop solar potential for EVERY building in one ward in Hyderabad: footprints,
usable roof area after obstructions and shading, kWp, annual kWh, CO2 avoided, payback,
ranking, a map, and a plain-language explanation for homeowners.

## In scope
A. Ward and footprints
- One ward with a boundary polygon from a citable source. Record the source, date and which
  delimitation it follows (GHMC boundaries have been revised; do not mix versions).
- Footprints from Google Open Buildings, Microsoft Global ML Building Footprints and/or
  OpenStreetMap. Clean: clip, repair geometry, deduplicate overlaps, filter slivers.
  Log counts removed at each step.

B. Usable roof area and shading (every building)
- Remove edge setback, obstructions and shaded area.
- Shading from neighbouring building heights and solar position (pvlib) over representative
  days of the year. Prefer Google Open Buildings 2.5D Temporal for heights.
  Flag every defaulted height.
- Sentinel-2 (10 m) is too coarse to see rooftop obstructions. Never claim to detect them
  from it. Without properly licensed high-resolution imagery, use an obstruction fraction
  calibrated on a labelled sample that is SEPARATE from the validation sample.

C. Generation and payback
- kWp = usable area / area per kWp. Annual kWh from pvlib with NASA POWER or PVGIS weather.
- Payback = (system cost - subsidy) / (annual self-consumption savings + export earnings).
- PM Surya Ghar central subsidy, residential only: Rs 30,000/kW for the first 2 kW,
  Rs 18,000 for the third kW, cap Rs 78,000. Pro-rate fractional kW. Re-verify.
- TGSPDCL domestic tariffs (TGERC order for the current financial year). Tariffs are slab
  based and the category depends on monthly units: compute bill before minus bill after.
- Export settlement rate and net-metering rules from current TGERC documents.
- Non-residential or unknown-use buildings get no residential subsidy; label them.
- Household consumption is unknown: state scenarios and show sensitivity. Size a system to
  the smaller of roof capacity and the recommended size; report both.
- Rank by payback. Buildings too small for a system are listed as unsuitable, not ranked.

D. Data-driven component
- Plain-language homeowner recommender in English and Telugu. Numbers come only from the
  pipeline. It must work without a paid API.

E. Map and ward summary
- Web map: per-building kWp and annual kWh, payback colouring, building detail panel,
  search, recommender output. Usable on a phone by a non-technical person.
- Totals: capacity, generation, CO2 avoided, top 50 by payback. CSV and GeoJSON export.
- State whether totals are technical potential (full roofs) or recommended sizes.

Accuracy and compute (required evidence)
- Roof area error on at least 20 HAND-MEASURED buildings (MAE, MAPE, bias).
- Generation error against Global Solar Atlas or real meter data.
- Runtime, peak memory, machine used.

Beyond the baseline (innovation)
- Height-based 3D shading, and a low/expected/high uncertainty range per building.

## Submission extension requested 2026-12-28
Include the two-page method note, five-slide pitch, demo script, video and named ZIP from
the original brief. Until separate calibration is available, an explicit literature-based
scenario may be published as provisional. Independent validation remains mandatory.
User accounts and chat features remain out of scope.

## Done means
One documented command rebuilds all outputs from raw data; tests pass; the same pipeline
runs on another ward by changing only the config.
