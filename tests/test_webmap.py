import math

import pandas as pd

from solarscan.webmap import METRICS, summarize


def test_incomplete_full_roof_totals_do_not_hide_missing_buildings():
    roofs = pd.DataFrame({key: [1.5, 0, 2.25] for key in METRICS})
    roofs.loc[0, "capacity_kwp"] = math.nan
    totals = summarize(roofs)
    assert totals.pop("capacity_kwp") is None
    assert set(totals.values()) == {3.75}
