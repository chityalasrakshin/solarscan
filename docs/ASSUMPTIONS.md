# Hyderabad configuration evidence

All sources accessed 2026-12-26. Machine-readable inputs are in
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

Sample Google building_height at one interior point per footprint. Replace
missing or nonpositive pixels with the median of positive ward samples and
flag them. Roofs are horizontal prisms on level ground. Model only the
Phase 1 footprint inventory. The edge flag covers receivers within the
longest modelled shadow distance of the ward boundary. Taller external
buildings, trees, roof equipment and sloping terrain can alter exposure.
[Google Research height product](https://sites.research.google/gr/open-buildings/temporal/)

The configured 2023 March, June, September and December dates and 09:00,
12:00 and 15:00 local times sample seasonal and daily geometry. Use pvlib
at a ward interior point and correct azimuth for grid convergence. Take the
equal-weight mean of the unioned shadow area on each inset. This geometric
exposure proxy has no cloud or irradiance weighting. [pvlib solar position](https://pvlib-python.readthedocs.io/en/stable/reference/generated/pvlib.solarposition.get_solarposition.html)

Project sampling choices are four equal-count footprint-size groups, six
buildings per group per set, and seed 23. Exclude collapsed insets and
buildings within one setback of the boundary from field selection. Estimate
the obstruction fraction from the mean of the calibration roofs' blocked
shares. Apply it to the mean unshaded inset, assuming obstructions occupy
the same share of sunlit and shaded areas. Until labels arrive, report the
unshaded inset and flag positive areas pending calibration.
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
[NREL PVWatts technical reference](https://docs.nrel.gov/docs/fy14osti/62641.pdf),
[PVWatts parameters](https://developer.nrel.gov/docs/solar/pvwatts/v6/),
[MNRE rooftop FAQ, section 1.3](https://api.solarrooftop.gov.in/pdf/faq_new.pdf#page=3)

Low, expected and high use the minimum, arithmetic mean and maximum annual
specific yields in the configured years. These scenarios capture sampled
weather variation. Until obstruction labels arrive, the low bound assumes
all remaining area is blocked, the high bound assumes none is blocked, and
the expected value is missing. After calibration all three use the estimated
usable area. These bounds omit model and footprint error. Multiply each
annual AC estimate by the configured CEA grid factor for avoided operational CO2.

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
uses require a separate tariff. For roofs awaiting calibration, the output
shows the payback conditional on the unobstructed capacity ceiling and flags
the sizing basis. A ceiling-based payback is neither a measured value nor a
bound on payback years. Rank expected-capacity simple paybacks within each
load scenario, shortest first, sharing ranks across ties.
