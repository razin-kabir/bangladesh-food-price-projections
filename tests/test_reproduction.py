"""The Python port must reproduce the published workbook to floating-point precision."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fpp import data  # noqa: E402
from fpp.report import published_forecast, report_tables  # noqa: E402

WB = data.workbook_projections()


@pytest.mark.parametrize("series", data.SERIES)
def test_published_projection_and_band(series):
    f = published_forecast(series)
    ref = WB[(WB.series == series) & (WB.run == "published_jul2022")].set_index("month").iloc[1:]
    for col in ("projected", "lower", "upper"):
        np.testing.assert_allclose(f.table[col].values, ref[col].values, rtol=1e-12)


@pytest.mark.parametrize("series", data.SERIES)
def test_rerun_from_july_2021(series):
    f = published_forecast(series)
    ref = WB[(WB.series == series) & (WB.run == "rerun_jul2021")].set_index("month").iloc[1:]
    np.testing.assert_allclose(f.rerun.values, ref.projected.values, rtol=1e-12)


def test_table_values_match_the_report():
    """Spot-check against the rounded numbers printed in Tables 2 and 3."""
    t = report_tables().set_index("series")
    printed = {  # proj Aug 22, proj Jan 23, avg, lower, upper (Tables 2-3)
        "rice_coarse": (42.4, 43.7, 43.0, 39.8, 46.3),
        "rice_medium": (50.8, 52.6, 51.9, 49.0, 54.7),
        "wheat_red": (36.4, 37.9, 37.2, 35.0, 39.4),
        "lentil_masur": (79.9, 82.1, 81.2, 55.1, 107.3),
        "onion_local": (37.8, 30.8, 37.9, 25.7, 50.2),
        "oil_soybean": (196.1, 206.9, 200.0, 162.8, 237.2),
    }
    cols = ["proj_aug_2022", "proj_jan_2023", "proj_avg_aug22_jan23", "lower_90", "upper_90"]
    for s, vals in printed.items():
        assert t.loc[s, cols].round(1).tolist() == list(vals), s


def test_dam_matches_workbook_jan_jul_2022():
    """The DAM extract (with the rice season rule) matches the workbook's 2022 prices."""
    a = data.compiled_prices().loc["2022-01":"2022-07"]
    b = data.dam_prices()[data.SERIES].loc["2022-01":"2022-07"]
    assert (a - b).abs().max().max() < 1e-3


def test_bbs_cpi_moves_with_workbook_cpi():
    """Month-on-month changes agree from 2013 to Jul 2022, so the splice is exact."""
    old = data.workbook_cpi()
    new = data._read("food_cpi_bbs_2021-22_base.csv")["food_cpi"]
    a, b = (old / old.shift(1)).loc["2013-08":"2022-07"], (new / new.shift(1)).loc["2013-08":"2022-07"]
    assert (a - b).abs().max() < 1e-12
    cpi = data.food_cpi()
    yoy = cpi / cpi.shift(12) - 1
    assert round(yoy[pd.Period("2022-08", "M")] * 100, 2) == 9.94  # BBS food inflation, Aug 2022

