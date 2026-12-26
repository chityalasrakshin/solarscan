# SolarScan: rules for this repository

Read PROBLEM_STATEMENT.md and PLAN.md before any work. PROGRESS.md holds current state.

## Stack
- Python 3.11+, virtualenv; geopandas, shapely, pyproj, pvlib, pandas, pytest.
- Web: static MapLibre GL app reading generated GeoJSON (no backend unless proven necessary).
- Layout: src/solarscan/, config/, data/{raw,interim,processed}, web/, tests/, docs/.

## Rules
- Never invent data, measurements, tariffs, or accuracy numbers. Synthetic data only in tests.
- Never fill in hand measurements. A human provides them.
- Every constant lives in config/ with source URL and access date in docs/ASSUMPTIONS.md.
- Prefer official sources (TGERC, TGSPDCL, MNRE, PM Surya Ghar, CEA).
- Areas and distances only in a metric CRS (EPSG:32644 for Hyderabad).
- Respect data licences; record them in docs/SOURCES.md. Do not scrape map imagery.
- Never commit secrets or large raw data.
- Do not tune the model on the validation buildings.

## Working method
- Do one phase of PLAN.md at a time. State a short plan, implement, test, run on real data.
- A phase is done only when its acceptance checks pass. Show the command output.
- Then update PROGRESS.md, commit, report results and limitations, and STOP.
- If blocked (account, download, human input), say exactly what is needed. Do not fake it.
