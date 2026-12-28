"""Estimate flat-roof exposure on the Phase 1 ward inventory."""

import json
import math
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
import pvlib
import shapely
from pyproj import Proj
from shapely.affinity import translate
from shapely.geometry import Polygon, box

from .exposure import annual
from .inputs import Settings

ROOT = Path(__file__).resolve().parents[2]


def swept(geom: Any, dx: float, dy: float) -> Any:
    """Horizontal projection of a vertical prism onto a lower roof plane."""
    shifted = translate(geom, dx, dy)
    if geom.equals(geom.convex_hull):
        return geom.union(shifted).convex_hull
    pieces = [geom, shifted]
    for polygon in shapely.get_parts(geom):
        for ring in [polygon.exterior, *polygon.interiors]:
            for a, b in zip(ring.coords, list(ring.coords)[1:]):
                pieces.append(Polygon([a, b, (b[0] + dx, b[1] + dy), (a[0] + dx, a[1] + dy)]))
    return shapely.union_all(pieces)


def shadow_areas(roofs: Any, interiors: Any, heights: Any, azimuth: float, elevation: float) -> np.ndarray:
    """Union all taller neighbours' shadows separately on each receiving plane."""
    bearing = math.radians(azimuth)
    scale = 1 / math.tan(math.radians(elevation))
    ux, uy = -math.sin(bearing) * scale, -math.cos(bearing) * scale
    tree = shapely.STRtree(interiors)
    shadows: list[list] = [[] for _ in interiors]
    for geom, height in zip(roofs, heights):
        xmin, ymin, xmax, ymax = geom.bounds
        dx, dy = height * ux, height * uy
        envelope = box(xmin + min(0, dx), ymin + min(0, dy), xmax + max(0, dx), ymax + max(0, dy))
        for i in tree.query(envelope):
            delta = height - heights[i]
            if delta > 0:
                mask = swept(geom, delta * ux, delta * uy).intersection(interiors[i])
                if mask.area:
                    shadows[i].append(mask)
    return np.array([shapely.union_all(parts).area for parts in shadows])


def samples(roofs: gpd.GeoDataFrame, settings: Settings, folder: Path) -> dict:
    ordered = roofs.sort_values(["area_m2", "building_id"]).copy()
    ordered["size_group"] = pd.qcut(np.arange(len(ordered)), settings["sample_strata"], labels=False)
    n = settings["per_stratum_per_set"]
    chosen = ordered.groupby("size_group").sample(n=2 * n, random_state=settings["sample_seed"])
    remaining = ordered.drop(chosen.index).sample(frac=1, random_state=settings["sample_seed"])
    reserves = remaining.groupby("size_group").head(2 * n).copy()
    reserve_points = reserves.representative_point().to_crs(4326)
    points = chosen.representative_point().to_crs(4326)
    chosen = chosen.assign(latitude=points.y, longitude=points.x)
    validation = chosen.groupby("size_group").cumcount() < n
    primary = chosen.assign(
        purpose=np.where(validation, "validation", "calibration"),
        slot=chosen.groupby("size_group").cumcount(),
    )
    alternate = reserves.assign(
        slot=reserves.groupby("size_group").cumcount(), latitude=reserve_points.y, longitude=reserve_points.x
    )
    replacements = (
        primary[["building_id", "size_group", "slot", "purpose"]]
        .rename(columns={"building_id": "assigned_id"})
        .merge(
            alternate[["building_id", "size_group", "slot", "latitude", "longitude"]].rename(
                columns={"building_id": "reserve_id"}
            ),
            on=["size_group", "slot"],
            how="left",
        )
    )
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
                raise ValueError(
                    f"Move the completed field sheet to a separate file before rebuilding: {path}"
                )
            if list(existing.building_id) == list(group.building_id):
                continue
        group.to_csv(path, index=False)
    calibration = replacements.loc[replacements.purpose == "calibration"]
    return dict(zip(calibration.assigned_id, calibration.reserve_id))


def obstruction_fraction(path: Path | None, allowed: dict) -> float | None:
    if path is None:
        return None
    rows = pd.read_csv(path)
    assigned = rows.get("assigned_id", rows.building_id).fillna(rows.building_id)
    if set(assigned) != set(allowed) or assigned.duplicated().any() or rows.building_id.duplicated().any():
        raise ValueError("Expected exactly the assigned calibration buildings")
    changed = rows.building_id != assigned
    if changed.any() and (
        not rows.loc[changed, "building_id"].eq(assigned[changed].map(allowed)).all()
        or "notes" not in rows
        or rows.loc[changed, "notes"].astype("string").fillna("").str.strip().eq("").any()
    ):
        raise ValueError("Use the paired calibration reserve and document the replacement reason")
    area, blocked = rows.measured_inset_m2, rows.obstructed_inset_m2
    if not (np.isfinite(area) & np.isfinite(blocked) & (area > 0) & blocked.between(0, area)).all():
        raise ValueError("Expected complete finite calibration areas within the measured inset")
    return (blocked / area).mean()


