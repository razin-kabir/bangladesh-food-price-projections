"""Score projections against the prices that were later observed."""
import pandas as pd

from . import data
from .method import HORIZON, forecast
from .report import ORIGIN, published_forecast

# Origins for the two backtests. Each projection runs six months past its origin,
# so the last origin is six months before the end of the data.
PERIODS = {
    "2008-2022": pd.period_range("2008-01", "2022-01", freq="M"),  # workbook data only
    "2022-2025": pd.period_range("2022-08", "2024-09", freq="M"),  # made after the report
}


def _score(df: pd.DataFrame) -> pd.DataFrame:
    df["error_pct"] = (df.actual / df.projected - 1) * 100       # + means prices came in higher
    df["inside_band"] = (df.actual >= df.lower) & (df.actual <= df.upper)
    return df


def score_published() -> pd.DataFrame:
    """The published Aug 2022 - Jan 2023 projections against DAM prices."""
    actual = data.dam_prices()
    rows = []
    for s in data.SERIES:
        for m, r in published_forecast(s).table.iterrows():
            rows.append({"series": s, "month": m, "horizon": (m - ORIGIN).n,
                         "actual": actual.loc[m, s], **r.to_dict()})
    return _score(pd.DataFrame(rows))


def backtest(period: str) -> pd.DataFrame:
    """Re-run the method from every month in `period` and score each projection."""
    prices, cpi, w = data.prices(), data.food_cpi(), data.ramadan_weights()
    rows = []
    for s in data.SERIES:
        p = prices[s]
        for o in PERIODS[period]:
            f = forecast(p, cpi, w, o)
            for m, r in f.table.iterrows():
                rows.append({"series": s, "origin": o, "month": m, "horizon": (m - o).n,
                             "actual": p[m], "no_change": p[o], **r.to_dict()})
    df = _score(pd.DataFrame(rows))
    df.insert(0, "period", period)
    return df


def summarise(bt: pd.DataFrame) -> pd.DataFrame:
    """Coverage of the 90% band and average error, by series, for one backtest."""
    def stats(g):
        ape = (g.actual / g.projected - 1).abs()
        ape_naive = (g.actual / g.no_change - 1).abs()
        return pd.Series({
            "projections": g.origin.nunique(),
            "inside_band_pct": 100 * g.inside_band.mean(),
            "inside_band_h1_pct": 100 * g.inside_band[g.horizon == 1].mean(),
            "inside_band_h6_pct": 100 * g.inside_band[g.horizon == HORIZON].mean(),
            "mean_abs_error_pct": 100 * ape.mean(),
            "mean_abs_error_h6_pct": 100 * ape[g.horizon == HORIZON].mean(),
            "mean_error_pct": g.error_pct.mean(),
            "no_change_mean_abs_error_pct": 100 * ape_naive.mean(),
        })
    out = bt.groupby(["period", "series"], sort=False).apply(stats, include_groups=False).reset_index()
    out.insert(2, "commodity", out.series.map(data.LABELS))
    return out


def coverage_by_horizon(bt: pd.DataFrame) -> pd.DataFrame:
    return (bt.groupby(["period", "horizon"]).inside_band.mean().mul(100)
            .rename("inside_band_pct").reset_index())
