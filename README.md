# SolarScan

Phase 0 establishes the environment and source register for ward-level rooftop
solar assessment in Hyderabad. From the repository root, use Python 3.11+
and uv to install the locked dependencies and run the setup checks.

```powershell
uv sync --locked
uv run --locked pytest -q
```

The test suite runs offline after setup. Store downloads in `data/raw/`.
Keep derived intermediate files in `data/interim/` and outputs in
`data/processed/`. See the [source register](docs/SOURCES.md),
[configuration evidence](docs/ASSUMPTIONS.md) and [phase status](PROGRESS.md).

## Rebuild the ward preview

From the repository root, run:

```powershell
uv run --locked python src/solarscan/footprints.py
```

The command downloads the pinned boundary and footprint tile on first use,
verifies their checksums and reuses the local files on later runs. Open
[data/processed/preview.html](data/processed/preview.html) directly in a browser.
The same directory holds ward.geojson, footprints.geojson and cleaning.json.
Use --config PATH to select a different ward configuration. This reader supports
wards contained in a single Microsoft quadkey.

## Rebuild roof exposure and field sheets

After the ward preview, run:

~~~powershell
uv run --locked python src/solarscan/roofs.py
~~~

This reads the Google height tile online and writes
`data/processed/roof_assessment.geojson`. Each footprint carries its height
source flag, inset area, mean shaded area and usable-area status. The field
sheets and measurement definitions are in [the field guide](docs/FIELDWORK.md).
After fieldwork, pass the completed calibration copy with
`--calibration PATH` to calculate obstruction-adjusted usable area.

## Rebuild generation

After rebuilding roof exposure, run the following from the repository root.

~~~powershell
uv run --locked python src/solarscan/generation.py
~~~

The first run downloads hourly NASA POWER data. Later runs reuse the raw JSON.
The command writes per-building technical roof potential in `data/processed/generation.geojson`
and the annual specific yields and Atlas comparison in `data/processed/yield_comparison.json`.
For another ward, supply `--config PATH` with a reference pixel value and coordinates
inside that ward. After field calibration, rerun roof exposure and then generation.

## Phase 4 payback

From the repository root, rebuild the monthly yield profile and scenario table.

```powershell
uv run --locked python src/solarscan/generation.py
uv run --locked python src/solarscan/payback.py
```

Join `data/processed/payback.csv` to the inventory on `building_id` after
selecting one scenario. Compare the four scenarios using `monthly_load_kwh`,
`scenario_system_kwp`, annual bill savings, surplus earnings and simple
payback years. Check `sizing_basis` and `status` before using a result.
Only assessed rows have a payback rank. [Scenario definitions](docs/ASSUMPTIONS.md)

The Ameerpet outputs use the historical GHMC 150-ward scheme from the 2018
DataMeet snapshot. `low`, `medium` and `high` describe monthly household
load. `low_zero_bill` assumes the same low load with an eligible Gruha Jyothi
account. For unknown-use buildings each is a hypothetical domestic account.
Rows marked `ceiling_only` use a modelled upper limit on capacity while
obstruction calibration is pending. The payback itself can move either way.

## Homeowner recommendations

After each payback rebuild, generate the English and Telugu explanations locally.

```powershell
uv run --locked python src/solarscan/recommender.py
```

Join `data/processed/recommendations.csv` to `payback.csv` on both `building_id`
and `scenario`. The `english` and `telugu` columns are UTF-8 text. Each uses
the corresponding payback row, rounding annual units and rupees to whole
numbers for display. Generation requires no network access or API key.

## Explore the ward

After generating recommendations, build the map data and start the static
server from the repository root.

```powershell
uv run --locked python src/solarscan/webmap.py
uv run --locked python -m http.server 8000 --bind 127.0.0.1 --directory web
```

Open [the local explorer](http://127.0.0.1:8000/) in a WebGL2-capable browser.
Tap a footprint or enter its ID or unique ending digits. Select a household
scenario to update the map, homeowner explanation, ranking and downloads.
Each CSV and geographic GeoJSON contains the full ward for that scenario.
The map renderer, worker and data are served locally.

The summary counts full roofs once regardless of household scenario.
Expected totals require complete calibration coverage. Until then the
cards show capacity ceilings and high annual generation and emissions
estimates. Payback colours include conditional values, with the scale
recomputed for each scenario. Only assessed roofs enter the top 50.
Ties retain the pipeline rank and use building ID to order tied rows.

## Rebuild and validate a ward

From a fresh checkout run the whole pipeline with one command.

```powershell
uv run --locked python src/solarscan/rebuild.py
```

Use `--config config/somajiguda.toml` for historical Ward 97. Run each ward
in its own checkout to retain both sets of exports and survey assignments.
The pipeline uses the same output paths in each checkout. The initial run
needs network access to the [registered sources](docs/SOURCES.md). The two
digest-verified boundary and footprint files and the location-specific POWER
responses can also be supplied in `data/raw/`. Height sampling requires
access to the configured raster.

Pass `--calibration PATH` and `--validation PATH` for completed survey copies.
To score just the independent gross-area survey against the current ward:

```powershell
uv run --locked python src/solarscan/validation.py path/to/completed_validation.csv
```

The report gives mean absolute error (m²), mean absolute percentage error
relative to measured area, and signed mean error (model minus measured, m²).
See the [field instructions](docs/FIELDWORK.md) and [results](docs/RESULTS.md).

## 3D explorer controls

After upgrading from an earlier checkout, run the full rebuild above to
generate the surrounding footprints, sampled shade and monthly yield files.
Start the static server as described in [Explore the ward](#explore-the-ward).

- Switch between capacity, generation, shade and payback. In Shade, pick
  a date and local hour to inspect that sun position, or choose Mean shade.
- Select a coloured roof or press / to search. Cyan marks your selection.
  On a phone, tap Details or drag up the bottom panel. Use Ward overview
  to return to the full map.
- Toggle 3D for a flat view, use the compass for north and the target
  control to fit the ward. Export data downloads the selected scenario.
- The grey surrounding footprints give street context. Analytics use only
  the buildings within the historical ward.

### Satellite view

Choose Satellite in the map legend and enter a browser key from
[MapTiler Cloud](https://cloud.maptiler.com/account/keys/). If restricting
web origins, allow the address where you run the explorer, such as
http://127.0.0.1:8000. The browser requests imagery directly from MapTiler
under your account. Manually entered keys stay in memory until reload.

The [local satellite link](http://127.0.0.1:8000/?view=satellite) opens
imagery directly. On loopback hosts, SolarScan first checks the optional
Git-ignored `web/data/maptiler.local.json` for a browser key in the `key`
field. Anyone who can access this server can read that file. Keep it out
of deployments and shared exports.

Select a building and lower Solar overlay to inspect the imagery. The cyan
outline marks the ground footprint. Toggle 3D off for a top-down comparison.
Timing, viewing angle and georeferencing differences may affect alignment.
