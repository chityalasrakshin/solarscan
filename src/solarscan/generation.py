"""Model annual rooftop AC generation and benchmark specific yield."""

import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import geopandas as gpd
import numpy as np
import pandas as pd
import pvlib
from shapely.geometry import Point

from .inputs import Settings, retry

ROOT = Path(__file__).resolve().parents[2]
UNITS = {
    "ALLSKY_SFC_SW_DWN": "Wh/m^2",
    "ALLSKY_SFC_SW_DNI": "Wh/m^2",
    "ALLSKY_SFC_SW_DIFF": "Wh/m^2",
    "T2M": "C",
    "WS10M": "m/s",
}


def weather(settings: Settings, year: int) -> pd.DataFrame:
    lat, lon = settings["latitude"], settings["longitude"]
    path = ROOT / f"data/raw/power_{lat}_{lon}_{year}.json"
    params = dict(
        latitude=lat,
        longitude=lon,
        parameters=",".join(UNITS),
        community="RE",
        start=f"{year}0101",
        end=f"{year}1231",
        format="JSON",
        **{"time-standard": "UTC"},
    )
    if path.exists():
        payload = path.read_bytes()
    else:

        def fetch() -> bytes:
            with urlopen(settings["weather_url"] + "?" + urlencode(params), timeout=120) as response:
                return response.read()

        payload = retry(fetch)
    data = json.loads(payload)
    header = data["header"]
    if header["time_standard"] != "UTC" or any(
        data["parameters"][k]["units"] != unit for k, unit in UNITS.items()
    ):
        raise ValueError("Unexpected POWER units or time standard")
    frame = pd.DataFrame(data["properties"]["parameter"])[list(UNITS)].sort_index()
    frame.index = pd.to_datetime(frame.index, format="%Y%m%d%H", utc=True)
    expected = pd.date_range(f"{year}-01-01", f"{year + 1}-01-01", inclusive="left", freq="h", tz="UTC")
    if (
        not frame.index.equals(expected)
        or not np.isfinite(frame).all().all()
        or frame.eq(header["fill_value"]).any().any()
    ):
        raise ValueError(f"Incomplete hourly POWER data for {year}")
    if not path.exists():
        temp = path.with_suffix(".tmp")
        temp.write_bytes(payload)
        temp.replace(path)
    frame.index += pd.Timedelta(minutes=30)
    return frame


def irradiance(settings: Settings, frame: pd.DataFrame) -> tuple:
    lat, lon = settings["latitude"], settings["longitude"]
    sun = pvlib.solarposition.get_solarposition(frame.index, lat, lon)
    # pvlib.complete_irradiance closure, constrained for low sun (METHODS).
    ghi = frame.ALLSKY_SFC_SW_DWN
    cosine = np.cos(np.deg2rad(sun.apparent_zenith)).clip(lower=0)
    direct = frame.ALLSKY_SFC_SW_DNI
    dni = direct.clip(upper=ghi / cosine.where(cosine > 0, 1)).where(cosine > 0, 0)
    diffuse = (ghi - dni * cosine).clip(lower=0)
    raw = frame.ALLSKY_SFC_SW_DIFF + direct * cosine
    plane = pvlib.irradiance.get_total_irradiance(
        abs(lat), settings["azimuth_deg"], sun.apparent_zenith, sun.azimuth, dni, ghi, diffuse
    )
    return sun, plane, (raw - ghi).sum() / 1000


def hourly_specific_yield(
    settings: Settings, frame: pd.DataFrame, stages: Settings, light: list
) -> pd.Series:
    sun, flux, disagreement = irradiance(settings, frame)
    light.append(np.stack([sun.azimuth, sun.apparent_elevation, flux.poa_direct, flux.poa_global]))
    plane = flux.poa_global
    # Faiman, PVWatts DC, multiplicative losses and inverter (METHODS, Yield).
    temperature = pvlib.temperature.faiman(plane, frame.T2M, frame.WS10M)
    dc = pvlib.pvsystem.pvwatts_dc(plane, temperature, 1000, settings["gamma_per_c"])
    efficiency = settings["inverter_efficiency"]
    net_dc = dc * (1 - pvlib.pvsystem.pvwatts_losses(shading=settings["additional_shading_percent"]) / 100)
    ac = pvlib.inverter.pvwatts(net_dc, 1000 / (settings["dc_ac_ratio"] * efficiency), eta_inv_nom=efficiency)
    if not np.isfinite(ac).all():
        raise ValueError("Non-finite hourly generation")
    if stages is not None:
        stages.update(
            raw_closure_error_kwh_m2=disagreement,
            ghi_kwh_m2=frame.ALLSKY_SFC_SW_DWN.sum() / 1000,
            plane_kwh_m2=plane.sum() / 1000,
            dc_kwh_per_kwp=dc.sum() / 1000,
            net_dc_kwh_per_kwp=net_dc.sum() / 1000,
            ac_kwh_per_kwp=ac.sum() / 1000,
        )
    return ac / 1000  # one-hour intervals, normalized to 1 kWp DC


