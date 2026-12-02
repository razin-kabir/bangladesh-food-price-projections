"""Build the CSVs in data/ from the original working files.

The source files are not distributed. They are the IFPRP projection workbook
(Price Projections_2022_Final.xlsx, Aug 2022), yearly extracts of the Department
of Agricultural Marketing (DAM) price database (DAM_price_data_YYYY.xlsx), and a
compilation of the Bangladesh Bureau of Statistics consumer price index on its
2021-22 base (bbs_cpi_2021-22.xlsx).
This script documents exactly how each CSV was made. It copies cell values only,
so no workbook metadata, comments or links end up in the repository.

    uv run python scripts/extract_sources.py WORKBOOK.xlsx DAM_DIR BBS_CPI.xlsx
"""
import sys
from datetime import date
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.utils import column_index_from_string as col

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

# Projection sheets of the workbook, Aug 2022 - Jan 2023 round. Row 3 is Jan 2003,
# row 237 is Jul 2022 (the last actual price), rows 238-243 are Aug 2022 - Jan 2023.
# Rows 225-231 hold the same method re-run from Jul 2021, used for the 90% band.
SHEET = "{} Proj 6MA (Aug22-Jan23)"
SERIES = {
    # id:             (sheet,    price, projected, lower, upper)
    "rice_coarse":    ("Rice",   "C", "Q", "U", "V"),
    "rice_medium":    ("Rice",   "D", "R", "W", "X"),
    "wheat_red":      ("Wheat",  "C", "AA", "AI", "AJ"),
    "wheat_white":    ("Wheat",  "D", "AB", "AK", "AL"),
    "lentil_khesari": ("Pulses", "C", "Q", "U", "V"),
    "lentil_masur":   ("Pulses", "D", "R", "W", "X"),
    "onion_local":    ("Onions", "C", "Q", "U", "V"),
    "onion_imported": ("Onions", "D", "R", "W", "X"),
    "oil_soybean":    ("Oil",    "C", "Q", "U", "V"),
    "oil_mustard":    ("Oil",    "D", "R", "W", "X"),
}
# DAM commodity and variety for each series (all national average wholesale prices,
# reported in BDT per quintal). Rice is handled by the season rule below.
DAM = {
    "wheat_red": ("Wheat", "Red"), "wheat_white": ("Wheat", "White"),
    "lentil_khesari": ("Pulses", "Khesari"), "lentil_masur": ("Pulses", "Masur"),
    "onion_local": ("Spices", "Onion Local"), "onion_imported": ("Spices", "Onion Import"),
    "oil_soybean": ("Oil", "Soyabean"), "oil_mustard": ("Oil", "Mustard"),
}
FIRST_ROW, LAST_ROW = 3, 237


def rice_season(month: pd.Timestamp) -> str:
    """Season whose price the compiled rice series uses (from June 2019 onwards)."""
    return "Aman" if month.month in (12, 1, 2, 3) else "Boro"


