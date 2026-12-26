# Phases

0. Setup and sources: git, venv, pinned dependencies, layout, .gitignore, config, PROGRESS.md.
   Check access to each dataset; verify tariffs, subsidy, export rate, cost, emission factor.
   Accept: tests run; docs/SOURCES.md and docs/ASSUMPTIONS.md filled with citations.
1. Ward and footprints: propose 3 candidate wards (boundary availability, footprint and
   height coverage, building count, ease of visiting); human picks. Ingest and clean.
   Accept: boundary and footprints on a preview map; cleaning counts logged.
2. Usable area and shading: heights, setback, shadows, obstruction factor.
   Also generate data/validation/hand_measurements_template.csv (20+ buildings, varied sizes)
   plus a separate calibration set, with field instructions.
   Accept: a value or flag for every building; geometry unit tests pass.
3. Generation: pvlib yield, kWp, kWh, CO2, uncertainty range.
   Accept: yield compared with Global Solar Atlas and the error reported.
4. Payback and ranking: tariff engine, subsidy, scenarios.
   Accept: unit tests at every slab boundary and at 1, 2, 3, 5 kW against hand calculations.
5. Recommender: English and Telugu explanations.
   Accept: tests prove every number shown matches pipeline output.
6. Web map and ward summary, top 50, exports.
   Accept: runs locally, works at phone width, totals equal the sum of the data.
7. Validation and hardening: roof area error from the human's measurements, compute
   footprint, second-ward run, clean-clone rebuild, self-review against PROBLEM_STATEMENT.md.
   Accept: docs/RESULTS.md holds only measured numbers and known limitations.
