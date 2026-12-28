# SolarScan · Ameerpet

[Explore the map](https://chityalasrakshin.github.io/solarscan/) · [Low-data list](https://chityalasrakshin.github.io/solarscan/lite.html) · [తెలుగు](https://chityalasrakshin.github.io/solarscan/lite.html?te) · [Judging evidence](docs/JUDGING.md)

SolarScan screens 1,967 mapped roofs in the **historical** 2018 Ward 98 boundary. Full-roof estimates are provisional. They use a transferred obstruction factor, scenarios for household consumption, and no presumed subsidy. Roof-area validation awaits human measurements. [Results](docs/RESULTS.md) · [Methods](docs/METHODS.md) · [Source register](docs/SOURCES.md) · [Assumptions](docs/ASSUMPTIONS.md) · [Audit](docs/AUDIT.md)

## Use the explorer

Tap a roof or type its ID or unique last digits. Try **551904**. On phones expand Details. The example's full roof is estimated at 3.27 kWp. Medium assumes 250 units each month and caps the system at 2 kWp. Compare the estimated payback with your actual bill, eligibility and installer quote. Household advice is available in English and Telugu.

An officer can choose a scenario, then open **Top 50 by payback** or **Export data**. Ranking uses the hypothetical domestic account, excluding systems below 1 kWp. Ties share rank and sort by ID. The full CSV and GeoJSON include all roofs and the assumption flags. The annual shade layer measures estimated lost direct irradiation as a fraction of total plane irradiation. Dated views show instantaneous shadow area. Select the target icon to reset or 3D for overhead view.

## Rebuild

Install uv, clone the repository and run from its root. The verified toolchain uses Python 3.13.17 and uv 0.13.10.

~~~sh
uv run --locked solarscan
~~~

uv installs the locked environment. The bounded inputs in data/extracts let the model rebuild without GIS services. The CLI checks SHA-256, rebuilds data/processed and web/data, and leaves field observations out of the site. The load, tariff and physical parameters live in config. Serve the explorer locally with the following command, then open [localhost](http://127.0.0.1:8000/).

~~~sh
uv run --locked python -m http.server 8000 --bind 127.0.0.1 --directory web
~~~

### Options

- `--benchmark` adds the finer annual shade comparison to data/processed/shade_report.json.
- `--config config/somajiguda.toml` switches to historical Ward 97. It inherits shared settings. Run in another checkout to keep both sets of outputs. Its field templates go under data/processed/somajiguda.
- `--refresh` acquires source inputs and writes a candidate under data/interim, printing its uncompressed SHA-256. It reuses verified boundary and Microsoft downloads and validated weather caches in data/raw. Run in a new clone for fresh downloads. Review changes before replacing the extract and updating the config hash. A new ward needs its polygon name, generation point, Atlas reference, tile coverage, sheet and snapshot paths. This reader requires one Microsoft tile and one Google height tile including the buffer. Additional street context is limited to the supplied OSM viewport.
- The optional satellite mode accepts a user-supplied MapTiler browser key. On loopback only, `?view=satellite` also checks an ignored web/data/maptiler.local.json file. Never upload a local web directory containing that file. Imagery is for inspection only.

## Rebuild and validate a ward

Use copies of the two [field sheets](data/validation/) and follow [FIELDWORK](docs/FIELDWORK.md). Keep observations outside git. The calibration sheet alone replaces all provisional obstruction factors. The validation sheet alone only scores independent gross footprint error. Both flags are optional.

~~~sh
uv run --locked solarscan --calibration path/to/calibration.csv --validation path/to/validation.csv
~~~

Read data/processed/validation.json for MAE, MAPE and signed bias. Fewer than 20 measurements fail validation. The provisional pitch, video and note describe the dated build and must be refreshed when results change.

## Release checks

~~~sh
uv run --locked ruff check src tests scripts
uv run --locked ruff format --check src tests scripts
uv run --locked mypy src
uv run --locked pytest -q --cov=solarscan --cov-fail-under=80
uv run --locked python scripts/site.py
uv run --locked playwright install chromium --only-shell
uv run --locked python scripts/browser.py
~~~

Use a fresh checkout for the release suite. The build test regenerates the primary provisional ward. The staging script creates a new dist directory using tracked public web assets and explicit output names. The browser script uses Edge if installed on Windows. Pass the HTTPS URL ending in / to check a deployment. On main, [Actions](.github/workflows/pages.yml) tests both configs and publishes the primary build to GitHub Pages. No paid service, private credential or backend is required.