def month_of(row: int) -> pd.Timestamp:
    k = row - FIRST_ROW
    return pd.Timestamp(2003 + k // 12, k % 12 + 1, 1)


def from_workbook(path: Path) -> None:
    wb = openpyxl.load_workbook(path, data_only=True, read_only=False)
    rows = range(FIRST_ROW, LAST_ROW + 1)
    months = [month_of(r) for r in rows]

    prices = pd.DataFrame({"month": months})
    for sid, (sheet, pcol, *_) in SERIES.items():
        ws = wb[SHEET.format(sheet)]
        assert ws.cell(FIRST_ROW, 2).value.date() == date(2003, 1, 1)
        assert ws.cell(LAST_ROW, 2).value.date() == date(2022, 7, 1)
        prices[sid] = [ws.cell(r, col(pcol)).value for r in rows]
    assert prices.drop(columns="month").notna().all().all(), "gap in a price series"
    prices["month"] = prices.month.dt.strftime("%Y-%m")
    prices.to_csv(DATA / "prices_wholesale_2003-2022.csv", index=False)

    rice = wb[SHEET.format("Rice")]
    cpi = pd.DataFrame({"month": [m.strftime("%Y-%m") for m in months],
                        "food_cpi": [rice.cell(r, col("E")).value for r in rows]})
    assert cpi.food_cpi.notna().all()
    cpi.to_csv(DATA / "food_cpi_2003-2022.csv", index=False)

    # Ramadan month weights used by the workbook (column N): 1 if Ramadan fell within
    # one calendar month, 0.5 in each of two months otherwise. 2023-2025 added here
    # with the same rule (Ramadan 2023: 23 Mar-21 Apr; 2024: 11 Mar-9 Apr; 2025: 2-30 Mar).
    ram = [(month_of(r).strftime("%Y-%m"), rice.cell(r, col("N")).value, "workbook")
           for r in rows if rice.cell(r, col("N")).value not in (None, "")]
    ram += [("2023-03", 0.5, "added"), ("2023-04", 0.5, "added"),
            ("2024-03", 0.5, "added"), ("2024-04", 0.5, "added"), ("2025-03", 1.0, "added")]
    pd.DataFrame(ram, columns=["month", "weight", "source"]).to_csv(DATA / "ramadan_weights.csv", index=False)

    # The published projections (Tables 2-3 of the report) at full precision, plus the
    # Jul 2021 re-run behind the 90% band. Used by tests/ to check the Python port.
    out = []
    for sid, (sheet, _, pcol, lcol, ucol) in SERIES.items():
        ws = wb[SHEET.format(sheet)]
        for r in range(225, 232):
            out.append((sid, "rerun_jul2021", month_of(r).strftime("%Y-%m"),
                        ws.cell(r, col(pcol)).value, None, None))
        for r in range(237, 244):
            out.append((sid, "published_jul2022", month_of(r).strftime("%Y-%m"),
                        ws.cell(r, col(pcol)).value, ws.cell(r, col(lcol)).value, ws.cell(r, col(ucol)).value))
    pd.DataFrame(out, columns=["series", "run", "month", "projected", "lower", "upper"]).to_csv(
        DATA / "workbook_projections.csv", index=False)


def from_dam(dam_dir: Path) -> None:
    files = sorted(dam_dir.glob("DAM_price_data_*.xlsx"))
    df = pd.concat([pd.read_excel(f) for f in files], ignore_index=True)
    df.columns = ["commodity", "variety", "month", "year", "price_type", "price", "unit"]
    df = df[df.price_type == "Wholesale"]
    assert (df.unit[df.commodity.isin([c for c, _ in DAM.values()] + ["Rice Aman", "Rice Boro"])]
            == "BDT/quintal").all()
    df["bdt_kg"] = df.price / 100
    wide = df.pivot_table(index="month", columns=["commodity", "variety"], values="bdt_kg", aggfunc="first")
    out = pd.DataFrame(index=wide.index)
    for grade in ("Coarse", "Medium"):
        g = grade.lower()
        out[f"rice_{g}_aman"] = wide[("Rice Aman", grade)]
        out[f"rice_{g}_boro"] = wide[("Rice Boro", grade)]
        out[f"rice_{g}"] = [wide.loc[m, (f"Rice {rice_season(m)}", grade)] for m in wide.index]
    for sid, key in DAM.items():
        out[sid] = wide[key]
    cols = list(SERIES) + [c for c in out.columns if c.endswith(("_aman", "_boro"))]
    out = out[cols]
    assert out.notna().all().all(), "gap in a DAM series"
    out.index = out.index.strftime("%Y-%m")
    out.index.name = "month"
    out.to_csv(DATA / "prices_wholesale_dam_2022-2025.csv")


def from_bbs_cpi(path: Path) -> None:
    """National food CPI, base 2021-22 = 100 (BBS), used to extend the workbook's CPI."""
    b = pd.read_excel(path)
    assert (b["Base year"] == "2021-22").all()
    out = pd.DataFrame({"month": pd.to_datetime(b.Month).dt.strftime("%Y-%m"),
                        "food_cpi": b["CPI - National, Food"]})
    assert out.food_cpi.notna().all()
    out.to_csv(DATA / "food_cpi_bbs_2021-22_base.csv", index=False)


if __name__ == "__main__":
    from_workbook(Path(sys.argv[1]))
    from_dam(Path(sys.argv[2]))
    from_bbs_cpi(Path(sys.argv[3]))
    print("wrote", *sorted(p.name for p in DATA.glob("*.csv")))
