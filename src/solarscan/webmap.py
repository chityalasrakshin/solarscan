"""Build the standalone ward explorer's data and scenario downloads."""

import json
import math
import shutil
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
METRICS = (
    "capacity_kwp",
    "annual_kwh_expected",
    "avoided_kg_co2_expected",
    "capacity_ceiling_kwp",
    "annual_kwh_high",
    "avoided_kg_co2_high",
)


def summarize(roofs: pd.DataFrame) -> dict:
    totals = {}
    for key in METRICS:
        values = roofs[key]
        totals[key] = math.fsum(values) if values.notna().all() else None
    return totals


def write_json(path: Path, value: Any) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8"
    )


def build(inputs: Path, output: Path) -> None:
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
    payback = pd.read_csv(
        inputs / "payback.csv", converters={"capacity_kwp": float, "capacity_ceiling_kwp": float}
    )
    advice = pd.read_csv(inputs / "recommendations.csv")
    joined = payback.merge(advice, on=keys, how="outer", validate="one_to_one", indicator=True)
    if (
        joined.empty
        or not joined._merge.eq("both").all()
        or joined[keys + ["english", "telugu"]].isna().any().any()
        or not joined.boundary_label.eq(ward_info["boundary_label"]).all()
    ):
        raise ValueError("Inconsistent payback, recommendation or boundary records")
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "ward.geojson", ward)
    shutil.copyfile(inputs / "context.geojson", output / "context.geojson")
    summary = {"ward": ward_info, "buildings": len(roofs), "totals": summarize(roofs), "scenarios": []}
    summary["basis"] = roofs.estimate_basis.iloc[0]
    summary["obstruction"] = float(roofs.obstruction_fraction.iloc[0])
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
        export = [
            {"type": "Feature", "properties": p, "geometry": f["geometry"]}
            for p, f in zip(props, features, strict=True)
        ]
        write_json(output / f"{stem}.geojson", {"type": "FeatureCollection", "features": export})
        ranked = data.dropna(subset=["payback_rank"]).sort_values(["payback_rank", "building_id"]).head(50)
        ranked.to_csv(output / f"{stem}-top50.csv", index=False, encoding="utf-8-sig")
        # Display-only records. Avoid duplicating geometry and bilingual text per click.
        display = [
            "building_id",
            "height_m",
            "height_defaulted",
            "inset_m2",
            "mean_shaded_m2",
            "area_m2",
            "capacity_kwp",
            "annual_kwh_expected",
            "annual_kwh_low",
            "annual_kwh_high",
            "usable_m2",
        ]
        if number == 0:
            write_json(
                output / "inventory.json",
                [
                    {"geometry": f["geometry"], "properties": {k: p[k] for k in display}}
                    for p, f in zip(props, features, strict=True)
                ],
            )
        fields = [
            "building_id",
            "capacity_kwp",
            "annual_kwh_expected",
            "status",
            "scenario_system_kwp",
            "scenario_annual_kwh",
            "payback_years",
            "payback_rank",
            "sizing_basis",
            "if_eligible_payback_years",
        ]
        write_json(output / f"{stem}.json", [{k: p.get(k) for k in fields} for p in props])
        for lang in ("english", "telugu"):
            for start in range(0, len(data), 100):
                block = data.iloc[start : start + 100]
                write_json(
                    output / f"{stem}-{lang}-{start // 100}.json", dict(zip(block.building_id, block[lang]))
                )
        summary["scenarios"].append({"name": name, "stem": stem, "load": int(group.monthly_load_kwh.iloc[0])})
    write_json(output / "summary.json", summary)
    print(f"Buildings {len(roofs)}, scenarios {len(summary['scenarios'])}, exported rows {len(joined)}")
    print("Technical potential totals", summary["totals"])
