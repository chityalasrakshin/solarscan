import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from hypothesis import given
from hypothesis import strategies as st
from shapely.geometry import box

from solarscan import rebuild
from solarscan.exposure import horizon, integrate
from solarscan.generation import irradiance
from solarscan.inputs import ROOT, probes, read
from solarscan.payback import capital_cost
from solarscan.validation import metrics

CFG = rebuild.load(ROOT / "config/hyderabad.toml")


@given(st.floats(0, 100, allow_nan=False))
def test_subsidy_bounds(size):
    cost, cfa = capital_cost(size, "residential", True, CFG)
    assert 0 <= cfa <= min(cost, 78000)
    assert capital_cost(size, "unknown", True, CFG)[1] == 0


def test_horizon_wrap_and_diffuse():
    xy = np.array([[0.0, 0.0]])
    sky = horizon(xy, np.array([2]), [box(-2, 4, 2, 6), box(8, -2, 10, 2)], np.array([6, 4]), 6, 8)
    assert sky[:, 0] == pytest.approx([1, 0, 0, 0, 0, 0, 0, 0])
    assert integrate(
        sky, np.array([359, 0, 90]), np.array([20, 60, 15]), np.array([20, 30, 40]), 100
    ) == pytest.approx([0.2])
    owners, _ = probes([box(0, 0, 1, 1).buffer(-1), box(3, 4, 6, 7)], 3)
    assert owners.tolist() == [1] * 9


def test_horizontal_closure():
    frame = pd.DataFrame(
        {"ALLSKY_SFC_SW_DWN": [700, 450], "ALLSKY_SFC_SW_DNI": [300, 1000], "ALLSKY_SFC_SW_DIFF": [100, 0]},
        index=pd.date_range("2024-03-20 11:00", periods=2, freq="h", tz="UTC"),
    )
    _, poa, _ = irradiance({"latitude": 0, "longitude": 0, "azimuth_deg": 180}, frame)
    np.testing.assert_allclose(poa.poa_global, frame.ALLSKY_SFC_SW_DWN)


def test_bad_configuration(tmp_path):
    file = tmp_path / "bad.toml"
    file.write_text((ROOT / "config/hyderabad.toml").read_text().replace("32644", "4326"))
    with pytest.raises(ValueError, match="metric"):
        rebuild.load(file)
    with pytest.raises(ValueError, match="Checksum"):
        read(dict(CFG, inputs=dict(CFG["inputs"], sha256="bad")))


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("0.675", "nan"),
        ("2.57", "-2.57"),
        ("0.205", "0.99"),
        ("1.95", "-1.95"),
        ("target_kwp = 3", "target_kwp = 4"),
        ("height_grid = 3", "height_grid = 0"),
    ],
)
def test_guardrails(tmp_path, old, new):
    file = tmp_path / "invalid.toml"
    file.write_text((ROOT / "config/hyderabad.toml").read_text().replace(old, new))
    with pytest.raises(ValueError):
        rebuild.load(file)


def test_blank_survey():
    sheet = pd.read_csv(ROOT / "data/validation/hand_measurements_template.csv", dtype={"notes": "string"})
    reserves = pd.DataFrame(
        {"purpose": "validation", "assigned_id": sheet.building_id, "reserve_id": sheet.building_id}
    )
    with pytest.raises(ValueError, match="0 measured"):
        metrics(sheet, reserves, pd.Series(dtype=float), 20)


@pytest.mark.build
def test_rebuild(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["solarscan"])
    rebuild.main()
    out = ROOT / "web/data"
    golden = json.loads((Path(__file__).parent / "golden/ameerpet.json").read_bytes())
    summary = json.loads((out / "summary.json").read_bytes())
    assert sum(summary["monthlyYield"]) == pytest.approx(golden["yield"])
    assert len(summary["scenarios"]) == 4
    for case in summary["scenarios"]:
        stem = case["stem"]
        rows = pd.read_csv(out / f"{stem}.csv")
        assert len(rows) == summary["buildings"] == golden["buildings"]
        assert rows.building_id.is_unique and rows.estimate_basis.eq("provisional_RID").all()
        assert rows.height_defaulted.sum() == golden["defaults"]
        assert rows.payback_rank.count() == golden["ranked"]
        assert rows.annual_kwh_expected.between(rows.annual_kwh_low, rows.annual_kwh_high).all()
        assert rows.usable_m2.between(0, rows.inset_m2).all()
        assert rows.annual_shade_fraction.between(0, 1).all()
        assert rows.subsidy_inr.eq(0).all()
        assert rows.english.str.contains("Provisional").all()
        assert rows.telugu.str.contains("ప్రాథమిక").all()
        np.testing.assert_allclose(
            rows.avoided_kg_co2_expected, rows.annual_kwh_expected * CFG["grid"]["average_kg_co2_per_kwh"]
        )
        top = pd.read_csv(out / f"{stem}-top50.csv")
        assert list(top.building_id) == list(
            rows.sort_values(["payback_years", "building_id"]).head(50).building_id
        )
        for key in ("capacity_kwp", "annual_kwh_expected"):
            assert rows[key].sum() == pytest.approx(summary["totals"][key], rel=1e-10)
            assert rows[key].sum() == pytest.approx(golden[key])
        geo = json.loads((out / f"{stem}.geojson").read_bytes())
        assert [f["properties"]["building_id"] for f in geo["features"]] == list(rows.building_id)