def run(cfg: Settings, labels: Path | None, inventory: tuple, light: tuple, benchmark: bool) -> None:
    settings = cfg["roof"]
    out = ROOT / "data/processed"
    ward = gpd.read_file(out / "ward.geojson")
    roofs, outside, boundary = inventory
    valid = roofs.height_m.notna()
    if not valid.any():
        raise ValueError("No reliable ward height samples")
    median = roofs.height_m.median()
    roofs["height_defaulted"] = ~valid
    roofs["height_m"] = roofs.height_m.fillna(median)
    heights = roofs.height_m.to_numpy()
    external = outside[["building_id", "height_m"]].copy()
    external["height_defaulted"] = external.height_m.isna()
    external["height_m"] = external.height_m.fillna(median)
    external.to_csv(out / "outside_heights.csv", index=False)
    casters = np.concatenate([roofs.geometry.array, outside.geometry.array])
    z = np.r_[heights, external.height_m.to_numpy()]
    interiors = roofs.buffer(-settings["setback_m"])
    roofs["inset_m2"] = interiors.area
    location = ward.to_crs(4326).representative_point().iloc[0]
    times = pd.DatetimeIndex(
        [f"{date} {hour}:00" for date in settings["dates"] for hour in settings["hours"]],
        tz=settings["timezone"],
    )
    sun = pvlib.solarposition.get_solarposition(times, location.y, location.x)
    sun = sun[sun.apparent_elevation > 0]
    convergence = Proj(roofs.crs).get_factors(location.x, location.y).meridian_convergence
    loss, elapsed = annual(interiors.array, casters, z, settings, light, convergence, settings["bearings"])
    report = {
        "bearings": settings["bearings"],
        "seconds": elapsed,
        "external": len(outside),
        "external_defaults": int(outside.height_m.isna().sum()),
        "median_m": median,
    }
    averaged = np.zeros(len(roofs))
    from time import perf_counter

    start = perf_counter()
    samples_by_time = {}
    for pos in sun.itertuples():
        shaded = shadow_areas(casters, interiors.array, z, pos.azimuth - convergence, pos.apparent_elevation)
        averaged += shaded
        samples_by_time[pos.Index.strftime("%Y-%m-%d %H:%M")] = {
            "elevation": pos.apparent_elevation,
            "azimuth": pos.azimuth,
            "shaded_m2": dict(zip(roofs.building_id, shaded)),
        }
    report["snapshot_seconds"] = perf_counter() - start
    roofs["annual_shade_fraction"] = loss
    roofs["mean_shaded_m2"] = loss * roofs.inset_m2
    if benchmark:
        ref, seconds = annual(
            interiors.array, casters, z, settings, light, convergence, settings["reference_bearings"]
        )
        keep = roofs.inset_m2 > 0
        snapshot = averaged[keep] / len(sun) / roofs.inset_m2[keep]
        report.update(
            reference_seconds=seconds,
            reference_bearings=settings["reference_bearings"],
            mae_pp=float(np.abs(ref[keep] - loss[keep]).mean() * 100),
            snapshots_mae_pp=float(np.abs(ref[keep] - snapshot).mean() * 100),
            no_shade_mae_pp=float(ref[keep].mean() * 100),
        )
    print(json.dumps(report))
    (out / "shade_report.json").write_text(json.dumps(report, indent=2))
    roofs["unshaded_inset_m2"] = (roofs.inset_m2 - roofs.mean_shaded_m2).clip(lower=0)
    reach = settings["buffer_m"]
    roofs["near_ward_edge"] = roofs.distance(boundary.boundary) <= reach
    eligible = roofs.loc[
        (roofs.inset_m2 > 0) & ~roofs.intersects(boundary.boundary.buffer(settings["setback_m"]))
    ]
    allowed = samples(eligible, settings, ROOT / cfg["inputs"]["sheets"])
    fraction = obstruction_fraction(labels, allowed)
    # RID section 4.3 stress cases, replaced only by separate calibration observations.
    best, central, worst = settings["provisional_loss"] if fraction is None else [fraction] * 3
    roofs["obstruction_fraction"] = central
    roofs["estimate_basis"] = "provisional_RID" if fraction is None else "field_calibrated"
    for field, discount in [("usable_low_m2", worst), ("usable_m2", central), ("usable_high_m2", best)]:
        roofs[field] = roofs.unshaded_inset_m2 * (1 - discount)
    roofs["usable_status"] = np.where(roofs.usable_m2 == 0, "zero_area", roofs.estimate_basis)
    roofs.to_crs(4326).to_file(out / "roof_assessment.geojson", driver="GeoJSON", index=False)
    (out / "shade_samples.json").write_text(json.dumps(samples_by_time, allow_nan=False), encoding="utf-8")
    print(
        f"Buildings {len(roofs)}, positive heights {valid.sum()}, defaulted {(~valid).sum()}, sun positions {len(sun)}"
    )
    print(roofs.usable_status.value_counts().to_string())
