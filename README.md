# Bangladesh food price projections, checked against what happened

In July 2022 we projected six months of wholesale prices for ten foods in Bangladesh (rice, wheat,
pulses, onions and edible oils). We used a spreadsheet method that we were teaching to officials
of the Ministry of Food. The projections and the method are published in

> Dorosh, P., S. Mustafa, R.I. Kabir, and N.A. Shaima. 2024. *Foresight for Food Markets:
> Developing and implementing market forecasting methods/models.* Integrated Food Policy Research
> Program (IFPRP) Working Paper 13. International Food Policy Research Institute.
> <https://hdl.handle.net/10568/149088>

This repository ports the method to Python and reproduces the published projections exactly. It
then checks them against the prices that followed and re-runs the method from every month since
2008. The port and the evaluation are my own follow-up work; they are not an IFPRI publication.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/aug2022_projection_dark.png">
  <img src="figures/aug2022_projection_light.png" alt="Two line charts of wholesale prices in taka per kg, January 2021 to June 2023, each with the projection published in August 2022, and its 90% band. Coarse rice stayed inside the band in all six months and averaged 3% above the projection. Red wheat rose from 36 taka in July 2022 to 49 taka by December, above the band in five of the six months and 20% above the projection on average." width="860">
</picture>

## What it shows

**1. The Python code matches the workbook exactly.** For all ten foods, the port reproduces the
projections and 90% bands in the working paper's Tables 2 and 3 to floating-point precision
(`tests/`).

**2. The August 2022 projections held for most foods, but not for wheat.** Actual prices fell
inside the 90% band in 48 of the 60 food-months. Wheat left the band in September 2022 and kept
rising, to 30–39% above the projection by December. Soybean oil came in 14% below the projection in
the first month and stayed there. The method builds on seasonal patterns and the past year's
general inflation, so it has no way to anticipate shocks like these.

| Food | Months inside the band | Average gap from projection | Largest gap |
|---|:-:|--:|--:|
| Coarse rice | 6 of 6 | +3.2% | 5.9% |
| Medium rice | 5 of 6 | +3.2% | 5.8% |
| Wheat (red) | 1 of 6 | +20.0% | 32.8% |
| Wheat (white) | 1 of 6 | +24.5% | 39.4% |
| Pulses (khesari) | 6 of 6 | +6.9% | 10.8% |
| Pulses (masur) | 6 of 6 | +6.4% | 11.0% |
| Onions (local) | 6 of 6 | −5.6% | 8.1% |
| Onions (imported) | 6 of 6 | −14.3% | 22.8% |
| Soybean oil | 5 of 6 | −15.4% | 19.1% |
| Mustard oil | 6 of 6 | −0.7% | 1.1% |

The gap is the actual price relative to the projection; + means prices came in higher.
[`figures/all_commodities_light.png`](figures/all_commodities_light.png) plots all ten.

**3. The 90% band is too narrow beyond the first month or two.** I re-ran the method from every
month from January 2008 to January 2022, using only the data available at the time: 1,690
six-month projections, or 10,140 projected prices. Prices fell inside the band 90% of the time one
month ahead, but only 58% of the time six months ahead. Projections made after the report (from
August 2022 to September 2024, 260 projections) show the same pattern.

| Months ahead | 1 | 2 | 3 | 4 | 5 | 6 |
|---|--:|--:|--:|--:|--:|--:|
| Made 2008–2022 | 90% | 81% | 76% | 69% | 63% | 58% |
| Made Aug 2022–Sep 2024 | 88% | 82% | 77% | 70% | 67% | 62% |

The reason is that the band has the same width at every horizon. That width comes from one
six-month re-run of the method a year earlier, while errors keep growing the further ahead the
projection goes.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/backtest_coverage_dark.png">
  <img src="figures/backtest_coverage_light.png" alt="Line chart: share of actual prices inside the 90% band by months ahead. For projections made 2008–2022 it falls from 90% at one month to 58% at six months; for projections made August 2022 to September 2024 it falls from 88% to 62%. The 90% target is marked." width="600">
</picture>

**4. The seasonal adjustment pays off mainly for onions.** On average, the projections were about
as accurate as simply assuming that the last observed price stays the same ("no change"). Onions,
with their strong harvest cycle, are the exception. After 2022, the projections ran high for most
staples: they carried forward food inflation of about 8–14% a year while many prices levelled
off. This made them less accurate than no change for wheat, masur, both oils and, slightly,
medium rice.

| Food | Mean absolute error, 2008–2022: method | 2008–2022: no change | Aug 2022–Sep 2024: method | Aug 2022–Sep 2024: no change |
|---|--:|--:|--:|--:|
| Coarse rice | 8.3% | 8.1% | 2.6% | 2.6% |
| Medium rice | 7.3% | 7.1% | 3.2% | 2.8% |
| Wheat (red) | 6.7% | 6.8% | 7.8% | 5.9% |
| Wheat (white) | 6.7% | 7.0% | 8.4% | 6.9% |
| Pulses (khesari) | 11.9% | 11.6% | 6.7% | 7.3% |
| Pulses (masur) | 9.1% | 9.3% | 5.7% | 4.4% |
| Onions (local) | 32.4% | 42.0% | 30.2% | 41.7% |
| Onions (imported) | 32.4% | 41.8% | 33.7% | 38.0% |
| Soybean oil | 6.7% | 6.5% | 4.7% | 3.3% |
| Mustard oil | 3.5% | 3.2% | 5.1% | 3.2% |

Averaged over all six months ahead. Full results, including errors by horizon, are in
[`results/backtest_summary.csv`](results/backtest_summary.csv).

## The method

Each month's projected price is the previous month's price (actual or projected), times a seasonal
factor, monthly inflation and, in Ramadan months, a Ramadan factor:

