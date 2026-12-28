# Source register

Access checks on 2026-12-26 used a Hyderabad probe point (17.38° N, 78.48° E).
Ward selection and coverage checks belong to Phase 1.

| Input | Access result and scope | Licence and attribution |
| --- | --- | --- |
| Ward boundaries | The pinned [DataMeet Hyderabad GeoJSON](https://raw.githubusercontent.com/datameet/Municipal_Spatial_Data/361039ef71dfab9b99f052eaee7f69ffaf58fb00/Hyderabad/ghmc-wards.geojson) has 145 features. It is a 2018 snapshot of the historical 150-ward scheme. The file contains OSM relations. Check the selected polygon against its delimitation record before use. The file count does not establish all wards are present. [Ward directory and provenance](https://github.com/datameet/Municipal_Spatial_Data/blob/361039ef71dfab9b99f052eaee7f69ffaf58fb00/Hyderabad/Readme.md) | DataMeet declares [CC BY 4.0 by default](https://github.com/datameet/Municipal_Spatial_Data/blob/master/Readme.md#data-license). Attribute DataMeet and © OpenStreetMap contributors. Preserve [ODbL conditions](https://www.openstreetmap.org/copyright) for OSM-derived data. |
| Footprints, primary | The Google v3 [tile index](https://openbuildings-public-dot-gweb-research.uw.r.appspot.com/public/tiles.geojson) placed the probe in tile 3bd. A byte-range request to the [polygon file](https://storage.googleapis.com/open-buildings-data/v3/polygons_s2_level_4_gzip/3bd_buildings.csv.gz) returned HTTP 206 and a gzip header. The index lists 4812.1 MB. | Google Research Open Buildings v3. Select CC BY 4.0 from the [publisher's dual licence](https://sites.research.google/gr/open-buildings/). Credit Google and identify changes. |
| Footprints, alternatives | The [Microsoft tile index](https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv) returned a CSV manifest. [Geofabrik Southern Zone](https://download.geofabrik.de/asia/india/southern-zone.html) lists downloadable OSM extracts. Neither source was ingested. | [Microsoft CDLA-Permissive-2.0](https://github.com/microsoft/GlobalMLBuildingFootprints#license). OSM extracts require credit to © OpenStreetMap contributors under ODbL. |
| Building heights | Anonymous access to the [Google 2.5D v1 regional manifest](https://storage.googleapis.com/open-buildings-temporal-data/v1/manifests/3b_EPSG_32644_2023_06_30.json) and a referenced GeoTIFF returned data. This verifies access to the 2023 regional product. Individual roof coverage remains to be measured. | CC BY 4.0 selected. Credit [Google Research Open Buildings Temporal](https://sites.research.google/gr/open-buildings/temporal/). Modelled heights have spatial and temporal uncertainty. |
| Weather | The [NASA POWER hourly query](https://power.larc.nasa.gov/api/temporal/hourly/point?parameters=ALLSKY_SFC_SW_DWN,T2M,WS10M&community=RE&longitude=78.48&latitude=17.38&start=20240101&end=20240101&time-standard=UTC&format=JSON) returned 24 UTC records per variable on 2024-01-01. Read units and missing-value metadata at ingestion. | Public NASA POWER data. Credit NASA LaRC POWER and upstream providers per the [acknowledgement](https://power.larc.nasa.gov/docs/acknowledgements/). |
| Generation reference | The [India Global Solar Atlas catalogue](https://globalsolaratlas.info/download/india) lists annual PVOUT. Direct local archive access failed. The [Esri-hosted annual numerical raster](https://www.arcgis.com/home/item.html?id=058f3cef28664e8c963d4c757f71c36d) served its [native PVOUT data block](https://tiledimageservices.arcgis.com/P3ePLMYs2RVChkJx/arcgis/rest/services/GSA_PVOUT/ImageServer/tile/6/22/121?sliceId=0). The probe pixel decoded to 1588 kWh/kWp/year. Match PV system assumptions, reference period and location in Phase 3. | Credit Global Solar Atlas, Solargis, World Bank Group and ESMAP. Original GIS data have [CC BY 4.0 with additional attribution terms](https://globalsolaratlas.info/download). The hosted layer lists Esri Master License Agreement terms. Only the lookup result is recorded here. |
| Tariff, export settlement, subsidy, cost and grid factor | Official TGERC orders, MNRE guidelines and CEA v22. Section and table references are indexed against the configuration. [Assumptions](ASSUMPTIONS.md) | Cite the issuing authorities. Record factual parameters and link the publications. No document redistribution licence assumed. |

Hand measurements and separate obstruction-calibration labels will come from
fieldwork. Their collection has not started. No high-resolution imagery is
assumed available for reuse.

## Phase 1 candidate comparison inputs

The three candidate boundaries come from the pinned 2018 DataMeet snapshot above.
On 2026-12-26 the Microsoft India manifest placed all three in quadkey 123301331.
The [Microsoft footprint tile](https://minedbuildings.z5.web.core.windows.net/global-buildings/2026-02-03/global-buildings.geojsonl/RegionName=India/quadkey=123301331/part-00073-4feead82-d499-422b-94cb-c036c212127a.c000.csv.gz)
is dated 2026-02-23 in the manifest and uses CDLA-Permissive-2.0.
The [Google Research height tile](https://storage.googleapis.com/open-buildings-temporal-data/v1/geotiffs/3bcbc_2023_06_30/tile_8qaURWYP6Fk.tif)
covers all three polygons in EPSG:32644. The height comparison uses its
building_height band from the 2023 temporal product under CC BY 4.0.

## Historical ward identity

The selected polygon is DataMeet's Ward 98 Ameerpet, OSM relation 7857794.
GHMC lists 98 as Ameerpet in the 150-ward scheme. The directory verifies the
ward identity. The mapped extent comes from the 2018 snapshot and carries its
positional uncertainty. Checked 2026-12-26. [GHMC corporation wards, p. 4](https://www.ghmc.gov.in/documents/wards.pdf#page=4)

## Phase 3 yield inputs

On 2026-12-26 the project retrieved 26,304 hourly records from NASA LaRC
POWER across 2022, 2023 and leap year 2024 at the Ameerpet reference point.
The responses identify MERRA2, SYN1DEG and POWER. The NASA terms and credit
above apply. [Example annual query](https://power.larc.nasa.gov/api/temporal/hourly/point?parameters=ALLSKY_SFC_SW_DWN,ALLSKY_SFC_SW_DNI,ALLSKY_SFC_SW_DIFF,T2M,WS10M&community=RE&longitude=78.44851&latitude=17.44061&start=20240101&end=20241231&time-standard=UTC&format=JSON)

The Global Solar Atlas annual PVOUT layer (Solargis, World Bank Group and
ESMAP, hosted by Esri) lists a May 2025 vintage through 2024. On 2026-12-26
the native numerical lookup at the same point gave 1588 kWh/kWp/year.
At level 6 the grid origin is (-180, 65) and resolution is 1/120 degree.
Floor the eastward and southward offsets in pixels, then divide each by 256
for tile and within-tile indices. The point falls in tile row 22, column 121.
Only the point value is retained in config. The source terms above apply.
[Layer description](https://www.arcgis.com/home/item.html?id=058f3cef28664e8c963d4c757f71c36d)
and [native PVOUT block](https://tiledimageservices.arcgis.com/P3ePLMYs2RVChkJx/arcgis/rest/services/GSA_PVOUT/ImageServer/tile/6/22/121?sliceId=0).

## Explorer basemap and typography (2026-12-26)

The two local context layers are derived from © OpenStreetMap contributors
under the [Open Database License](https://www.openstreetmap.org/copyright).
The [Overpass API](https://overpass-api.de/api/interpreter) returned vector
features for the Hyderabad viewport shared by both ward configurations.
The extract covers 17.405–17.465 N and 78.42–78.485 E. The served
[streets](../web/streets.geojson) retain highway class and geometry for
9,140 ways. The [place labels](../web/places.json) retain named nodes,
preferring English when supplied. Source queries follow.

~~~text
[out:json][timeout:45];way["highway"~"^(motorway|trunk|primary|secondary|tertiary|residential|unclassified|service|living_street|.*_link)$"](17.405,78.42,17.465,78.485);out geom;
[out:json][timeout:25];node["place"~"^(suburb|neighbourhood|quarter)$"](17.405,78.42,17.465,78.485);out body;
~~~

Surrounding flat footprints come from the same Microsoft tile as the ward
inventory, under CDLA Permissive 2.0. They provide visual context outside
the boundary. Only assessed ward footprints contribute to analytics.

[Manrope](https://github.com/google/fonts/tree/main/ofl/manrope) is bundled
under the SIL Open Font License. The [Material Symbols Rounded](https://fonts.google.com/icons)
icon subset served by Google Fonts uses Apache 2.0. Both licence texts are
in web/vendor/fonts.

## Optional satellite basemap (2026-12-26)

[MapTiler Satellite](https://docs.maptiler.com/schema-raster/satellite/)
streams satellite-v2 via the [Tiles API](https://docs.maptiler.com/cloud/api/tiles/)
using a user-supplied browser key. Use is subject to the account's
[MapTiler terms](https://www.maptiler.com/terms/) and
[attribution requirements](https://docs.maptiler.com/guides/map-design/attribution/add-attribution/).
The app requests tiles interactively for visual context. Solar calculations
use the registered footprint, height and weather inputs. The provider
describes typical resolution for India. Local resolution, dates and roof
alignment in Ameerpet are unverified.

## Release extracts · 2026-12-28

The active footprint source is Microsoft. The historic alternatives table records access probes. [Microsoft licence](https://github.com/microsoft/GlobalMLBuildingFootprints#license) and [redistribution text](../web/CDLA-Permissive-2.0.txt). Street, place and historical boundary layers carry OpenStreetMap attribution and ODbL terms. Keep these layers and licences with redistribution. Community Data License Agreement text accompanies the shared building data. Google Research's Open Buildings Temporal height samples are filtered and aggregated under CC BY 4.0. POWER inputs from NASA LaRC cover identical years in both wards. Global Solar Atlas reference pixels are the project lookups of December 26. Only the recorded values are used. See [review](METHODS.md) for the December 28 source checks.

The two compressed extracts in data/extracts contain the selected DataMeet feature, a bounded Microsoft WKB and FID subset, presence-screened Google height medians or null, and numeric POWER arrays in the order declared by generation.UNITS. Hours are successive UTC hours starting January 1. Each config pins the SHA-256 of uncompressed JSON. Snapshot settings prevent accidental cross-ward reuse. The CLI can regenerate the subsets from the cited providers. Raw citywide data, satellite tiles, credentials and field observations are excluded.
