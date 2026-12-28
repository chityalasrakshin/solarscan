import numpy as np
import pandas as pd
import pytest
from shapely.geometry import Polygon, box

from solarscan.roofs import obstruction_fraction, shadow_areas, swept


def test_taller_eastern_neighbours_cast_overlapping_shadows():
    roofs = [box(0, 0, 10, 10), box(12, 0, 14, 10), box(14, 0, 16, 10)]
    interiors = [r.buffer(-1) for r in roofs]
    # First caster reaches x=4. Second reaches x=6 and adds no new shadow.
    areas = shadow_areas(roofs, interiors, [2, 10, 10], 90, 45)
    np.testing.assert_allclose(areas, [40, 0, 0])


def test_sweep_preserves_open_courtyard_and_concavity():
    ring = Polygon(box(0, 0, 10, 10).exterior.coords, [box(2, 2, 8, 8).exterior.coords])
    assert swept(ring, 1, 0).area == 110 - 30
    elbow = box(0, 0, 1, 3).union(box(0, 0, 3, 1))
    assert swept(elbow, 1, 0).area == 8


def test_calibration_rejects_unassigned_buildings_and_invalid_areas(tmp_path):
    path = tmp_path / "labels.csv"
    rows = pd.DataFrame(
        {"building_id": ["a", "b"], "measured_inset_m2": [10, 20], "obstructed_inset_m2": [2, 8]}
    )
    rows.to_csv(path, index=False)
    assert obstruction_fraction(path, {"a", "b"}) == pytest.approx(0.3)
    with pytest.raises(ValueError):
        obstruction_fraction(path, {"a", "c"})
    rows.loc[0, "obstructed_inset_m2"] = 12
    rows.to_csv(path, index=False)
    with pytest.raises(ValueError):
        obstruction_fraction(path, {"a", "b"})


def test_paired_reserve_requires_recorded_reason(tmp_path):
    path = tmp_path / "survey.csv"
    rows = pd.DataFrame(
        {
            "assigned_id": ["a"],
            "building_id": ["b"],
            "notes": ["access denied"],
            "measured_inset_m2": [10],
            "obstructed_inset_m2": [2],
        }
    )
    rows.to_csv(path, index=False)
    assert obstruction_fraction(path, {"a": "b"}) == pytest.approx(0.2)
    with pytest.raises(ValueError):
        obstruction_fraction(path, {"a": "c"})
    rows.assign(notes="").to_csv(path, index=False)
    with pytest.raises(ValueError):
        obstruction_fraction(path, {"a": "b"})
