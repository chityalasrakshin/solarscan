"""Estimate flat-roof exposure on the Phase 1 ward inventory."""
import argparse
import json
import math
import tomllib
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pvlib
import rasterio
import shapely
from pyproj import Proj
from shapely.affinity import translate
from shapely.geometry import Polygon, box

ROOT = Path(__file__).resolve().parents[2]


def swept(geom, dx, dy):
    """Horizontal projection of a vertical prism onto a lower roof plane."""
    shifted = translate(geom, dx, dy)
    if geom.equals(geom.convex_hull):
        return geom.union(shifted).convex_hull
    pieces = [geom, shifted]
    for polygon in shapely.get_parts(geom):
        for ring in [polygon.exterior, *polygon.interiors]:
            for a, b in zip(ring.coords, list(ring.coords)[1:]):
                pieces.append(Polygon([a, b, (b[0]+dx, b[1]+dy), (a[0]+dx, a[1]+dy)]))
    return shapely.union_all(pieces)


def shadow_areas(roofs, interiors, heights, azimuth, elevation):
    """Union all taller neighbours' shadows separately on each receiving plane."""
    bearing = math.radians(azimuth)
    scale = 1 / math.tan(math.radians(elevation))
    ux, uy = -math.sin(bearing)*scale, -math.cos(bearing)*scale
    tree = shapely.STRtree(interiors)
    shadows = [[] for _ in roofs]
    for geom, height in zip(roofs, heights):
        xmin, ymin, xmax, ymax = geom.bounds
        dx, dy = height*ux, height*uy
        envelope = box(xmin+min(0, dx), ymin+min(0, dy),
                       xmax+max(0, dx), ymax+max(0, dy))
        for i in tree.query(envelope):
            delta = height - heights[i]
            if delta > 0:
                mask = swept(geom, delta*ux, delta*uy).intersection(interiors[i])
                if mask.area:
                    shadows[i].append(mask)
    return np.array([shapely.union_all(parts).area for parts in shadows])


def samples(roofs, settings, folder):
    ordered = roofs.sort_values(["area_m2", "building_id"]).copy()
    ordered["size_group"] = pd.qcut(np.arange(len(ordered)), settings["sample_strata"], labels=False)
    n = settings["per_stratum_per_set"]
    chosen = ordered.groupby("size_group").sample(n=2*n, random_state=settings["sample_seed"])
    remaining = ordered.drop(chosen.index).sample(frac=1, random_state=settings["sample_seed"])
    reserves = remaining.groupby("size_group").head(2*n).copy()
    reserve_points = reserves.representative_point().to_crs(4326)
    points = chosen.representative_point().to_crs(4326)
    chosen = chosen.assign(latitude=points.y, longitude=points.x)
    validation = chosen.groupby("size_group").cumcount() < n
    primary = chosen.assign(purpose=np.where(validation, "validation", "calibration"),
                            slot=chosen.groupby("size_group").cumcount())
    alternate = reserves.assign(slot=reserves.groupby("size_group").cumcount(),
                                latitude=reserve_points.y, longitude=reserve_points.x)
    replacements = primary[["building_id", "size_group", "slot", "purpose"]].rename(
        columns={"building_id": "assigned_id"}).merge(
        alternate[["building_id", "size_group", "slot", "latitude", "longitude"]].rename(
            columns={"building_id": "reserve_id"}), on=["size_group", "slot"], how="left")
    replacements.to_csv(ROOT / "data/processed/survey_reserves.csv", index=False)
    folder.mkdir(parents=True, exist_ok=True)
    for name, mask, fields in [
        ("hand_measurements", validation, ["measured_roof_m2"]),
        ("calibration", ~validation, ["measured_inset_m2", "obstructed_inset_m2"]),
    ]:
        group = chosen.loc[mask, ["building_id", "size_group", "latitude", "longitude"]].copy()
        for field in [*fields, "survey_date", "notes"]:
            group[field] = ""
        path = folder / f"{name}_template.csv"
        if path.exists():
            existing = pd.read_csv(path, keep_default_na=False)
            if any(existing[field].ne("").any() for field in [*fields, "survey_date", "notes"]):
                raise ValueError(f"Move the completed field sheet to a separate file before rebuilding: {path}")
        group.to_csv(path, index=False)
    calibration = replacements.loc[replacements.purpose == "calibration"]
    return dict(zip(calibration.assigned_id, calibration.reserve_id))


