"""Reproduce the report's tables, score the published projections, and run both backtests.

Writes the CSVs in results/.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from fpp import data, evaluate  # noqa: E402
from fpp.report import report_tables  # noqa: E402

OUT = ROOT / "results"


def save(df: pd.DataFrame, name: str) -> None:
    df = df.copy()
    for c in df.columns:
        if isinstance(df[c].dtype, pd.PeriodDtype):
            df[c] = df[c].astype(str)
    df.to_csv(OUT / name, index=False, float_format="%.4f")
    print(f"wrote results/{name} ({len(df)} rows)")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    save(report_tables(), "report_tables_2_3.csv")

    pub = evaluate.score_published()
    pub.insert(1, "commodity", pub.series.map(data.LABELS))
    save(pub, "published_projections_vs_actual.csv")

    bts = [evaluate.backtest(p) for p in evaluate.PERIODS]
    save(pd.concat(bts), "backtest_projections.csv")
    save(pd.concat([evaluate.summarise(b) for b in bts]), "backtest_summary.csv")
    save(pd.concat([evaluate.coverage_by_horizon(b) for b in bts]), "backtest_coverage_by_horizon.csv")


if __name__ == "__main__":
    main()