def building_generation(
    roofs: pd.DataFrame, yields: list[float], area_per_kwp: float, grid_factor: float
) -> pd.DataFrame:
    capacity = roofs.usable_m2 / area_per_kwp
    roofs["capacity_kwp"] = capacity
    roofs["capacity_ceiling_kwp"] = roofs.unshaded_inset_m2 / area_per_kwp
    for scenario, sizes, rate in [
        ("low", roofs.get("usable_low_m2", roofs.usable_m2.fillna(0)) / area_per_kwp, min(yields)),
        ("expected", capacity, np.mean(yields)),
        (
            "high",
            roofs.get("usable_high_m2", roofs.usable_m2.fillna(roofs.unshaded_inset_m2)) / area_per_kwp,
            max(yields),
        ),
    ]:
        roofs[f"capacity_{scenario}_kwp"] = sizes
        energy = sizes * rate
        roofs[f"annual_kwh_{scenario}"] = energy
        roofs[f"avoided_kg_co2_{scenario}"] = energy * grid_factor
    return roofs


def model(cfg: Settings, data: Settings) -> tuple:
    settings = cfg["generation"]
    out = ROOT / "data/processed"
    ward = gpd.read_file(out / "ward.geojson").to_crs(4326)
    probe = Point(settings["longitude"], settings["latitude"])
    if ward.name.tolist() != [cfg["ward"]["name"]] or not ward.geometry.iloc[0].covers(probe):
        raise ValueError("Expected the configured ward and a benchmark point inside it")
    light: list = []
    annual = {}
    monthly = []
    stages: dict[int, Settings] = {}
    for year in settings["years"]:
        stages[year] = {}
        index = pd.date_range(
            f"{year}-01-01", f"{year + 1}-01-01", inclusive="left", freq="h", tz="UTC"
        ) + pd.Timedelta(minutes=30)
        frame = pd.DataFrame(data["power"][str(year)], columns=list(UNITS), index=index)
        hourly = hourly_specific_yield(settings, frame, stages[year], light)
        annual[year] = hourly.sum()
        local_month = hourly.index.tz_convert(cfg["roof"]["timezone"]).month
        monthly.append(hourly.groupby(local_month).sum())
    reference = settings["atlas_kwh_per_kwp"]
    mean = np.mean(list(annual.values()))
    error = mean - reference
    report = {
        "ward": cfg["ward"]["name"],
        "boundary_label": cfg["ward"]["boundary_label"],
        "annual_energy_stages": stages,
        "longitude": probe.x,
        "latitude": probe.y,
        "annual_kwh_per_kwp": annual,
        "mean_kwh_per_kwp": mean,
        "atlas_kwh_per_kwp": reference,
        "monthly_mean_kwh_per_kwp": pd.concat(monthly, axis=1).mean(axis=1).tolist(),
        "difference_kwh_per_kwp": error,
        "difference_percent": 100 * error / reference,
    }
    (out / "yield_comparison.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(
        f"Specific yield {mean:.2f}, Atlas {reference}, difference {error:+.2f} kWh/kWp/year ({100 * error / reference:+.2f}%)"
    )
    az, el, direct, plane = np.concatenate(light, axis=1)
    return list(annual.values()), (az, el, direct, plane.sum())


def run(cfg: Settings, yields: list[float]) -> None:
    settings = cfg["generation"]
    out = ROOT / "data/processed"
    roofs = gpd.read_file(out / "roof_assessment.geojson")
    results = building_generation(
        roofs, yields, settings["area_m2_per_kwp"], cfg["grid"]["average_kg_co2_per_kwh"]
    )
    results.to_file(out / "generation.geojson", driver="GeoJSON", index=False)
