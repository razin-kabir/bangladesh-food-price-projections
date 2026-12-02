"""Reproduce the published Aug 2022 - Jan 2023 projections (Tables 2 and 3 of the report).

The live projection is the method exactly as in method.py. The one workbook detail
reproduced here is the inflation used in the Jul 2021 re-run that sets the 90%
band: Aug-Dec 2021 used calendar-2021 food inflation (Dec 2021 / Dec 2020), and
Jan 2022 used the Jul 2022 / Jul 2021 rate. Neither was known in July 2021. The
backtests in evaluate.py use the rate known at the time instead.
"""
import pandas as pd

from . import data
from .method import Forecast, finish, monthly_inflation, project, ramadan_factor, seasonal_factors

M = lambda s: pd.Period(s, "M")  # noqa: E731
ORIGIN = M("2022-07")


def workbook_rerun_inflation(cpi: pd.Series) -> dict:
    y2021 = (cpi[M("2021-12")] / cpi[M("2020-12")]) ** (1 / 12)
    jul2022 = (cpi[M("2022-07")] / cpi[M("2021-07")]) ** (1 / 12)
    months = pd.period_range("2021-08", "2022-01", freq="M")
    return {m: (jul2022 if m.year == 2022 else y2021) for m in months}


def published_forecast(series: str) -> Forecast:
    p, cpi, w = data.compiled_prices()[series], data.workbook_cpi(), data.ramadan_weights()
    sf = seasonal_factors(p, ORIGIN)
    rf = ramadan_factor(p, ORIGIN, w)  # no Ramadan month in Aug-Jan, so unused
    proj = project(p[ORIGIN], ORIGIN, sf, monthly_inflation(cpi, ORIGIN), rf, w)
    o2 = ORIGIN - 12
    rerun = project(p[o2], o2, sf, workbook_rerun_inflation(cpi), ramadan_factor(p, o2, w), w)
    return finish(ORIGIN, proj, rerun, p)


def report_tables() -> pd.DataFrame:
    """One row per commodity: the columns of Tables 2 and 3."""
    p, cpi = data.compiled_prices(), data.workbook_cpi()
    deflator = cpi[M("2022-01")] / cpi[M("2021-08")]  # the workbook used this for both years
    rows = []
    for s in data.SERIES:
        f = published_forecast(s)
        t = f.table
        aug, jan = t.projected[M("2022-08")], t.projected[M("2023-01")]
        avg = t.projected.mean()
        prev = p[s][M("2022-01")] / p[s][M("2021-08")]
        rows.append({
            "series": s, "commodity": data.LABELS[s],
            "jul_2021": p[s][M("2021-07")], "aug_2021": p[s][M("2021-08")], "jan_2022": p[s][M("2022-01")],
            "pct_aug21_jan22": prev - 1, "real_pct_aug21_jan22": prev / deflator - 1,
            "jul_2022": p[s][ORIGIN], "proj_aug_2022": aug, "proj_jan_2023": jan,
            "proj_pct_aug22_jan23": jan / aug - 1, "proj_real_pct_aug22_jan23": jan / aug / deflator - 1,
            "proj_avg_aug22_jan23": avg, "lower_90": avg - 1.645 * f.rmse, "upper_90": avg + 1.645 * f.rmse,
            "mse_aug21_jan22": f.rmse ** 2,
        })
    return pd.DataFrame(rows)
