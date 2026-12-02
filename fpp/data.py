"""Loaders for the CSVs in data/. Every series is indexed by monthly pd.Period."""
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"

LABELS = {
    "rice_coarse": "Coarse rice",
    "rice_medium": "Medium rice",
    "wheat_red": "Wheat (red)",
    "wheat_white": "Wheat (white)",
    "lentil_khesari": "Pulses (khesari)",
    "lentil_masur": "Pulses (masur)",
    "onion_local": "Onions (local)",
    "onion_imported": "Onions (imported)",
    "oil_soybean": "Soybean oil",
    "oil_mustard": "Mustard oil",
}
SERIES = list(LABELS)
LAST_COMPILED = pd.Period("2022-07", "M")  # last month of the workbook's price data


def _read(name: str) -> pd.DataFrame:
    df = pd.read_csv(DATA / name)
    df.index = pd.PeriodIndex(df.pop("month"), freq="M")
    return df


def compiled_prices() -> pd.DataFrame:
    """National wholesale prices (BDT/kg), Jan 2003 - Jul 2022, as in the workbook."""
    return _read("prices_wholesale_2003-2022.csv")[SERIES]


def dam_prices() -> pd.DataFrame:
    """DAM national wholesale prices (BDT/kg), Jan 2022 - Mar 2025.

    Rice follows the workbook's rule: Aman prices in Dec-Mar, Boro in Apr-Nov.
    The season-specific columns (rice_*_aman, rice_*_boro) are kept for reference.
    """
    return _read("prices_wholesale_dam_2022-2025.csv")


def prices() -> pd.DataFrame:
    """The workbook's series to Jul 2022, extended with DAM prices from Aug 2022."""
    dam = dam_prices()[SERIES]
    return pd.concat([compiled_prices(), dam.loc[LAST_COMPILED + 1:]])


def workbook_cpi() -> pd.Series:
    """Food CPI, base 2005-06 = 100, spliced as in the workbook (Jan 2003 - Jul 2022)."""
    return _read("food_cpi_2003-2022.csv")["food_cpi"]


def food_cpi() -> pd.Series:
    """The workbook's food CPI, extended after Jul 2022 with the BBS index (2021-22 = 100).

    The two series have identical month-on-month changes from 2013 to Jul 2022
    (checked in tests/), so chaining them at Jul 2022 keeps the official food
    inflation rates. The level stays on the workbook's 2005-06 base.
    """
    old, new = workbook_cpi(), _read("food_cpi_bbs_2021-22_base.csv")["food_cpi"]
    ext = old[LAST_COMPILED] * new.loc[LAST_COMPILED + 1:] / new[LAST_COMPILED]
    return pd.concat([old, ext])


def ramadan_weights() -> pd.Series:
    return _read("ramadan_weights.csv")["weight"]


def workbook_projections() -> pd.DataFrame:
    df = pd.read_csv(DATA / "workbook_projections.csv")
    df["month"] = pd.PeriodIndex(df.month, freq="M")
    return df
