"""Draw the charts in charts/ from outputs/.

Usage:
    python src/charts.py
"""

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import NullFormatter  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(ROOT, "charts")
BLUE, GREY, INK = "#2f5bea", "#9aa3b2", "#1a1d24"
ADJUSTMENT_LABELS = {
    "crude": "All employees pooled",
    "same_industry": "Same industry",
    "same_employer": "Same employer",
}
MEASURE_LABELS = {
    "promotion_to_manager": "Promotion into management",
    "resignation": "Resignation",
    "promotion_any_level": "Promotion at any level",
}


def style(ax, title: str) -> None:
    ax.set_title(title, loc="left", fontsize=12, color=INK)
    ax.spines[["top", "right"]].set_visible(False)
    ax.axvline(1, color=GREY, lw=1, ls="--")


def ratio_by_adjustment() -> None:
    with open(os.path.join(ROOT, "outputs", "metrics.json")) as fh:
        measures = json.load(fh)["measures"]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.2), sharey=True)
    for ax, (measure, result) in zip(axes, measures.items(), strict=True):
        ratios = result["women_to_men_ratio"]
        names = list(ADJUSTMENT_LABELS)[::-1]
        for y, name in enumerate(names):
            low, high = ratios[name]["ci95"]
            colour = BLUE if name == "same_employer" else INK
            ax.plot([low, high], [y, y], color=colour, lw=2)
            ax.plot(ratios[name]["estimate"], y, "o", color=colour)
        ax.set_yticks(range(len(names)), [ADJUSTMENT_LABELS[n] for n in names])
        ax.set_xlabel("Women's rate ÷ men's rate")
        style(ax, MEASURE_LABELS[measure])
    fig.suptitle("Women compared with men, with 95% intervals", x=0.01, ha="left", fontsize=13, color=INK)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "ratio_by_adjustment.png"), dpi=150)


def replication_by_year() -> None:
    with open(os.path.join(ROOT, "outputs", "metrics.json")) as fh:
        results = pd.DataFrame(json.load(fh)["replication"])
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.2), sharey=True)
    for ax, (measure, group) in zip(axes, results.groupby("measure", sort=False), strict=True):
        group = group.iloc[::-1].reset_index(drop=True)
        for y, row in group.iterrows():
            low, high = row["ci95"]
            colour = BLUE if row["adjustment"] == "same_employer" else INK
            ax.plot([low, high], [y, y], color=colour, lw=2)
            ax.plot(row["estimate"], y, "o", color=colour)
        labels = [
            f"{row['year']}, {ADJUSTMENT_LABELS[row['adjustment']].lower()}" for _, row in group.iterrows()
        ]
        ax.set_yticks(range(len(group)), labels)
        ax.set_xlabel("Women's rate ÷ men's rate")
        style(ax, MEASURE_LABELS[measure])
    fig.suptitle(
        "The same pattern in two reporting years, with 95% intervals",
        x=0.01,
        ha="left",
        fontsize=13,
        color=INK,
    )
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "replication_by_year.png"), dpi=150)


def industry_promotion_gaps() -> None:
    gaps = pd.read_csv(os.path.join(ROOT, "outputs", "industry_gaps.csv"))
    fig, ax = plt.subplots(figsize=(9, 6.5))
    for y, row in gaps.iterrows():
        clear = row["same_employer_ci95_high"] < 1 or row["same_employer_ci95_low"] > 1
        colour = BLUE if clear else GREY
        ax.plot([row["same_employer_ci95_low"], row["same_employer_ci95_high"]], [y, y], color=colour, lw=2)
        ax.plot(row["same_employer_ratio"], y, "o", color=colour)
    ax.set_yticks(range(len(gaps)), gaps["industry"])
    ax.set_xscale("log")
    ax.set_xticks([0.5, 0.75, 1, 1.5, 2, 2.5], ["0.5", "0.75", "1", "1.5", "2", "2.5"])
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xlabel("Women's promotion rate ÷ men's, same employer (blue: interval excludes 1)")
    style(ax, "Promotion into management by industry")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "industry_promotion_gaps.png"), dpi=150)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    ratio_by_adjustment()
    replication_by_year()
    industry_promotion_gaps()
