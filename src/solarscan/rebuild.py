"""Rebuild a complete historical ward, including the static site."""

import argparse
import json
import math
import tomllib
from itertools import pairwise
from pathlib import Path
from time import perf_counter

from . import footprints, generation, inputs, payback, recommender, roofs, validation, webmap
from .inputs import ROOT, Settings


def validate_numbers(value: object) -> None:
    if isinstance(value, dict):
        for entry in value.values():
            validate_numbers(entry)
    elif isinstance(value, list):
        for entry in value:
            validate_numbers(entry)
    elif isinstance(value, float) and not math.isfinite(value):
        raise ValueError("Non-finite configuration value")


def load(path: Path) -> Settings:
    cfg = tomllib.loads(path.read_text(encoding="utf-8"))
    if "extends" in cfg:
        common = tomllib.loads(path.with_name(cfg.pop("extends")).read_text(encoding="utf-8"))
        for section, changes in cfg.items():
            common[section].update(changes)
        cfg = common
    validate_numbers(cfg)
    r, g, p, t = cfg["roof"], cfg["generation"], cfg["payback"], cfg["domestic_tariff"]
    if cfg["geography"]["metric_crs"] != "EPSG:32644":
        raise ValueError("Use Hyderabad metric CRS EPSG:32644")
    loss = r["provisional_loss"]
    if len(loss) != 3 or not 0 <= loss[0] <= loss[1] <= loss[2] <= 1:
        raise ValueError("Expected three ordered obstruction fractions")
    for key in (
        "height_grid",
        "shade_grid",
        "bearings",
        "reference_bearings",
        "sample_strata",
        "per_stratum_per_set",
    ):
        if type(r[key]) is not int or r[key] <= 0:
            raise ValueError(f"Expected positive integer {key}")
    if not (
        0 <= r["presence_min"] <= 1
        and r["setback_m"] >= 0
        and r["buffer_m"] > 0
        and g["years"]
        and len(set(g["years"])) == len(g["years"])
        and g["area_m2_per_kwp"] > 0
        and 0 < g["inverter_efficiency"] <= 1
        and g["dc_ac_ratio"] > 0
        and g["atlas_kwh_per_kwp"] > 0
        and 0 < cfg["ward"]["duplicate_iou"] <= 1
        and cfg["ward"]["minimum_area_m2"] > 0
        and 0 <= g["azimuth_deg"] < 360
        and g["additional_shading_percent"] == 0
        and cfg["grid"]["average_kg_co2_per_kwh"] > 0
        and r["sample_strata"] * r["per_stratum_per_set"] >= cfg["validation"]["minimum_measured_roofs"]
        and cfg["validation"]["minimum_measured_roofs"] >= 20
    ):
        raise ValueError("Invalid roof, validation or generation inputs")
    cases = p["scenario"]
    if (
        not cases
        or len({case["name"] for case in cases}) != len(cases)
        or any(
            not (
                0 < p["minimum_system_kwp"] <= case["target_kwp"] <= p["contracted_load_kw"]
                and case["monthly_kwh"] >= 0
            )
            for case in cases
        )
    ):
        raise ValueError("Invalid household scenario or contracted load")
    cfa = cfg["residential_cfa"]
    categories = t["category"]
    if not (
        0 < cfa["first_band_kwp"] < cfa["last_eligible_kwp"]
        and cfg["net_metering"]["surplus_inr_per_kwh"] >= 0
        and all(
            value > 0 for section in [cfa, cfg["benchmark_cost"], t["fixed"]] for value in section.values()
        )
        and t["valid_from"] <= t["valid_to"]
        and categories
        and "upper_kwh" not in categories[-1]
        and all(b["upper_kwh"] == b["slab_ends_kwh"][-1] for b in categories[:-1])
        and all(a["upper_kwh"] < b["upper_kwh"] for a, b in pairwise(categories[:-1]))
    ):
        raise ValueError("Invalid financial schedule")
    for band in [*categories, t["customer"]]:
        ends = band["slab_ends_kwh"]
        rates = band.get("rates_inr_per_kwh", band.get("monthly_charge_inr"))
        if (
            ends != sorted(set(ends))
            or len(rates) != len(ends) + int("upper_kwh" not in band)
            or any(x < 0 or not math.isfinite(x) for x in rates + ends)
        ):
            raise ValueError("Invalid tariff schedule")
    return cfg


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "config/hyderabad.toml")
    parser.add_argument("--calibration", type=Path)
    parser.add_argument("--validation", type=Path)
    parser.add_argument("--benchmark", action="store_true")
    parser.add_argument(
        "--refresh", action="store_true", help="Regenerate source extract under data/interim for review"
    )
    args = parser.parse_args()
    start = perf_counter()

    def log(event: str) -> None:
        print(json.dumps({"stage": event, "elapsed_s": round(perf_counter() - start, 3)}), flush=True)

    try:
        cfg = load(args.config)
        if args.refresh:
            inputs.snapshot(cfg, ROOT / "data/interim" / cfg["inputs"]["file"])
            return
        data = inputs.read(cfg)
        log("inputs")
        inventory = footprints.build(cfg, data)
        log("inventory")
        yields, light = generation.model(cfg, data)
        log("weather")
        roofs.run(cfg, args.calibration, inventory, light, args.benchmark)
        log("roofs")
        generation.run(cfg, yields)
        payback.run(cfg)
        processed = ROOT / "data/processed"
        (processed / "validation.json").write_text(
            json.dumps({"status": "pending", "ward": cfg["ward"]["name"]})
        )
        if args.validation:
            validation.run(cfg, args.validation)
        recommender.run(processed)
        log("economics")
        webmap.build(processed, ROOT / "web/data")
        log("complete")
    except (IndexError, KeyError, ValueError, OSError, TypeError) as error:
        parser.error(f"{type(error).__name__}: {error}")
