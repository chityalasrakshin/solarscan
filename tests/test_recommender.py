import re
from types import SimpleNamespace

import pytest

from solarscan.recommender import explain


@pytest.mark.parametrize(
    "status",
    [
        "assessed",
        "ceiling_only",
        "no_savings",
        "unsuitable",
        "requires_non_domestic_tariff",
    ],
)
@pytest.mark.parametrize("pending", [False, True])
def test_every_displayed_number(status, pending):
    if status in {"assessed", "ceiling_only"}:
        pending = status == "ceiling_only"
    row = SimpleNamespace(
        building_id="test",
        status=status,
        capacity_kwp=None if pending else 2.627,
        capacity_ceiling_kwp=4.984,
        sizing_basis="unobstructed_ceiling" if pending else "expected",
        monthly_load_kwh=205,
        scenario_system_kwp=1.718,
        scenario_annual_kwh=2153.8,
        benchmark_cost_inr=85421.2,
        subsidy_inr=32000,
        annual_bill_savings_inr=8135.7,
        annual_export_inr=437.8,
        payback_years=6.231,
        gruha_jyothi_zero_bill=False,
    )
    if status == "no_savings":
        row.annual_bill_savings_inr = row.annual_export_inr = 0
        row.payback_years = None
        row.gruha_jyothi_zero_bill = True
    capacity = row.capacity_ceiling_kwp if pending else row.capacity_kwp
    expected = [round(capacity, 2)]
    if status in {"assessed", "ceiling_only", "no_savings"}:
        expected.extend(
            [
                row.monthly_load_kwh,
                round(row.scenario_system_kwp, 2),
                round(row.scenario_annual_kwh),
                round(row.benchmark_cost_inr),
                row.subsidy_inr,
                round(row.annual_bill_savings_inr),
                round(row.annual_export_inr),
            ]
        )
        if row.payback_years is not None:
            expected.append(round(row.payback_years, 2))
    en, te = explain(row)
    for message in (en, te):
        assert [
            float(token.replace(",", "")) for token in re.findall(r"-?\d[\d,]*(?:\.\d+)?", message)
        ] == expected
    assert ("Gruha Jyothi" in en) == row.gruha_jyothi_zero_bill
    assert ("గృహజ్యోతి" in te) == row.gruha_jyothi_zero_bill
