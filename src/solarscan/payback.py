"""Calculate conditional domestic net-metering scenarios per roof."""

import json
import math
from bisect import bisect_left
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd

from .inputs import Settings

ROOT = Path(__file__).resolve().parents[2]


def domestic_bill(kwh: float, load_kw: float, tariff: Settings) -> float:
    """Base monthly domestic bill on nonnegative billed units."""
    if not math.isfinite(kwh) or kwh < 0:
        raise ValueError("Expected finite, nonnegative monthly units")
    # TGSPDCL retail order section 4.2 and Appendix A, see ASSUMPTIONS.
    category = next(c for c in tariff["category"] if kwh <= c.get("upper_kwh", math.inf))
    energy = 0
    lower = 0.0
    for upper, rate in zip([*category["slab_ends_kwh"], math.inf], category["rates_inr_per_kwh"]):
        energy += max(0, min(kwh, upper) - lower) * rate
        lower = upper
    fixed = tariff["fixed"]
    band = "up_to_threshold" if kwh <= fixed["threshold_kwh"] else "above_threshold"
    customer = tariff["customer"]
    charge = customer["monthly_charge_inr"][bisect_left(customer["slab_ends_kwh"], kwh)]
    return energy + load_kw * fixed[band + "_inr_per_kw_month"] + charge


def capital_cost(size: float, use: str, eligible: bool, cfg: Settings) -> tuple[float, float]:
    # MNRE clauses g-k. Keep conditional CFA separate from the account.
    benchmark = cfg["benchmark_cost"]
    first = min(size, benchmark["first_band_kwp"])
    cost = first * benchmark["first_band_inr_per_kwp"] + (size - first) * benchmark["additional_inr_per_kwp"]
    subsidy = 0
    if use == "residential" and eligible:
        cfa = cfg["residential_cfa"]
        first = min(size, cfa["first_band_kwp"])
        second = min(size, cfa["last_eligible_kwp"]) - first
        subsidy = min(
            cfa["maximum_inr"],
            first * cfa["first_band_inr_per_kwp"] + second * cfa["second_band_inr_per_kwp"],
        )
    return cost, subsidy


def assess(roof: Any, scenario: Settings, monthly_yield: list[float], cfg: Settings) -> Settings:
    settings = cfg["payback"]
    pending = pd.isna(roof.capacity_kwp)
    available = roof.capacity_ceiling_kwp if pending else roof.capacity_kwp
    use = getattr(roof, "building_use", "unknown")
    if pd.isna(use):
        use = "unknown"
    eligibility = getattr(roof, "cfa_eligible", False)
    eligible = pd.notna(eligibility) and bool(eligibility) and isinstance(eligibility, (bool, np.bool_))
    row = {
        "estimate_basis": getattr(roof, "estimate_basis", "unknown"),
        "building_id": roof.building_id,
        "building_use": use,
        "scenario": scenario["name"],
        "capacity_kwp": roof.capacity_kwp,
        "capacity_ceiling_kwp": roof.capacity_ceiling_kwp,
        "sizing_basis": "unobstructed_ceiling" if pending else "expected",
        "tariff_assumption": "domestic" if use in ("residential", "unknown") else "inapplicable",
        "monthly_load_kwh": scenario["monthly_kwh"],
        "target_kwp": scenario["target_kwp"],
        "gruha_jyothi_zero_bill": scenario.get("gruha_jyothi_zero_bill", False),
        "subsidy_inr": 0,
        "payback_years": None,
    }
    size = min(available, scenario["target_kwp"])
    if size < settings["minimum_system_kwp"]:
        return dict(row, status="unsuitable", scenario_system_kwp=0)
    if use not in ("unknown", "residential"):
        return dict(row, status="requires_non_domestic_tariff")
    cost, subsidy = capital_cost(size, use, eligible, cfg)
    load = scenario["monthly_kwh"]
    tariff_args = (settings["contracted_load_kw"], cfg["domestic_tariff"])
    baseline = domestic_bill(load, *tariff_args)
    savings = earnings = 0.0
    # Directive 22 and TGERC settlement proceeding section 4.
    for specific in monthly_yield:
        net = load - size * specific
        if not row["gruha_jyothi_zero_bill"]:
            savings += baseline - domestic_bill(max(0, net), *tariff_args)
        earnings += max(0, -net) * cfg["net_metering"]["surplus_inr_per_kwh"]
    benefit = savings + earnings
    status = "ceiling_only" if pending else "assessed"
    possible = capital_cost(size, "residential", True, cfg)[1]
    return dict(
        row,
        if_eligible_cfa_inr=possible,
        if_eligible_payback_years=(cost - possible) / benefit if benefit > 0 else None,
        status=status if benefit > 0 else "no_savings",
        scenario_system_kwp=size,
        scenario_annual_kwh=size * sum(monthly_yield),
        benchmark_cost_inr=cost,
        subsidy_inr=subsidy,
        annual_bill_savings_inr=savings,
        annual_export_inr=earnings,
        payback_years=(cost - subsidy) / benefit if benefit > 0 else None,
    )


def scenarios(roofs: pd.DataFrame, monthly_yield: list[float], cfg: Settings) -> pd.DataFrame:
    if len(monthly_yield) != 12 or not all(math.isfinite(x) and x >= 0 for x in monthly_yield):
        raise ValueError("Expected twelve finite nonnegative monthly yields")
    if not roofs.building_id.is_unique:
        raise ValueError("Duplicate building ID")
    rows = pd.DataFrame(
        assess(roof, case, monthly_yield, cfg)
        for case in cfg["payback"]["scenario"]
        for roof in roofs.itertuples()
    )
    assessed = rows[rows.status == "assessed"]
    rows["payback_rank"] = assessed.groupby("scenario").payback_years.rank(method="min").astype("Int64")
    return rows


def run(cfg: Settings) -> None:
    out = ROOT / "data/processed"
    report = json.loads((out / "yield_comparison.json").read_text())
    if report["ward"] != cfg["ward"]["name"]:
        raise ValueError("Generation ward differs from config")
    rows = scenarios(gpd.read_file(out / "generation.geojson"), report["monthly_mean_kwh_per_kwp"], cfg)
    rows["boundary_label"] = cfg["ward"]["boundary_label"]
    rows.to_csv(out / "payback.csv", index=False)
    print(rows.groupby(["scenario", "status"]).size().unstack(fill_value=0).to_string())
    print(
        f"Buildings {rows.building_id.nunique()}, scenario rows {len(rows)}, ranked {rows.payback_rank.count()}"
    )
