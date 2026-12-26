"""Compare gross footprint area with the independent field survey."""
import argparse
import json
import tomllib
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]


def metrics(sheet, reserves, areas, minimum):
    allowed = reserves.loc[reserves.purpose.eq("validation")].set_index("assigned_id").reserve_id
    assigned = sheet.get("assigned_id", sheet.building_id).fillna(sheet.building_id)
    if assigned.duplicated().any() or sheet.building_id.duplicated().any() or not assigned.isin(allowed.index).all():
        raise ValueError("Expected unique slots from the assigned validation sample")
    replaced = assigned.ne(sheet.building_id)
    if not sheet.loc[replaced, "building_id"].eq(assigned[replaced].map(allowed)).all():
        raise ValueError("A substitution must use its paired validation reserve")
    if sheet.loc[replaced, "notes"].fillna("").str.strip().eq("").any():
        raise ValueError("Document the reason for every substitution")
    measured = sheet.dropna(subset=["measured_roof_m2"]).set_index("building_id").measured_roof_m2
    if not (np.isfinite(measured) & (measured > 0)).all():
        raise ValueError("Measured roof areas must be finite and positive")
    if len(measured) < minimum:
        raise ValueError(f"{len(measured)} measured roofs available, {minimum} required")
    predicted = areas.loc[measured.index]
    if not (np.isfinite(predicted) & (predicted > 0)).all():
        raise ValueError("Missing or invalid gross footprint area")
    error = predicted - measured
    return dict(measured=len(error), unmeasured=len(allowed) - len(error),
                measured_reserves=int((replaced & sheet.measured_roof_m2.notna()).sum()),
                mae_m2=error.abs().mean(), mape_percent=(error.abs() / measured).mean() * 100,
                bias_m2=error.mean())


def run(config, sheet_path):
    cfg = tomllib.loads(config.read_text(encoding="utf-8"))
    output = ROOT / "data/processed"
    ward = gpd.read_file(output / "ward.geojson")
    if ward.name.tolist() != [cfg["ward"]["name"]]:
        raise ValueError("Rebuild the configured ward before validating")
    areas = gpd.read_file(output / "footprints.geojson", ignore_geometry=True).set_index("building_id").area_m2
    sheet = pd.read_csv(sheet_path, dtype={"notes": "string"})
    report = metrics(sheet, pd.read_csv(output / "survey_reserves.csv"), areas,
                     cfg["validation"]["minimum_measured_roofs"])
    print(json.dumps(dict(ward=cfg["ward"]["name"], **report), indent=2, allow_nan=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sheet", type=Path)
    parser.add_argument("--config", type=Path, default=ROOT / "config/hyderabad.toml")
    args = parser.parse_args()
    run(args.config, args.sheet)
