# Hyderabad configuration evidence

Baseline access on 2026-12-26. Release review on 2026-12-28. See [METHODS](METHODS.md) for the reviewed sources and decisions. Machine-readable inputs are in
[hyderabad.toml](../config/hyderabad.toml). Currency is INR.

| Config section | Value and intended use | Primary evidence |
| --- | --- | --- |
| geography | EPSG:32644, WGS 84 / UTM zone 44N, metres. Project geometry before measuring area or distance. | [CRS definition](https://epsg.io/32644) |
| residential_cfa | Eligible individual residential systems in Telangana receive 30,000 per kWp through 2 kWp and 18,000 per additional kWp through 3 kWp, up to 78,000. Prorate fractional DC module capacity. Commercial and unknown use receive zero. Common facilities under the RWA scheme have separate eligibility. | [MNRE residential CFA guidelines, clauses (g)–(k) and worked examples](https://mnre.gov.in/static/uploads/2025/07/fa89c9df8a171d9bfb30e3c7124fd12e.pdf) |
| benchmark_cost | MNRE benchmark effective 2024-02-13, 50,000 per kW through 2 kW, then 45,000 per additional kW. Use as a labelled residential reference-cost scenario. A vendor quote, actual installation cost and the cost of extras are unknown for an individual roof. | [MNRE benchmark, clause (g)](https://mnre.gov.in/static/uploads/2025/07/fa89c9df8a171d9bfb30e3c7124fd12e.pdf#page=6) |
| grid | 0.675 kg CO₂/kWh, numerically equivalent to t/MWh. Estimated operational grid emissions displaced using the FY 2025–26 national average including renewables and cross-border transfers. | [CEA v22, Table 4 and Appendix C Table B](https://cea.nic.in/api/cdm-report-version/view-pdf/en/82) |
| domestic_tariff | FY 2026–27, effective 1 April 2026 through 31 March 2027. Select LT-I(A), B(i) or B(ii) from the monthly total, then apply that category's incremental rates. The config transcribes all domestic energy slabs, the two fixed-charge rates per kW per month and the seven monthly customer charges. | [TGERC Appendix A, printed pp. 289, 294](https://tgerc.telangana.gov.in/file_upload/uploads/Tariff%20Orders/Tariff%20Schedule/Tariff%20Schedule%202026-27.pdf) |
| net_metering | Credit exports against imports in the billing period. Pay 2.57/kWh only on the remaining surplus. The proceeding applies until superseded. For a net-importing domestic customer, select the slab using net consumption per Directive 22. Keep fixed and applicable minimum charges. | [Regulation 1 of 2025, §8.1.3](https://tgnpdcl.com/Utilites/Final%20Solar%20Roof%20top%20Regulation%201%20of%202025%2015112025.pdf#page=17), [settlement proceeding §4](https://www.tgerc.telangana.gov.in/file_upload/uploads/Regulations/Final/tserc/2025/Proceeding%20Solar.pdf#page=3), [retail order §3.30.4 and Appendix B](https://tgsouthernpower.org/api/tariff/orders/68/document) |

For Phase 4, compare bills in the same billing period and account for eligibility
for Gruha Jyothi separately from rooftop CFA. A footprint cannot establish the
account holder's eligibility, sanctioned load, tariff class or consumption.
Use explicit scenarios. Duty and fuel adjustments are separate from the base
tariff under §4.1.2. Verify the applicable billing period and those charges
when building the payback engine. [TGERC orders](https://tgerc.telangana.gov.in/currentyearorders.php)

The access checks used one Hyderabad point and one day of weather. They supply
no annual yield, roof obstruction factor, household load or validation result.

## Footprint cleaning choices

The ward configuration pins the two source files by SHA-256 and identifies
Microsoft quadkey 123301331. Source links, dates and boundary provenance
are in the [source register](SOURCES.md). Accessed 2026-12-26.

The 1 m² minimum clipped area and 0.90 intersection-over-union duplicate
threshold are project cleaning choices. The latter keeps the larger clipped
polygon, breaking area ties by source ID. Smaller overlaps survive. The
cutoff can remove genuine narrow ward-edge pieces. Neither threshold was
fitted to field data. Both apply after geometry repair in EPSG:32644.
The operation definitions follow the [Shapely set operations](https://shapely.readthedocs.io/en/stable/set_operations.html).

## Roof exposure and field sample

Accessed 2026-12-26. The 0.75 m inward strip is a modelling choice using
the published access-path width as a proxy around every edge and courtyard.
Actual access layouts vary. [Grid-connected rooftop technical requirements](https://www.bsesdelhi.com/documents/55701/92597/Technical_Requirements_for_Grid_Connected_RTSPV_Systems_R0.pdf/beebf798-ca5f-3952-5812-313556eb65e6?t=1510321384917#page=19)

Height and shade settings updated 2026-12-28. The 3 × 3 height and shade grids use cell centres within each bounding rectangle that fall inside the footprint and inset respectively. Narrow remnants fall back to an interior point. Use the median positive height where presence ≥ 0.5, a project screen on an uncalibrated score. Flag missing values and substitute the positive ward median. [Google product guidance](https://sites.research.google/gr/open-buildings/temporal/) and [band definitions](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_Research_open-buildings-temporal_v1).

The 120 m buffer and ray cutoff are computational choices. Longer low-sun paths and the exterior portions of clipped buildings may be missed. Include external casters in geometry, exclude them from totals. Use 72 grid bearings (5 degrees), checked against 144. Direct POA obscured divided by total POA supplies the equivalent loss. The four configured dates at 09, 12 and 15 IST remain inspection snapshots with exact prism sweeps. [Annual shadow method context](https://www.mdpi.com/2624-6511/3/3/45) and [pvlib position](https://pvlib-python.readthedocs.io/en/stable/reference/generated/pvlib.solarposition.get_solarposition.html). These numerical settings are project decisions, not requirements in the sources.

Provisional equivalent losses are 0.15, 0.205 and 0.311. See [RID §4.3](https://www.mdpi.com/2072-4292/14/10/2299), accessed 2026-12-28, and [transfer limits](METHODS.md). Apply the central loss to remaining solar-equivalent area. Calibration replaces all three values.

Project sampling choices are four equal-count footprint-size groups, six
buildings per group per set, and seed 23. Exclude collapsed insets and
buildings within one setback of the boundary from field selection. Estimate
the obstruction fraction from the mean of the calibration roofs' blocked
shares. Apply it to the mean unshaded inset, assuming obstructions occupy
the same share of sunlit and shaded areas. Use provisional values until the full calibration set arrives.
[Stratified group sampling](https://pandas.pydata.org/docs/reference/api/pandas.core.groupby.DataFrameGroupBy.sample.html)

## Phase 3 generation assumptions

Accessed 2026-12-26. The generation point (17.44061 N, 78.44851 E) is the
rounded representative point of the Phase 1 ward. The project selected the
three complete calendar years 2022 through 2024 for weather variation. Use
hourly UTC GHI, DNI and DHI in Wh/m2 as interval-mean W/m2 over each hour,
air temperature in Celsius and 10 m wind in m/s. Evaluate solar position at
the midpoint. All buildings share this regional weather series.
[NASA POWER hourly API](https://power.larc.nasa.gov/docs/services/api/temporal/hourly/)

Assume fixed south-facing panels (180 degrees) at latitude tilt and isotropic
sky diffuse irradiance. Use the pvlib Faiman defaults for module temperature
as a cell-temperature proxy, using the available wind speed without a mounting
height correction. Actual tilt, ventilation and module characteristics are unknown.
[pvlib transposition](https://pvlib-python.readthedocs.io/en/stable/reference/generated/pvlib.irradiance.get_total_irradiance.html)
and [Faiman model](https://pvlib-python.readthedocs.io/en/stable/reference/generated/pvlib.temperature.faiman.html)

Model a 1 kWp DC array with a standard-module temperature coefficient of
-0.0047 per degree C, DC/AC ratio 1.2 and nominal inverter efficiency 0.96.
The model applies the pvlib PVWatts default component losses with additional
shading loss configured at zero because the roof area already includes shading.
Roof shading enters
capacity through the Phase 2 usable area. Divide by 10 square metres per kWp.
[NREL PVWatts technical reference](https://docs.nlr.gov/docs/fy14osti/62641.pdf),
[PVWatts parameters](https://developer.nrel.gov/docs/solar/pvwatts/v6/),
[MNRE rooftop FAQ, section 1.3](https://api.solarrooftop.gov.in/pdf/faq_new.pdf#page=3)

Low and high combine minimum and maximum annual specific yields with the largest and smallest configured obstacle losses. Expected combines arithmetic means of annual yield with the central loss. After calibration, only weather varies. Multiply AC by the CEA factor. The provisional range omits geometric and model uncertainty.

The independent reference is 1588 kWh/kWp/year at the configured point.
The source register gives the pixel lookup. The Atlas uses its own multi-year
resource data and system model. Its hosted layer covers years through 2024.
The comparison measures model disagreement under different weather periods
and system assumptions. [Atlas methodology](https://globalsolaratlas.info/support/methodology)

## Phase 4 payback scenarios

Sources checked 2026-12-26. The project uses illustrative monthly domestic
loads of 100, 250 and 400 kWh with target sizes of 1, 2 and 3 kWp. A 1 kWp
minimum represents the smallest system considered in this comparison. The
3 kW contracted load is held constant across bills and permits all three
target sizes. These choices describe a single hypothetical household account
per scenario. Consumption, account type and sanctioned load require field
confirmation. [PIB residential sizing guidance](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2012168)

Each month uses the mean modelled AC yield for that local calendar month
over the Phase 3 weather years. Monthly load minus generation determines
net import or surplus. Apply the LT-I schedule to net imports, retaining
fixed and customer charges at zero units. Only the remaining surplus earns
the configured settlement rate. The low-load sensitivity includes an
already eligible Gruha Jyothi household whose pre- and post-solar base bills
are both zero. That case can earn only surplus revenue. Other cases assume
no Gruha Jyothi benefit. The base tariff excludes electricity duty and
separate fuel adjustments under section 4.1.2. The simple-payback model
holds this tariff and the benchmark cost basis constant and excludes
financing, maintenance, panel degradation and future rate changes.
[TGERC retail order, sections 3.30, 4.1 and 4.2](https://tgsouthernpower.org/api/tariff/orders/68/document)
and [Telangana Gruha Jyothi](https://mulugu.telangana.gov.in/scheme/gruha-jyothi/).

All current footprints have unknown use. Domestic bill comparisons for these
roofs are conditional on domestic service. Assign zero CFA unless residential
use and individual CFA eligibility are both confirmed. Known non-domestic
uses require a separate tariff. Use the provisional central estimate before calibration. The separate if_eligible columns describe a hypothetical approved account and do not affect ranks. Rank expected-capacity simple paybacks within each
load scenario, shortest first, sharing ranks across ties.

## Phase 4 audit evidence, 2026-12-26

The ward label identifies the historical GHMC 150-ward scheme in the 2018
DataMeet snapshot. The preview, ward and building layers, cleaning and yield
reports, and payback export carry this vintage. The reserve draw uses the
existing field seed and size strata after removing all primary assignments.
[Boundary provenance](SOURCES.md#historical-ward-identity) and [survey protocol](FIELDWORK.md).

For the configured 3 kW account, these hand-calculated monthly base bills
include energy, fixed and customer charges. Each pair shows the last whole
kWh of a band and the first of the next band.

| Billed kWh | Total INR | Billed kWh | Total INR |
| ---: | ---: | ---: | ---: |
| 50 | 167.50 | 51 | 200.60 |
| 100 | 352.50 | 101 | 464.80 |
| 200 | 940.00 | 201 | 1,157.70 |
| 300 | 1,920.00 | 301 | 1,949.00 |
| 400 | 2,840.00 | 401 | 2,869.50 |
| 800 | 6,660.00 | 801 | 6,810.00 |

At zero net import the ordinary domestic scenario retains INR 30 fixed and
INR 40 customer charges. At 801 kWh the fixed charge is 3 × 50 = INR 150.
At 201 kWh the energy charge is 200 × 5.10 + 1 × 7.70 = INR 1,027.70.
The remaining monthly surplus earns INR 2.57/kWh. With 200 kWh load and
300 kWh generation each month, the ordinary scenario saves INR 870 and earns
INR 257 per month. For an eligible 3 kWp installation this gives
(145,000 − 78,000) / (12 × 1,127) = 4.95 years. Eligible CFA at 1, 2,
2.5, 3 and 5 kWp is INR 30,000, 60,000, 69,000, 78,000 and 78,000.
[TGERC retail order, §4.2.4, customer charges and Directive 22](https://tgsouthernpower.org/api/tariff/orders/68/document),
[TGERC settlement proceeding](https://www.tgerc.telangana.gov.in/file_upload/uploads/Regulations/Final/tserc/2025/Proceeding%20Solar.pdf)
and [MNRE residential CFA schedule](https://mnre.gov.in/static/uploads/2025/07/fa89c9df8a171d9bfb30e3c7124fd12e.pdf#page=6).

### Historical baseline before the closure correction

For the same Ameerpet point, the three-year mean annual POWER horizontal
irradiation is 1,831.52 kWh/m². The production transposition gives
1,717.45 kWh/m² on the configured panel plane. For 1 kWp, temperature-adjusted
DC is 1,574.27 kWh, DC after system losses is 1,394.52 kWh and inverter AC is
1,334.57 kWh. The generation rebuild records these stages by year. The sum
of the twelve mean monthly AC yields agrees with the annual mean.

One identifiable contributor is disagreement among the input irradiance
components. Summing DHI + DNI × max(0, cos(apparent zenith)) at the model's
hourly midpoints gives 163.43, 152.25 and 162.79 kWh/m² less than reported
horizontal irradiation in 2022, 2023 and 2024, respectively. As a sensitivity
check, recomputing diffuse as max(0, GHI − horizontal direct) with the same
weather and equipment gives 1,460.55, 1,481.13 and 1,414.52 kWh/kWp.
The resulting mean of 1,452.06 still falls below the Atlas value of 1,588.
That baseline is superseded. The release uses closure and limits direct horizontal energy to GHI. See RESULTS. Roof area, subsidy and
survey measurements do not enter this per-kWp calculation.

The Atlas raster represents a long-term, optimum-tilt system using Solargis
resource data. SolarScan uses three POWER years, latitude tilt and PVWatts.
The sensitivity identifies dependence on the irradiance inputs. Attributing
the full discrepancy would require comparable weather and system assumptions
or metered generation. No Atlas-based correction was fitted.
[Atlas technical report, Tables 3.4–3.5](https://documents1.worldbank.org/curated/en/529431592893043403/pdf/Global-Solar-Atlas-2-0-Technical-Report.pdf#page=30)
and [weather and pixel provenance](SOURCES.md#phase-3-yield-inputs).

## Phase 7 validation and Somajiguda configuration (2026-12-26)

The minimum of 20 independent hand-measured roofs follows the
[original project brief](original_problem_statement.pdf). Score gross
horizontal roof area against the cleaned footprint area in EPSG:32644.
See the [field protocol](FIELDWORK.md) for exclusions and reserve assignments.

The second configuration selects Ward 97 Somajiguda from the same
[DataMeet boundary snapshot](https://raw.githubusercontent.com/datameet/Municipal_Spatial_Data/361039ef71dfab9b99f052eaee7f69ffaf58fb00/Hyderabad/ghmc-wards.geojson).
Its interior representative point rounded to five decimals is 17.42922 N,
78.45650 E. The [Global Solar Atlas PVOUT block hosted by Esri](https://tiledimageservices.arcgis.com/P3ePLMYs2RVChkJx/arcgis/rest/services/GSA_PVOUT/ImageServer/tile/6/22/121?sliceId=0)
gave 1587 kWh/kWp/year at within-tile column 38, row 76, using the grid
documented in [SOURCES.md](SOURCES.md). Other inputs use the Hyderabad
assumptions above.

## Map display (2026-12-26)

The [OpenStreetMap context extract](SOURCES.md#explorer-basemap-and-typography-2026-12-26)
covers the two configured historical wards. Outside that viewport the
street and name layers have limited coverage. Surrounding Microsoft footprints now use the configured buffer.
Solar shading uses the existing dates, times and heights from the roof
model. The viewer divides shaded area by inset area, treating empty insets
as unavailable. The annual layer shows the direct loss as a share of total incident irradiation. The
specific-yield chart shows monthly means from the configured POWER years.
Capacity, generation and payback colours use the five empirical quartile
breakpoints including minimum and maximum, merging repeated values. Shade
uses a fixed percentage scale. Cyan identifies the selected building.
