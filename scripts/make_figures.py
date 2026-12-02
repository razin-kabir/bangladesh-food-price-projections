"""Draw the figures in figures/ (transparent PNGs in the light and dark colours of razinkabir.com).

- aug2022_projection_{theme}.png: the published projections for coarse rice and red wheat
  against what happened
- aug2022_projection_stacked_{theme}.png: the same two panels stacked, for narrow columns
  (used on razinkabir.com)
- all_commodities_{theme}.png: the same for all ten commodities
- backtest_coverage_{theme}.png: how often actual prices fell inside the 90% band, by
  months ahead

Reads results/backtest_coverage_by_horizon.csv, so run scripts/run_analysis.py first.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

from fpp import data, evaluate  # noqa: E402
from fpp.report import ORIGIN, published_forecast  # noqa: E402

OUT = ROOT / "figures"
for ttf in sorted((ROOT / "fonts").glob("*.ttf")):
    font_manager.fontManager.addfont(str(ttf))
plt.rcParams.update({"font.family": "Public Sans", "font.size": 10, "axes.unicode_minus": False})

# razinkabir.com tokens. Projection = site teal ("water"); actual = straw, one step darker in
# light mode for 3:1 contrast on the page. Pair checked for colour-vision separation.
THEMES = {
    "light": {"ink": "#15302E", "soft": "#4A5E5B", "grid": "#CFD9D5", "page": "#F2F5F3",
              "proj": "#2F6B7E", "actual": "#A86F00", "band": 0.16},
    "dark": {"ink": "#E4ECE8", "soft": "#9DB1AC", "grid": "#233936", "page": "#0E1D1C",
             "proj": "#86BCCB", "actual": "#D6A646", "band": 0.24},
}
SOURCE = ("Prices: national average wholesale, Department of Agricultural Marketing. Projections: "
          "Dorosh, Mustafa, Kabir & Shaima (2024), IFPRP Working Paper 13.")
START, END = pd.Period("2021-01", "M"), pd.Period("2023-06", "M")


def ts(idx):
    return pd.PeriodIndex(idx, freq="M").to_timestamp()


def style(ax, c):
    ax.set_facecolor("none")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(c["grid"])
    ax.tick_params(colors=c["soft"], labelsize=8.5, length=0)
    ax.grid(axis="y", color=c["grid"], lw=0.8)
    ax.set_axisbelow(True)


def verdict(score: pd.DataFrame) -> str:
    n = len(score)
    above = int((score.actual > score.upper).sum())
    below = int((score.actual < score.lower).sum())
    if above == below == 0:
        where = f"Inside the band all {n} months"
    elif above >= below:
        where = f"Above the band {above} of {n} months"
    else:
        where = f"Below the band {below} of {n} months"
    m = score.error_pct.mean()  # + means prices came in above the projection
    return f"{where}, avg. {abs(m):.0f}% {'over' if m > 0 else 'under'} projection"


def panel(ax, series, c, score, title_size=10.5, label_lines=False):
    p = data.prices()[series].loc[START:END]
    f = published_forecast(series).table
    s = score[score.series == series]
    style(ax, c)

    x0 = ts([ORIGIN])[0]
    ax.axvline(x0, color=c["grid"], lw=1, zorder=0)
    ax.fill_between(ts(f.index), f.lower, f.upper, color=c["proj"], alpha=c["band"], lw=0, zorder=1)
    proj_x = ts([ORIGIN] + list(f.index))
    proj_y = [data.prices()[series][ORIGIN]] + list(f.projected)
    ax.plot(proj_x, proj_y, color=c["proj"], lw=2, ls=(0, (4, 2.5)), dash_capstyle="round", zorder=2)
    ax.plot(ts(p.index), p.values, color=c["actual"], lw=2, solid_capstyle="round",
            solid_joinstyle="round", zorder=3)
    ax.scatter(ts(s.month), s.actual, s=20, color=c["actual"], linewidth=0, zorder=4)

    ax.set_title(data.LABELS[series], loc="left", fontsize=title_size, color=c["ink"],
                 fontweight="semibold", pad=18)
    ax.text(0, 1.02, verdict(s), transform=ax.transAxes, fontsize=8.5, color=c["soft"], va="bottom")
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 7)))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.set_xlim(ts([START])[0], ts([END])[0])
    lo = min(p.min(), f.lower.min())
    hi = max(p.max(), f.upper.max())
    pad = (hi - lo) * 0.12
    ax.set_ylim(lo - pad, hi + pad)
    if label_lines:  # direct labels: line ends for the hero figure
        xe = ts([f.index[-1]])[0]
        ax.annotate("Projection", (xe, f.projected.iloc[-1]), xytext=(7, -11), textcoords="offset points",
                    color=c["soft"], fontsize=8.5, va="center")
        ax.annotate("Projection made with\ndata to July 2022", (x0, ax.get_ylim()[0]), xytext=(-5, 4),
                    textcoords="offset points", ha="right", va="bottom", color=c["soft"], fontsize=8)


def legend_handles(c):
    return [Line2D([], [], color=c["actual"], lw=2, marker="o", ms=4.5, mew=0, label="Actual price"),
            Line2D([], [], color=c["proj"], lw=2, ls=(0, (4, 2.5)), label="Projection published Aug 2022"),
            Patch(facecolor=c["proj"], alpha=c["band"] + 0.08, lw=0, label="90% band")]


def save(fig, name, theme):
    fig.patch.set_alpha(0)
    fig.savefig(OUT / f"{name}_{theme}.png", transparent=True)
    plt.close(fig)


def hero(theme, score, stacked=False):
    c = THEMES[theme]
    if stacked:
        fig, axes = plt.subplots(2, 1, figsize=(6.4, 6.2), dpi=200)
    else:
        fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.9), dpi=200)
    for ax, s in zip(axes, ["rice_coarse", "wheat_red"]):
        panel(ax, s, c, score, label_lines=True)
    for ax in axes if stacked else axes[:1]:
        ax.set_ylabel("Taka per kg", color=c["soft"], fontsize=8.5)
    fig.legend(handles=legend_handles(c), loc="upper left", bbox_to_anchor=(0.01, 1.0), ncol=3,
               frameon=False, fontsize=8.5, labelcolor=c["ink"], handlelength=2.4)
    if stacked:
        fig.text(0.01, 0.01, SOURCE.replace(" Projections:", "\nProjections:"), fontsize=7,
                 color=c["soft"], ha="left", va="bottom", linespacing=1.4)
    else:
        fig.text(0.01, 0.01, SOURCE, fontsize=7, color=c["soft"], ha="left", va="bottom")
    if stacked:
        fig.subplots_adjust(left=0.1, right=0.9, top=0.885, bottom=0.105, hspace=0.5)
        save(fig, "aug2022_projection_stacked", theme)
    else:
        fig.subplots_adjust(left=0.07, right=0.94, top=0.80, bottom=0.14, wspace=0.22)
        save(fig, "aug2022_projection", theme)


def small_multiples(theme, score):
    c = THEMES[theme]
    fig, axes = plt.subplots(5, 2, figsize=(8.6, 12.5), dpi=200)
    for ax, s in zip(axes.flat, data.SERIES):
        panel(ax, s, c, score, title_size=10)
    for ax in axes[:, 0]:
        ax.set_ylabel("Taka per kg", color=c["soft"], fontsize=8)
    fig.legend(handles=legend_handles(c), loc="upper left", bbox_to_anchor=(0.01, 0.995), ncol=3,
               frameon=False, fontsize=8.5, labelcolor=c["ink"], handlelength=2.4)
    fig.text(0.01, 0.004, SOURCE, fontsize=7, color=c["soft"], ha="left", va="bottom")
    fig.subplots_adjust(left=0.08, right=0.98, top=0.935, bottom=0.04, hspace=0.62, wspace=0.18)
    save(fig, "all_commodities", theme)


def coverage(theme, cov):
    c = THEMES[theme]
    fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=200)
    style(ax, c)
    ax.plot([0.7, 6.45], [90, 90], color=c["soft"], lw=1, zorder=1, solid_capstyle="butt")
    ax.text(6.55, 90, "Target: 90%", color=c["soft"], fontsize=8.5, va="center")
    colors = {"2008-2022": c["proj"], "2022-2025": c["actual"]}
    names = {"2008-2022": "Projections made 2008\u20132022", "2022-2025": "Projections made Aug 2022\u2013Sep 2024"}
    for period, g in cov.groupby("period"):
        ax.plot(g.horizon, g.inside_band_pct, color=colors[period], lw=2, marker="o", ms=6,
                mec=c["page"], mew=1.4, zorder=3, label=names[period])
    end = cov[cov.horizon == 6].set_index("period").inside_band_pct
    for period, v in end.items():
        ax.annotate(f"{v:.0f}%", (6, v), xytext=(8, -3 if v == end.min() else 3), textcoords="offset points",
                    color=c["ink"], fontsize=8.5, va="center")
    ax.set_xticks(range(1, 7))
    ax.set_xlim(0.7, 7.4)
    ax.set_ylim(40, 100)
    ax.set_yticks(range(40, 101, 10))
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.set_xlabel("Months ahead", color=c["soft"], fontsize=8.5)
    ax.set_title("Share of actual prices inside the 90% band", loc="left", color=c["ink"],
                 fontsize=10.5, fontweight="semibold", pad=26)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False, fontsize=8,
              labelcolor=c["ink"], borderaxespad=0.2, handlelength=2)
    fig.text(0.01, 0.01, "All ten commodities, one projection per commodity per starting month.",
             fontsize=7, color=c["soft"])
    fig.subplots_adjust(left=0.1, right=0.88, top=0.82, bottom=0.17)
    save(fig, "backtest_coverage", theme)


def main():
    OUT.mkdir(exist_ok=True)
    score = evaluate.score_published()
    cov = pd.read_csv(ROOT / "results" / "backtest_coverage_by_horizon.csv")
    for theme in THEMES:
        hero(theme, score)
        hero(theme, score, stacked=True)
        small_multiples(theme, score)
        coverage(theme, cov)
    print("wrote", *sorted(p.name for p in OUT.glob("*.png")))


if __name__ == "__main__":
    main()
