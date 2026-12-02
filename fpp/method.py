"""The IFPRP short-run price projection method.

Taught to Ministry of Food staff in July 2022 and used for the Aug 2022 - Jan 2023
projections in Dorosh, Mustafa, Kabir and Shaima (2024), IFPRP Working Paper 13,
chapters 3 and 5. Each month's projected price is last month's price times three
factors:

    P(t+1) = P(t) * sf(t+1) / sf(t) * inflation * RF(t+1)

- sf: seasonal factor of the calendar month. This is the average ratio of the price
  to its centred 6-month moving average, over all past years.
- inflation: monthly food inflation, (CPI now / CPI a year ago) ** (1/12).
- RF: Ramadan factor, used only in Ramadan months. This is the average
  month-on-month price change in past Ramadan months.

The 90% band is +/- 1.645 times the root mean squared error of the same method
re-run from the same month a year earlier, over the same six months.

Everything here follows the formulas of the original Excel workbook. The one
deliberate change is noted in ramadan_factor().
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

HORIZON = 6
Z90 = 1.645
INDEX_START = pd.Period("2003-07", "M")  # the workbook's seasonal index starts in July 2003


def centred_ma6(p: pd.Series) -> pd.Series:
    """Average of months t-3 to t+2: the workbook's 6-month moving average."""
    return p.rolling(6).mean().shift(-2)


def seasonal_factors(p: pd.Series, origin: pd.Period) -> pd.Series:
    """Seasonal factor for each calendar month (index 1-12), as known at `origin`.

    The price-to-moving-average ratio is averaged from Jul 2003 to two months before
    the origin, which is the last month whose moving average can be computed.
    """
    q = p.loc[:origin]
    ratio = (q / centred_ma6(q)).loc[INDEX_START: origin - 2]
    if ratio.isna().any():
        raise ValueError(f"gap in prices before {origin}")
    sf = ratio.groupby(ratio.index.month).mean()
    if len(sf) != 12:
        raise ValueError(f"fewer than 12 calendar months of history at {origin}")
    return sf


def monthly_inflation(cpi: pd.Series, origin: pd.Period) -> float:
    """Monthly inflation factor from the 12 months to `origin`."""
    return float((cpi[origin] / cpi[origin - 12]) ** (1 / 12))


def ramadan_factor(p: pd.Series, origin: pd.Period, weights: pd.Series) -> float:
    """Weighted average month-on-month price ratio in Ramadan months up to `origin`.

    Weights are 1 for a Ramadan within one calendar month, 0.5 for each of two
    months otherwise. The workbook computed this factor from the first series on each
    sheet (e.g. coarse rice) and applied it to both series on the sheet. Here each
    series uses its own prices. This only matters for projections that cover a
    Ramadan month, so it doesn't affect the published Aug 2022 - Jan 2023 numbers.
    """
    w = weights.loc[:origin]
    ratio = (p / p.shift(1)).reindex(w.index)
    return float((ratio * w).sum() / w.sum())


def project(p0: float, origin: pd.Period, sf: pd.Series, inflation, rf: float,
            weights: pd.Series, horizon: int = HORIZON) -> pd.Series:
    """Chain the projection forward from the price `p0` observed at `origin`.

    `inflation` is either one monthly factor or a mapping from month to factor
    (the workbook's re-run used calendar-year rates; see report.py).
    """
    out, price = {}, p0
    for h in range(1, horizon + 1):
        m = origin + h
        g = inflation[m] if hasattr(inflation, "__getitem__") else inflation
        price *= sf[m.month] / sf[(m - 1).month] * g
        if weights.get(m, 0) > 0:
            price *= rf
        out[m] = price
    return pd.Series(out, dtype=float)


@dataclass
class Forecast:
    origin: pd.Period
    table: pd.DataFrame   # month, projected, lower, upper
    rerun: pd.Series      # the method re-run from origin - 12
    rmse: float


def forecast(p: pd.Series, cpi: pd.Series, weights: pd.Series, origin: pd.Period,
             horizon: int = HORIZON) -> Forecast:
    """Projection and 90% band made with the data available at `origin`.

    The band comes from re-running the method from 12 months earlier. That re-run
    uses the seasonal factors known now (as the workbook did) and the inflation and
    Ramadan factor that were known then.
    """
    sf = seasonal_factors(p, origin)
    proj = project(p[origin], origin, sf, monthly_inflation(cpi, origin),
                   ramadan_factor(p, origin, weights), weights, horizon)
    o2 = origin - 12
    rerun = project(p[o2], o2, sf, monthly_inflation(cpi, o2),
                    ramadan_factor(p, o2, weights), weights, horizon)
    return finish(origin, proj, rerun, p)


def finish(origin, proj, rerun, p) -> Forecast:
    err = p.reindex(rerun.index) - rerun
    if err.isna().any():
        raise ValueError(f"missing actual prices for the re-run from {origin - 12}")
    rmse = float(np.sqrt((err ** 2).mean()))
    table = pd.DataFrame({"projected": proj, "lower": proj - Z90 * rmse, "upper": proj + Z90 * rmse})
    table.index.name = "month"
    return Forecast(origin, table, rerun, rmse)

