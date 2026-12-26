"""Build the standalone ward explorer's data and scenario downloads."""
import json
import math
import shutil
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
METRICS = ("capacity_kwp", "annual_kwh_expected", "avoided_kg_co2_expected",
           "capacity_ceiling_kwp", "annual_kwh_high", "avoided_kg_co2_high")


def summarize(roofs):
    totals = {}
    for key in METRICS:
        values = roofs[key]
        totals[key] = math.fsum(values) if values.notna().all() else None
    return totals


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":"),
                               allow_nan=False), encoding="utf-8")


def build(inputs, output):
    ward = json.loads((inputs / "ward.geojson").read_bytes())
    features = json.loads((inputs / "generation.geojson").read_bytes())["features"]
    roofs = pd.DataFrame(f["properties"] for f in features).set_index("building_id")
    if not roofs.index.is_unique or roofs.index.hasnans:
        raise ValueError("Expected a unique ID for every roof")
    ward_info = ward["features"][0]["properties"]
    comparison = json.loads((inputs / "yield_comparison.json").read_bytes())
    if comparison["ward"] != ward["features"][0]["properties"]["name"]:
        raise ValueError("Rebuild generation for the selected ward")
    samples = json.loads((inputs / "shade_samples.json").read_bytes())
    if any(set(sample["shaded_m2"]) != set(roofs.index) for sample in samples.values()):
        raise ValueError("Rebuild shading for the selected inventory")
    keys = ["scenario", "building_id"]
    payback = pd.read_csv(inputs / "payback.csv")
    advice = pd.read_csv(inputs / "recommendations.csv")
    joined = payback.merge(advice, on=keys, how="outer", validate="one_to_one", indicator=True)
    if (joined.empty or not joined._merge.eq("both").all() or joined[keys + ["english", "telugu"]].isna().any().any()
            or not joined.boundary_label.eq(ward_info["boundary_label"]).all()):
        raise ValueError("Inconsistent payback, recommendation or boundary records")
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "ward.geojson", ward)
    shutil.copyfile(inputs / "context.geojson", output / "context.geojson")
    summary = dict(ward=ward_info, buildings=len(roofs), totals=summarize(roofs), scenarios=[])
    summary["monthlyYield"] = comparison["monthly_mean_kwh_per_kwp"]
    write_json(output / "shade.json", samples)
    for number, (name, group) in enumerate(joined.drop(columns="_merge").groupby("scenario", sort=False)):
        rows = group.set_index("building_id")
        if not rows.index.sort_values().equals(roofs.index.sort_values()):
            raise ValueError(f"Incomplete inventory for {name}")
        for key in rows.columns.intersection(roofs.columns):
            if not rows.loc[roofs.index, key].equals(roofs[key]):
                raise ValueError(f"Inconsistent {key} for {name}")
        data = roofs.join(rows.drop(columns=rows.columns.intersection(roofs.columns))).reset_index()
        stem = f"scenario-{number}"
        data.to_csv(output / f"{stem}.csv", index=False, encoding="utf-8-sig")
        props = data.astype(object).where(data.notna(), None).to_dict("records")
        export = [dict(type="Feature", properties=p, geometry=f["geometry"])
                  for p, f in zip(props, features, strict=True)]
        write_json(output / f"{stem}.geojson", dict(type="FeatureCollection", features=export))
        summary["scenarios"].append(dict(name=name, stem=stem, load=int(group.monthly_load_kwh.iloc[0])))
    write_json(output / "summary.json", summary)
    print(f"Buildings {len(roofs)}, scenarios {len(summary['scenarios'])}, exported rows {len(joined)}")
    print("Technical potential totals", summary["totals"])


if __name__ == "__main__":
    build(ROOT / "data/processed", ROOT / "web/data")
