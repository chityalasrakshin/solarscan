# SolarScan progress

Phase 0A: CLOSED. All six decisions were approved. See [the reuse record](docs/REUSE.md). Reopen only on request.

## Phase 0 complete

Verified 2026-12-26 on Windows with CPython 3.13.17, the locked uv environment
and pvlib 0.16.2. Setup checks from the repository root:

```text
> uv run --locked pytest -q
..                                                                       [100%]
2 passed in 1.62s
```

Real-data checks in the same environment:

```text
Projected ward features: 145 CRS: EPSG:32644
NASA POWER: 24 UTC hours; 3 variables; pvlib: 24 solar positions
```

[Source access and licensing](docs/SOURCES.md) and [verified assumptions](docs/ASSUMPTIONS.md)
record the historical boundary snapshot, regional footprint and height probes,
generation reference access, and official financial and emissions inputs.
The reference-cost scenario uses an MNRE benchmark. The annual solar-atlas
reference was accessible via Esri's numerical raster. Direct India archive
download failed locally. Ward-level coverage and accuracy remain unmeasured.

Stopped before Phase 1. The next human decision is the ward choice after
candidate comparison. No account, measurement or download is required now.
