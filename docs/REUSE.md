# Phase 0A reuse review

Reviewed 2026-12-26. The project owner approved all six decisions. During the scan nothing was installed,
copied, modified or executed from these repositories. The review used GitHub
search, repository trees, manifests and selected source and test files at the
linked revisions. Upstream test presence is evidence of engineering practice,
not a SolarScan integration test. The PDF permits cited public libraries.

| Repository and reviewed commit | Licence and maintenance | Evidence, inputs and decision |
| --- | --- | --- |
| [pvlib/pvlib-python v0.16.2](https://github.com/pvlib/pvlib-python/tree/9d95b1e89999e0d311d7f735414331c74611d4e3) | BSD-3-Clause, December 2026 release, Python ≥3.11 | **Adopt the packaged library** for solar position and PV yield. Its solarposition module has numerical reference tests, including timezone cases. Supply ward coordinates, timestamped weather and explicit PV parameters. Use its Python solar-position implementation. Reimplementing those algorithms would duplicate tested numerical code. |
| [maplibre/maplibre-gl-js v6.23.1](https://github.com/maplibre/maplibre-gl-js/tree/4598385389ccba024dff049ff39e7925ae555e29) | BSD-3-Clause with additional bundled notices in LICENSE.txt, December 2026 release | **Adopt the packaged renderer** for the static map in Phase 6. Typed GeoJSON source, unit and integration suites. Feed it geographic GeoJSON exported after metric analysis. It can draw Hyderabad polygons in the browser without a basemap service. Retain the full distribution notices. |
| [gboeing/osmnx](https://github.com/gboeing/osmnx/tree/45979f6fbab5c694b65a8d3bbffbd5978c2dc9aa) | MIT, December 2026 activity | **Reject as a required footprint dependency.** Its GeoPandas features module handles Overpass and polygon assembly, with a separate test suite. It assumes OSM coverage and tags, which have not been verified for the chosen ward. It adds no reader needed for local Google or Microsoft polygons. The reviewed revision also requires Python ≥3.12. |
| [ni1o1/pybdshadow 0.3.5](https://github.com/ni1o1/pybdshadow/tree/afcc53ca5f33b488e65997bf565fe4a97b405541) | BSD-3-Clause, January 2024 release, repository activity March 2025 | **Reject.** Implements rooftop shadow geometry and includes GeoPandas analysis tests. Requires building polygons, heights and timestamps. Its sunlight routine calls suncalc internally, and the manifest includes keplergl and transbigdata. Adapting that path to pvlib, metric geometry and explicit missing-height flags offers little advantage over using our existing geometry stack. |
| [NatLabRockies/pysam v7.1.1](https://github.com/NatLabRockies/pysam/tree/38c3fb16fa355069f64f080b1a160b5b3b08d2e8) | BSD-3-Clause, April 2026 release, repository activity December 2026 | **Reject for payback.** Modular Python wrappers over SAM's native simulation and financial models, with tests and package CI. Rate schedules, loads, incentives and export rules still need local inputs. A small bill-before/bill-after function can be checked directly against TGSPDCL slab boundaries without adding a second simulation engine. |
| [AKASH2907/project_sunroof_india](https://github.com/AKASH2907/project_sunroof_india/tree/0c6426b9c06aa784cfee2860d3a9965c36d9222e) | Apache-2.0, last push May 2023 | **Reject.** India-focused OpenCV rooftop extraction scripts and example test cases. The documented Google Maps pixel workflow conflicts with our imagery rule. Example images do not establish ward-level accuracy or substitute for hand measurements. |

Approval covers the two named packages at the reviewed pins. No
upstream source edits are proposed. Track installed versions and notices at
integration. Test Hyderabad solar times and weather inputs in the modelling
phases, and generated building GeoJSON and phone-width interaction in Phase 6.
Source verification, ward coverage and field validation remain separate checks.

Phase 0 installed the unmodified pvlib 0.16.2 wheel from PyPI. The wheel and
its dependency hashes are pinned in uv.lock. Its LICENSE and AUTHORS.md remain
in the installed distribution. The setup test exercises its solar-position API.
MapLibre integration and distribution notices are scheduled for Phase 6.

Phase 6 integrated the approved MapLibre GL JS 6.23.1 distribution at the
reviewed commit above. The npm archive had SHA-1
`55a13d00794d0ebd8bd331cc7017500427769677` and its registry gitHead
matched the approved revision. The browser module, shared module, worker,
stylesheet and full LICENSE.txt are stored unmodified under
`web/vendor/maplibre/`. SolarScan supplies its own map style and controls.
[Published package](https://registry.npmjs.org/maplibre-gl/6.23.1)
