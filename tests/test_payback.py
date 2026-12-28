import tomllib
from types import SimpleNamespace

import pandas as pd
import pytest

from solarscan.payback import ROOT, assess, capital_cost, domestic_bill, scenarios

CFG = tomllib.loads((ROOT / "config/hyderabad.toml").read_text())


@pytest.mark.parametrize(
    "units,energy,customer,fixed",
    [
        (0, 0, 40, 30),
        (50, 97.50, 40, 30),
        (51, 100.60, 70, 30),
        (100, 252.50, 70, 30),
        (101, 344.80, 90, 30),
        (200, 820, 90, 30),
        (201, 1027.70, 100, 30),
        (300, 1790, 100, 30),
        (301, 1799, 120, 30),
        (400, 2690, 120, 30),
        (401, 2699.50, 140, 30),
        (800, 6490, 140, 30),
        (801, 6500, 160, 150),
    ],
)
def test_domestic_boundaries(units, energy, customer, fixed):
    assert domestic_bill(units, 3, CFG["domestic_tariff"]) == pytest.approx(energy + customer + fixed)


@pytest.mark.parametrize(
    "size,cost,subsidy,monthly_savings,monthly_export",
    [
        (1, 50000, 30000, 587.50, 0),
        (2, 100000, 60000, 870, 0),
        (2.5, 122500, 69000, 870, 128.50),
        (3, 145000, 78000, 870, 257),
        (5, 235000, 78000, 870, 771),
    ],
)
def test_payback_by_hand(size, cost, subsidy, monthly_savings, monthly_export):
    # 200 units costs 940. Net 100 costs 352.50. Net zero costs 70.
    roof = SimpleNamespace(
        building_id="a",
        capacity_kwp=size,
        capacity_ceiling_kwp=8,
        building_use="residential",
        cfa_eligible=True,
    )
    case = {"name": "test", "monthly_kwh": 200, "target_kwp": 5}
    row = assess(roof, case, [100] * 12, CFG)
    assert row["benchmark_cost_inr"] == cost
    assert row["subsidy_inr"] == subsidy
    assert row["annual_bill_savings_inr"] == pytest.approx(12 * monthly_savings)
    assert row["annual_export_inr"] == pytest.approx(12 * monthly_export)
    assert row["payback_years"] == pytest.approx((cost - subsidy) / (12 * (monthly_savings + monthly_export)))
    assert capital_cost(size, "commercial", True, CFG)[1] == 0


@pytest.mark.parametrize(
    "use,eligibility,status",
    [
        ("commercial", True, "requires_non_domestic_tariff"),
        ("unknown", True, "assessed"),
        (pd.NA, True, "assessed"),
        ("residential", pd.NA, "assessed"),
    ],
)
def test_account_evidence(use, eligibility, status):
    roof = SimpleNamespace(
        building_id="a", capacity_kwp=1, capacity_ceiling_kwp=2, building_use=use, cfa_eligible=eligibility
    )
    row = assess(roof, CFG["payback"]["scenario"][0], [100] * 12, CFG)
    assert row["status"] == status
    assert row["subsidy_inr"] == 0
    if use is not pd.NA and use == "commercial":
        assert row["payback_years"] is None
        assert row["tariff_assumption"] == "inapplicable"


def test_zero_bill_surplus_only():
    roof = SimpleNamespace(building_id="a", capacity_kwp=float("nan"), capacity_ceiling_kwp=2)
    zero = next(case for case in CFG["payback"]["scenario"] if case["name"] == "low_zero_bill")
    row = assess(roof, zero, [120] * 12, CFG)
    assert (row["sizing_basis"], row["status"]) == ("unobstructed_ceiling", "ceiling_only")
    assert row["annual_bill_savings_inr"] == 0
    assert row["annual_export_inr"] == pytest.approx(20 * 12 * 2.57)


def test_ranking_and_conditional_rows():
    roofs = pd.DataFrame(
        {
            "building_id": list("abcde"),
            "capacity_kwp": [1, 2, None, 0.5, 9],
            "capacity_ceiling_kwp": [2, 3, 4, 1, 10],
        }
    )
    rows = scenarios(roofs, [100] * 12, CFG)
    medium = rows[rows.scenario == "medium"].set_index("building_id")
    assert medium.subsidy_inr.eq(0).all()
    assert medium.loc["e", "scenario_system_kwp"] == 2
    assert medium.payback_rank.tolist() == [1, 2, pd.NA, pd.NA, 2]
    assert medium.loc["c", "status"] == "ceiling_only"
    assert medium.loc["d", "status"] == "unsuitable"
    zero = rows[rows.scenario == "low_zero_bill"]
    assert zero.payback_years.isna().all()


def test_monthly_surplus_is_settled_before_annual_sum():
    roof = SimpleNamespace(building_id="a", capacity_kwp=1, capacity_ceiling_kwp=2)
    case = {"name": "seasonal", "monthly_kwh": 100, "target_kwp": 1}
    row = assess(roof, case, [0, 200] * 6, CFG)
    assert row["annual_export_inr"] == pytest.approx(6 * 100 * 2.57)
    assert row["annual_bill_savings_inr"] == pytest.approx(6 * (352.50 - 70))
