import geopandas as gpd
from shapely.geometry import Polygon, box

from solarscan.footprints import clean


def test_clean_preserves_distinct_neighbors_and_accounts_for_each_input():
    ward = box(0, 0, 10, 10)
    geometries = [
        box(-1, 0, 4, 4),
        box(0, 0, 4.1, 4),
        box(3, 0, 7, 4),
        box(9.9, 9.9, 11, 11),
        box(10, 1, 11, 2),
        Polygon([(1, 5), (4, 8), (4, 5), (1, 8), (1, 5)]),
    ]
    frame = gpd.GeoDataFrame(geometry=geometries, crs=32644)
    result, counts = clean(frame, ward, {"minimum_area_m2": 1, "duplicate_iou": 0.9, "quadkey": "test"})
    assert counts == {
        "bbox_candidates": 6,
        "invalid_repaired": 1,
        "empty_after_repair": 0,
        "outside_or_touching": 1,
        "clipped": 2,
        "slivers_removed": 1,
        "duplicates_removed": 1,
        "retained": 3,
    }
    assert result.geometry.is_valid.all()
    assert result.geometry.covered_by(ward).all()
    assert set(result.building_id) == {"ms-test-1", "ms-test-2", "ms-test-5"}
