import pandas as pd

from solarscan.generation import building_generation


def test_calibration_and_weather_bounds():
    roofs = pd.DataFrame({"usable_m2": [float("nan"), 0., 20.],
                          "unshaded_inset_m2": [30., 0., 30.]})
    result = building_generation(roofs, [90, 110], 10, 0.5)
    assert result.annual_kwh_low.tolist() == [0, 0, 180]
    assert pd.isna(result.annual_kwh_expected[0])
    assert result.annual_kwh_expected[1:].tolist() == [0, 200]
    assert result.annual_kwh_high.tolist() == [330, 0, 220]
    assert result.avoided_kg_co2_high.tolist() == [165, 0, 110]
