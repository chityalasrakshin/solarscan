import tomllib
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pvlib
from pyproj import CRS
from shapely.geometry import Point

CONFIG = Path(__file__).resolve().parents[1] / "config" / "hyderabad.toml"


def test_projection_and_solar_position():
    with CONFIG.open("rb") as config_file:
        crs = CRS(tomllib.load(config_file)["geography"]["metric_crs"])
    assert crs.is_projected and all(axis.unit_name == "metre" for axis in crs.axis_info)
    location = gpd.GeoSeries([Point(78.48, 17.38)], crs="EPSG:4326")
    restored = location.to_crs(crs).to_crs(location.crs)
    assert restored.iloc[0].equals_exact(location.iloc[0], tolerance=1e-8)

    times = pd.DatetimeIndex(["2024-01-01 00:00", "2024-01-01 12:00"], tz="Asia/Kolkata")
    sun = pvlib.solarposition.get_solarposition(times, location.y.iloc[0], location.x.iloc[0])
    assert sun.elevation.iloc[0] < 0 < sun.elevation.iloc[1]


def test_residential_cfa_cap():
    with CONFIG.open("rb") as config_file:
        cfa = tomllib.load(config_file)["residential_cfa"]
    first = cfa["first_band_kwp"]
    additional = cfa["last_eligible_kwp"] - first
    assert (
        first * cfa["first_band_inr_per_kwp"] + additional * cfa["second_band_inr_per_kwp"]
        == cfa["maximum_inr"]
    )
