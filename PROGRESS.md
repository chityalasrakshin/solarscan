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

## Phase 1 complete

On 2026-12-26 all three candidate polygons in the
historical snapshot passed geometry validity checks. Areas use EPSG:32644.
Counts include every raw Microsoft feature intersecting each ward before
clipping or deduplication. Footprint completeness and height accuracy remain
unmeasured. [Source tiles and licences](docs/SOURCES.md)

| Historical ward | Area (km²) | Intersecting footprints | Positive Google height at sampled roofs |
| --- | ---: | ---: | ---: |
| 98 Ameerpet | 2.47 | 1,972 | 19/20 |
| 97 Somajiguda | 2.22 | 1,657 | 18/20 |
| 91 Khairatabad | 8.61 | 2,419 | 16/20 |

Within each ward, 20 fully contained footprints were sampled in source order
with pandas sample(random_state=0). Each query read the Google 2023 height
band at the projected footprint's representative point. This sample checks
data availability only. All intersecting Microsoft features lacked positive
heights in the footprint file itself.

Ameerpet offers a compact field area and access by two metro corridors.
Somajiguda has the smallest area to cover. Khairatabad has a local metro
station and the largest area of the three. Roof access depends on local contacts.
[Metro interchange](https://www.ltmetro.com/wp-content/uploads/2018/06/HyderabadMetroRail-MetroStations.pdf)
and [Khairtabad station](https://ltmetro.com/stations/khairtabad/).

Setup regression check ran with uv run --locked pytest -q (2 passed in 2.70s).
The user delegated ward selection. Ameerpet was selected for field access
and sampled height availability. GHMC confirms its historical ward number.
The rebuild command and offline preview are documented in README.md.

Real-data cleaning output on 2026-12-26:

```text
bbox_candidates       4393
invalid_repaired         0
empty_after_repair       0
outside_or_touching   2421
clipped                 54
slivers_removed          5
duplicates_removed       0
retained              1967
```

Clipped counts features modified at the boundary and is not a removal count.
The headless Edge check rendered one ward and 1,967 footprints as 1,971
polygon paths, including multipart footprints. Exported geometries were valid
and building IDs unique. The source inventory can omit buildings or merge
adjacent roofs. Its completeness has not been measured.

```text
> uv run --locked pytest -q
3 passed in 2.03s
```

Stopped after Phase 1 acceptance. Phase 2 covers usable area and shading.

## Phase 2 complete

Real-data acceptance on the historical Ameerpet inventory, 2026-12-26:

~~~text
> uv run --locked python src/solarscan/roofs.py
Buildings 1967, positive heights 1856, defaulted 111, sun positions 12
usable_status
needs_calibration    1966
zero_area               1

> uv run --locked pytest -q
......                                                                   [100%]
6 passed in 2.25s
~~~

Verified matching unique inventory IDs, shaded areas within inset areas,
usable-area flags, and two disjoint, unfilled samples of 24 buildings, six
per size group. Positive-area estimates await human calibration. Field
instructions are in docs/FIELDWORK.md. The 111 defaulted heights use the
positive ward median. Discrete geometric exposure omits external neighbours
and provides no annual energy estimate. Stopped after Phase 2.

## Phase 3 complete

Real-data acceptance for Ameerpet on 2026-12-26 used 26,304 NASA POWER hours
and the Global Solar Atlas annual PVOUT pixel at the same ward interior point.

~~~text
> uv run --locked python src/solarscan/generation.py
Specific yield 1334.57, Atlas 1588, difference -253.43 kWh/kWp/year (-15.96%)
Buildings 1967, awaiting calibration 1966

> uv run --locked pytest -q
7 passed in 2.10s
~~~

Yearly specific yields were 1340.74 (2022), 1368.59 (2023) and 1294.38
(2024) kWh/kWp. The comparison is against a modelled long-term reference.
The inventory retains all 1,967 IDs. One roof has zero usable area. On the
remaining roofs expected kWp, annual kWh and avoided kg CO2 await the 24
assigned obstruction-calibration measurements. Scenario bounds are available.
Rebuild instructions are in README.md. Stopped after Phase 3.

## Phase 4 complete

The Ameerpet run on 2026-12-26 compared four domestic-account scenarios.
Each uses monthly net settlement with the FY 2026-27 base tariff. The inventory
has no confirmed residential CFA eligibility, so every row has zero subsidy.
The four scenarios share the same 54 roofs below the 1 kWp project minimum.
The remaining 1,913 roofs have conditional estimates using the unobstructed
capacity ceiling. Expected-capacity rankings await field calibration.

~~~text
> uv run --locked python src/solarscan/payback.py
status         ceiling_only  unsuitable
scenario
high                   1913          54
low                    1913          54
low_zero_bill          1913          54
medium                 1913          54
Buildings 1967, scenario rows 7868, ranked 0

> uv run --locked pytest -q
27 passed in 2.66s
~~~

Verified unique building/scenario pairs in the written CSV. Tests cover both
sides of each domestic slab transition, fractional CFA, and hand-calculated
paybacks at 1, 2, 3 and 5 kWp. [Rebuild instructions](README.md) and
[financial assumptions](docs/ASSUMPTIONS.md). Stopped after Phase 4.

## Phase 4 audit complete

On 2026-12-26 the FY 2026–27 domestic energy, fixed and customer schedules,
Directive 22 on net consumption, the monthly surplus proceeding, and the
individual residential CFA guidelines matched the configured financial rates.
Hand calculations cover zero and both sides of all six slab boundaries,
and 1, 2, 2.5, 3 and 5 kWp. Tests also check retained charges at net zero,
monthly surplus, annualization, zero-bill sensitivity, ties and exclusion
of unrankable rows. [Calculation evidence and official sources](docs/ASSUMPTIONS.md#phase-4-audit-evidence-2026-12-26).

Fixed handling of missing account evidence. The export labels the domestic
tariff assumption. Known non-domestic and unknown-use accounts receive zero
residential CFA. All four real-data scenarios have the configured load,
target size and zero-bill flag, with unique inventory joins. Uncalibrated
positive areas, expected capacity, expected energy and expected emissions
remain blank. All numeric paybacks in this rebuild use the modelled ceiling.

Rebuilt from the repository root in README order using the cached pinned
footprints and POWER responses and the online Google height tile. Selected
output lines from the commands follow.

~~~text
> uv sync --locked
Resolved 35 packages in 3ms
Checked 28 packages in 5ms
> uv run --locked python src/solarscan/footprints.py
"retained": 1967
> uv run --locked python src/solarscan/roofs.py
Buildings 1967, positive heights 1856, defaulted 111, sun positions 12
needs_calibration    1966
zero_area               1
> uv run --locked python src/solarscan/generation.py
Specific yield 1334.57, Atlas 1588, difference -253.43 kWh/kWp/year (-15.96%)
Buildings 1967, awaiting calibration 1966
> uv run --locked python src/solarscan/payback.py
status         ceiling_only  unsuitable
scenario
high                   1913          54
low                    1913          54
low_zero_bill          1913          54
medium                 1913          54
Buildings 1967, scenario rows 7868, ranked 0
> uv run --locked pytest -q
33 passed in 2.53s
~~~

Verified historical boundary labels in the preview and exported layers,
48 distinct same-stratum reserve assignments and blank primary templates.
Human fieldwork requires 24 calibration roofs and a separate 24 validation
roofs. Record inaccessible roofs and use their assigned reserves as described
in the [field guide](docs/FIELDWORK.md). Actual household bills, CFA eligibility,
installation costs, metered yield and roof accuracy remain unverified.
The [yield investigation](docs/ASSUMPTIONS.md#investigating-the-atlas-yield-gap)
quantifies conversion losses and sensitivity to the weather inputs. The full
Atlas difference remains unattributed. Stopped before Phase 5.

## Phase 5 complete

Real-data acceptance for Ameerpet on 2026-12-26:

~~~text
> uv run --locked python src/solarscan/recommender.py
Buildings 1967, bilingual recommendations 7868
> uv run --locked pytest -q
43 passed in 2.82s
~~~

The written recommendations matched every building and scenario key in the
payback CSV. Every row contained English and Telugu. Tests extract every
displayed number in each language and compare it with the corresponding
payback input at display precision across all five statuses.

In each scenario 1,913 roofs have conditional estimates pending obstruction
calibration and 54 fall below the minimum system size. Household consumption
is scenario-based. Homeowner comprehension has yet to be field-tested.
Stopped after Phase 5.

## Phase 6 complete

The static MapLibre explorer serves the historical Ameerpet ward locally.
It includes footprint selection, ID search, scenario-specific payback
colours, bilingual homeowner details, ranked roofs and full-ward downloads.
[Local launch instructions](README.md#explore-the-ward)

Real-data acceptance on 2026-12-26:

~~~text
> uv run --locked python src/solarscan/webmap.py
Buildings 1967, scenarios 4, exported rows 7868
Technical potential totals {'capacity_kwp': None, 'annual_kwh_expected': None, 'avoided_kg_co2_expected': None, 'capacity_ceiling_kwp': 80625.00323223864, 'annual_kwh_high': 110342524.90291917, 'avoided_kg_co2_high': 74481204.30947044}
> uv run --locked pytest -q
44 passed in 3.31s
~~~

Checked the written CSV and GeoJSON for each scenario against the generation
inventory. All 1,967 IDs and geometries matched, and the ward totals equalled
the per-roof sums. Expected totals await field calibration. In each scenario
1,913 roofs have conditional paybacks and none qualify for ranking.

Headless Edge verified the 390 px layout without horizontal overflow, a
touch selection of ms-123301331-17243, ID search, Telugu text, scenario
switching and both downloads. Physical-device usability and household
comprehension remain unmeasured. Stopped after Phase 6.

## Phase 7 in progress — field measurements pending

On 2026-12-26 both clean checkouts rebuilt successfully with the same
scripts and different ward configurations. Verified CSV and GeoJSON
exports, billing scenario coverage and sums. See [results](docs/RESULTS.md)
for timing, memory, yield comparisons and the scope review.

Selected output from the locked environments:

~~~text
> uv run --locked pytest -q
45 passed in 3.09s
> .venv/Scripts/python.exe -u src/solarscan/rebuild.py --config config/hyderabad.toml
Buildings 1967, positive heights 1856, defaulted 111, sun positions 12
Specific yield 1334.57, Atlas 1588, difference -253.43 kWh/kWp/year (-15.96%)
Buildings 1967, scenarios 4, exported rows 7868
> .venv/Scripts/python.exe -u src/solarscan/rebuild.py --config config/somajiguda.toml
Buildings 1651, positive heights 1528, defaulted 123, sun positions 12
Specific yield 1334.58, Atlas 1587, difference -252.42 kWh/kWp/year (-15.91%)
Buildings 1651, scenarios 4, exported rows 6604
> uv run --locked python src/solarscan/validation.py data/validation/hand_measurements_template.csv
ValueError: 0 measured roofs available, 20 required
~~~

To finish, collect at least 20 independent Ameerpet gross roof areas
and the separate 24 calibration pairs following [FIELDWORK.md](docs/FIELDWORK.md).
Rebuild with both completed copies using the [documented command](README.md#rebuild-and-validate-a-ward).
Check calibrated exports and rankings, record MAE, MAPE, signed bias and
survey substitutions, then reassess acceptance.

## Explorer redesign — 2026-12-26

Rebuilt the Ameerpet explorer with 3D footprints, local street and place
layers, roof selection, scenario switching and time-specific shade. Selected
output from the rebuild and checks:

~~~text
> uv run --locked python -u src/solarscan/rebuild.py
Buildings 1967, positive heights 1856, defaulted 111, sun positions 12
Buildings 1967, scenario rows 7868, ranked 0
Buildings 1967, scenarios 4, exported rows 7868
> uv run --locked pytest -q
45 passed in 2.53s
~~~

Checked all 23,604 shade areas against inset bounds and the 1,967 means
against generation data. Headless Edge at 1440×900 and 390×844 exercised
map layers, date and hour, ID search, Telugu advice, scenario switching,
ranking state, CSV and GeoJSON downloads, camera reset and 3D toggle.
Touch emulation selected ms-123301331-342240. Physical phone performance
remains untested. The 3D view extrudes footprint outlines using modelled
heights. Phase 7 still awaits the independent field surveys.

## Optional satellite layer

On 2026-12-26, desktop and phone-width Edge tests with intercepted test
tiles verified invalid-key recovery, basemap switching, overlay opacity
and ID selection at zero opacity. Live MapTiler access and local imagery
alignment were subsequently checked with the supplied browser key.
The local satellite link loaded 119 JPEG responses with HTTP 200 during
the ward and roof inspection run. Checked 3D and overhead views for
ms-123301331-17243. Fine roof details blur at close zoom. Alignment
has only been inspected visually.

~~~text
> uv run --locked pytest -q
45 passed in 2.66s
~~~

## Submission extension · 2026-12-28

This section supersedes historical phase summaries. Phase 0A remains CLOSED.
[Public map](https://chityalasrakshin.github.io/solarscan/) and [low-data list](https://chityalasrakshin.github.io/solarscan/lite.html) deployed through Actions. No local imagery key is published. Reviewed the methods, reconciled the hourly radiation components, integrated annual shading with outside neighbours, and added RID-based provisional estimates and ranked exports. Historical wards 98 and 97 rebuilt from locked extracts. The first release clean clone passed 51 tests with 82.33% line coverage.

~~~text
> uv run --locked solarscan
Specific yield 1452.00, Atlas 1588, difference -136.00 kWh/kWp/year (-8.56%)
Buildings 1967, scenario rows 7868, ranked 7680
> uv run --locked python scripts/browser.py https://chityalasrakshin.github.io/solarscan/
1440 65.25MWp initial bytes 4505220
390 65.25MWp initial bytes 4505220
Browser checks passed https://chityalasrakshin.github.io/solarscan/
~~~

[Checks](docs/RELEASE_CHECKS.md) · [Results](docs/RESULTS.md) · [Judging](docs/JUDGING.md) · [Pitch script](docs/DEMO.md)

Phase 7 remains open. Supply the 24 calibration pairs and at least 20 independent validation areas in separate copies, then regenerate outputs and dated presentation materials. TeamName remains a placeholder. No competition submission was made.

Final release checks, 2026-12-28. Added financial guardrails and an audit CSV of exterior heights. The archive build used a new checkout with both survey templates unfilled. [Method note](docs/deliverables/F-Method.pdf) · [Pitch](docs/deliverables/G-Pitch.pptx). The narrated three-minute video is in the local submission ZIP.

~~~text
> uv run --locked pytest -q --cov=solarscan --cov-fail-under=80
Required test coverage of 80% reached. Total coverage: 83.20%
57 passed in 29.86s
~~~

Presentation revision, 2026-12-28. The [two-page note](docs/deliverables/F-Method.pdf) and [editable Word copy](docs/deliverables/F-Method.docx) trace roof 551904 from footprint to household payback. The [five-slide PowerPoint](docs/deliverables/G-Pitch.pptx) and [slide PDF](docs/deliverables/G-Pitch.pdf) use 3D renders from the projected study footprints and estimated heights. The rack is illustrative. The ward view exaggerates vertical scale by 3.2×. The estimates and pending field checks are unchanged.

~~~text
Word pages 2
5 slides exported from PowerPoint
Decoded QR https://chityalasrakshin.github.io/solarscan/
~~~

Demo revision, 2026-12-28. Recorded the [live map](https://chityalasrakshin.github.io/solarscan/) in Edge, including a search for 551904, camera rotation, December shade, Telugu advice, changes to usage and a real top-50 download. The [shot list](docs/DEMO.md) includes the synthetic English narration. The closing QR screen has no speech. The MP4 stays in the local submission folder and ZIP. Its optional [English captions](docs/deliverables/G-Demo.srt) are also available separately. The project estimates and pending measurements are unchanged.

~~~text
Duration: 00:03:00.00
1920x1080, 30 fps, H.264, 5400 decoded frames
AAC stereo 48000 Hz, -16.8 LUFS integrated, -1.5 dB true peak
Same caption text and times True 54
Decoded closing QR https://chityalasrakshin.github.io/solarscan/
~~~

The live and packaged medium-scenario shortlists agree on all 50 building IDs in order and all displayed paybacks. Unrounded paybacks differ by at most 2.39 × 10⁻¹⁰ years in these exports.
