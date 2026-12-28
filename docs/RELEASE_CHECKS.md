# Release verification · 2026-12-28

Selected actual output from Windows. Baseline 0c345cd from a local clone included three previously unpushed explorer commits. The full cold upstream download timed out on Microsoft. A second clean clone with cached checksummed Microsoft and boundary files and POWER responses completed with the Google tile online.

~~~text
> uv run --locked pytest -q
45 passed in 36.25s
> python -u src/solarscan/rebuild.py
Specific yield 1334.57, Atlas 1588, difference -253.43 kWh/kWp/year (-15.96%)
Buildings 1967, scenario rows 7868, ranked 0
time 96.392598 bytes 261218304
~~~

Fresh GitHub clone at 8496295, using locked CPython 3.13.17. The clean environment build clock below is internal to the CLI. A separate worker profile includes interpreter launch. The corrected wrapper follows the Windows venv child and uses peak working set, excluding the launcher.

~~~text
> uv run --locked solarscan
"retained": 1967,
"external_casters": 718
Specific yield 1452.00, Atlas 1588, difference -136.00 kWh/kWp/year (-8.56%)
Buildings 1967, positive heights 1815, defaulted 152, sun positions 12
Buildings 1967, scenario rows 7868, ranked 7680
Buildings 1967, bilingual recommendations 7868
Buildings 1967, scenarios 4, exported rows 7868
{"stage": "complete", "elapsed_s": 18.93}
> uv run --locked python scripts/profile_run.py --config config/somajiguda.toml
Specific yield 1451.97, Atlas 1587, difference -135.03 kWh/kWp/year (-8.51%)
Buildings 1651, positive heights 1497, defaulted 154, sun positions 12
Buildings 1651, scenario rows 6604, ranked 6384
Wall 23.86 s, peak 238.71 MiB
> uv run --locked python scripts/profile_run.py
Wall 33.30 s, peak 247.93 MiB
> uv run --locked pytest -q --cov=solarscan --cov-fail-under=80
Required test coverage of 80% reached. Total coverage: 82.33%
51 passed in 27.06s
~~~

The 12 sun positions in the log are the map snapshots. The annual calculation integrates all configured hours. The real-data benchmark used the same model inputs.

~~~text
> uv run --locked solarscan --benchmark
{"bearings": 72, "seconds": 1.1349626000155695, "external": 718, "external_defaults": 99, "median_m": 10.5, "snapshot_seconds": 14.053962700010743, "reference_seconds": 1.4986933000036515, "reference_bearings": 144, "mae_pp": 0.012503256643016106, "snapshots_mae_pp": 2.30156178899698, "no_shade_mae_pp": 1.6699344776535971}
~~~

The subsequent low-data interface at 4dd6129 passed [GitHub Actions](https://github.com/chityalasrakshin/solarscan/actions/runs/52336946828). The site build uses only public inputs. A HEAD request to the local key path on Pages returned 404. Desktop and mobile widths here are headless Edge viewports on a laptop. Initial bytes are the sum of decoded resource sizes reported in the page context, excluding resources issued separately by workers. This is not a physical handset timing test.

~~~text
> uv run ruff check src scripts tests
All checks passed!
> uv run ruff format --check src scripts tests
23 files already formatted
> uv run mypy src
Success: no issues found in 11 source files
> uv run --locked python scripts/browser.py https://chityalasrakshin.github.io/solarscan/
1440 65.25MWp initial bytes 4505220
390 65.25MWp initial bytes 4505220
Browser checks passed https://chityalasrakshin.github.io/solarscan/
~~~

## Final clean checkout

After adding external height flags and more configuration tests, b5f2f7f was rebuilt in a new checkout. The same 72 and 144 bearing comparison yielded the same per-roof error metrics. Runtime varies between trials.

~~~text
> uv run --locked pytest -q --cov=solarscan --cov-fail-under=80
Required test coverage of 80% reached. Total coverage: 83.20%
57 passed in 29.86s
> uv run --locked solarscan --benchmark
Buildings 1967, scenario rows 7868, ranked 7680
Buildings 1967, bilingual recommendations 7868
Buildings 1967, scenarios 4, exported rows 7868
{"stage": "complete", "elapsed_s": 20.381}
~~~
