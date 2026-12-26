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