```
PP(t) = P(t-1) × sf(t) / sf(t-1) × inf × RF(t)
```

- **Seasonal factor `sf`:** the average, for each calendar month, of the price divided by its
  six-month centred moving average (months t−3 to t+2). It uses data from July 2003 to two
  months before the projection starts.
- **Inflation `inf`:** the past twelve months' food CPI inflation, converted to a monthly rate.
  In July 2022 this was 8.2% a year, or 0.66% a month.
- **Ramadan factor `RF`:** the average month-on-month price change in past Ramadan months. Each
  month is weighted 1 if Ramadan fell within it, or 0.5 if Ramadan spanned two months.
- **90% band:** the method is re-run from twelve months before the projection start. The band
  is ±1.645 times the root mean squared error of that re-run's six months, and has the same
  width at every horizon.

The code is in [`fpp/method.py`](fpp/method.py).

## Data

| File | What it holds |
|---|---|
| [`data/prices_wholesale_2003-2022.csv`](data/prices_wholesale_2003-2022.csv) | the ten price series, Taka/kg, Jan 2003 – Jul 2022, as compiled in the projection workbook |
| [`data/prices_wholesale_dam_2022-2025.csv`](data/prices_wholesale_dam_2022-2025.csv) | the same series from DAM, Jan 2022 – Mar 2025, plus separate Aman and Boro rice prices |
| [`data/food_cpi_2003-2022.csv`](data/food_cpi_2003-2022.csv) | national food CPI used by the workbook (2005-06 = 100) |
| [`data/food_cpi_bbs_2021-22_base.csv`](data/food_cpi_bbs_2021-22_base.csv) | BBS national food CPI, 2021-22 = 100, Jul 2012 – Apr 2026 |
| [`data/ramadan_weights.csv`](data/ramadan_weights.csv) | Ramadan month weights, 2003–2025 |
| [`data/workbook_projections.csv`](data/workbook_projections.csv) | the workbook's published projections and bands, and its Jul 2021 re-run, at full precision |

All prices are national average wholesale prices from the Department of Agricultural Marketing
(DAM), converted from Taka per quintal to Taka per kg. The CSVs were built from the original files
by [`scripts/extract_sources.py`](scripts/extract_sources.py), which documents each step. The
source workbooks themselves are not distributed.

**Rice seasons.** DAM reports a separate price for each rice season (Aman, Boro and Aus) and grade.
From June 2019, the workbook's series uses the Aman price from December to March and the Boro price
from April to November. I extend the series with the same rule and keep the earlier compiled
series as it is. Fine rice is not included. Switching seasons can move the series on its own. For
example, the 3.7% fall in medium rice from November to December 2022 is the switch from the Boro
to the Aman price. Using the Boro price instead, December 2022 would fall outside the band.

**CPI after July 2022.** The workbook's CPI ends in July 2022. I extend it with the BBS food index
on the 2021-22 base, chained at July 2022. The two series have identical month-on-month changes
from 2013 to July 2022, so the extension keeps the official food inflation rates (this is checked in
`tests/`).

**Ramadan 2023–2025.** These weights were added using the workbook's rule.

## Differences from the workbook

- **Inflation in the re-run behind the band.** In the July 2021 re-run, the workbook used
  inflation rates that weren't yet known in July 2021: calendar-2021 food inflation for August
  to December 2021, and the July 2022 rate for January 2022.
  [`fpp/report.py`](fpp/report.py) copies this to reproduce the published band. The backtests use
  the rate known at the time.
- **Ramadan factor.** The workbook computes the Ramadan factor from the first food on each sheet
  and applies it to both. Here, each food uses its own prices. The August 2022 projection and its
  re-run contain no Ramadan month, so the difference doesn't affect the reproduction.

## Reproduce

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync --frozen
uv run python scripts/run_analysis.py   # writes results/*.csv
uv run python scripts/make_figures.py   # writes figures/*_{light,dark}.png
uv run pytest                           # checks the port against the workbook
```

`scripts/extract_sources.py` rebuilds `data/` but needs the original source files, which are not
included.

| Path | Contents |
|---|---|
| `fpp/method.py` | the projection method and its 90% band |
| `fpp/report.py` | the August 2022 run, with the workbook's re-run inflation |
| `fpp/evaluate.py` | scoring against actual prices and the two backtests |
| `fpp/data.py` | loaders for `data/`, the rice series, and the CPI splice |

Results:

| File | What it holds |
|---|---|
| [`results/published_projections_vs_actual.csv`](results/published_projections_vs_actual.csv) | the August 2022 projections, their band, and the actual prices |
| [`results/backtest_projections.csv`](results/backtest_projections.csv) | every backtest projection in both periods, with its band, the error and the no-change price |
| [`results/backtest_summary.csv`](results/backtest_summary.csv) | band coverage and average errors, by period and food |
| [`results/backtest_coverage_by_horizon.csv`](results/backtest_coverage_by_horizon.csv) | band coverage by period and months ahead |
| [`results/report_tables_2_3.csv`](results/report_tables_2_3.csv) | Tables 2 and 3 of the working paper, recomputed |

The figures use the [Public Sans](https://github.com/uswds/public-sans) font (bundled in `fonts/`)
and the colours of [razinkabir.com](https://razinkabir.com), in light and dark versions.

## License

- **Code:** [MIT](LICENSE).
- **Font:** Public Sans is under the [SIL Open Font License](fonts/OFL.txt).
- **Data:** the prices come from DAM and the CPI from the Bangladesh Bureau of Statistics. The
  projections in `data/workbook_projections.csv` are those published in Working Paper 13; please
  cite it when you use them (see [`CITATION.cff`](CITATION.cff)).
