import pandas as pd
import pytest

from solarscan.validation import metrics


def test_gross_area_metrics_with_reserve_and_nonresponse():
    pairs = pd.DataFrame(
        {
            "purpose": ["validation"] * 3 + ["calibration"],
            "assigned_id": list("abcd"),
            "reserve_id": list("ABCD"),
        }
    )
    sheet = pd.DataFrame(
        {
            "assigned_id": list("abc"),
            "building_id": ["a", "B", "c"],
            "notes": ["", "Access denied", ""],
            "measured_roof_m2": [10, 40, None],
        }
    )
    areas = pd.Series({"a": 14, "B": 32})
    result = metrics(sheet, pairs, areas, 2)
    assert result == {
        "measured": 2,
        "unmeasured": 1,
        "measured_reserves": 1,
        "mae_m2": 6,
        "mape_percent": pytest.approx(30),
        "bias_m2": -2,
    }
    with pytest.raises(ValueError, match="required"):
        metrics(sheet, pairs, areas, 3)
    with pytest.raises(ValueError, match="paired validation"):
        metrics(sheet.assign(building_id=["a", "D", "c"]), pairs, areas, 2)
    with pytest.raises(ValueError, match="positive"):
        metrics(sheet.assign(measured_roof_m2=[10, 0, None]), pairs, areas, 2)
