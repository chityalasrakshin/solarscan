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