def obstruction_fraction(path, allowed):
    if path is None:
        return None
    rows = pd.read_csv(path)
    assigned = rows.get("assigned_id", rows.building_id).fillna(rows.building_id)
    if set(assigned) != set(allowed) or assigned.duplicated().any() or rows.building_id.duplicated().any():
        raise ValueError("Expected exactly the assigned calibration buildings")
    changed = rows.building_id != assigned
    if changed.any() and (
        not rows.loc[changed, "building_id"].eq(assigned[changed].map(allowed)).all()
        or "notes" not in rows or rows.loc[changed, "notes"].astype("string").fillna("").str.strip().eq("").any()
    ):
        raise ValueError("Use the paired calibration reserve and document the replacement reason")
    area, blocked = rows.measured_inset_m2, rows.obstructed_inset_m2
    if not (np.isfinite(area) & np.isfinite(blocked) & (area > 0) &
            blocked.between(0, area)).all():
        raise ValueError("Expected complete finite calibration areas within the measured inset")
    return (blocked / area).mean()


def run(config, labels):
    cfg = tomllib.loads(config.read_text(encoding="utf-8"))
    settings = cfg["roof"]
    out = ROOT / "data/processed"
    ward = gpd.read_file(out / "ward.geojson")
    if ward.name.tolist() != [cfg["ward"]["name"]]:
        raise ValueError("Rebuild Phase 1 for the configured ward")
    roofs = gpd.read_file(out / "footprints.geojson").to_crs(cfg["geography"]["metric_crs"])
    boundary = ward.to_crs(roofs.crs).geometry.iloc[0]
    points = roofs.representative_point()
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_TIMEOUT="60"), rasterio.open(settings["height_url"]) as src:
        if src.crs != roofs.crs or not box(*src.bounds).covers(boundary):
            raise ValueError("Height tile must cover ward in its metric CRS")
        band = src.descriptions.index("building_height") + 1
        values = np.ma.concatenate(list(src.sample(zip(points.x, points.y), indexes=band, masked=True))).astype(float).filled(np.nan)
    valid = np.isfinite(values) & (values > 0)
    if not valid.any():
        raise ValueError("No positive roof heights available for the ward median")
    heights = np.where(valid, values, np.median(values[valid]))
    roofs["height_m"] = heights
    roofs["height_defaulted"] = ~valid
    interiors = roofs.buffer(-settings["setback_m"])
    roofs["inset_m2"] = interiors.area
    location = ward.to_crs(4326).representative_point().iloc[0]
    times = pd.DatetimeIndex([f"{date} {hour}:00" for date in settings["dates"]
                              for hour in settings["hours"]], tz=settings["timezone"])
    sun = pvlib.solarposition.get_solarposition(times, location.y, location.x)
    sun = sun[sun.apparent_elevation > 0]
    convergence = Proj(roofs.crs).get_factors(location.x, location.y).meridian_convergence
    averaged = np.zeros(len(roofs))
    samples_by_time = {}
    for pos in sun.itertuples():
        shaded = shadow_areas(roofs.geometry.array, interiors.array, heights,
                              pos.azimuth-convergence, pos.apparent_elevation)
        averaged += shaded
        samples_by_time[pos.Index.strftime("%Y-%m-%d %H:%M")] = dict(
            elevation=pos.apparent_elevation, azimuth=pos.azimuth,
            shaded_m2=dict(zip(roofs.building_id, shaded))
        )
    roofs["mean_shaded_m2"] = averaged / len(sun)
    roofs["unshaded_inset_m2"] = (roofs.inset_m2 - roofs.mean_shaded_m2).clip(lower=0)
    reach = heights.max() / math.tan(math.radians(sun.apparent_elevation.min()))
    roofs["near_ward_edge"] = roofs.distance(boundary.boundary) <= reach
    eligible = roofs.loc[(roofs.inset_m2 > 0) & ~roofs.intersects(boundary.boundary.buffer(settings["setback_m"]))]
    allowed = samples(eligible, settings, ROOT / "data/validation")
    fraction = obstruction_fraction(labels, allowed)
    roofs["obstruction_fraction"] = np.nan if fraction is None else fraction
    roofs["usable_m2"] = roofs.unshaded_inset_m2 * (1 - roofs.obstruction_fraction)
    roofs.loc[roofs.unshaded_inset_m2 == 0, "usable_m2"] = 0
    roofs["usable_status"] = np.where(roofs.usable_m2.isna(), "needs_calibration",
                                      np.where(roofs.usable_m2 == 0, "zero_area", "estimated"))
    roofs.to_crs(4326).to_file(out / "roof_assessment.geojson", driver="GeoJSON", index=False)
    (out / "shade_samples.json").write_text(json.dumps(samples_by_time, allow_nan=False), encoding="utf-8")
    print(f"Buildings {len(roofs)}, positive heights {valid.sum()}, defaulted {(~valid).sum()}, sun positions {len(sun)}")
    print(roofs.usable_status.value_counts().to_string())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "config/hyderabad.toml")
    parser.add_argument("--calibration", type=Path)
    args = parser.parse_args()
    run(args.config, args.calibration)
