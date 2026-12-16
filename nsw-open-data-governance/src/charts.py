"""Draw the charts in charts/ from outputs/.

Usage:
    python src/charts.py
"""

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(ROOT, "charts")
BLUE, GREY, INK = "#2f5bea", "#9aa3b2", "#1a1d24"


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(os.path.join(ROOT, "outputs", f"{name}.csv"))


def style(ax, title: str) -> None:
    ax.set_title(title, loc="left", fontsize=12, color=INK)
    ax.spines[["top", "right"]].set_visible(False)


def save(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=150)
    plt.close(fig)


def rule_pass_rates() -> None:
    rules = read("01_rule_pass_rates")
    fig, ax = plt.subplots(figsize=(8, 3.6))
    y = range(len(rules))
    ax.barh([i + 0.2 for i in y], rules["pct_all"], height=0.4, color=BLUE, label="Whole catalogue")
    ax.barh([i - 0.2 for i in y], rules["pct_excl_opengov"], height=0.4, color=GREY, label="Without OpenGov")
    ax.set_yticks(list(y), rules["rule"])
    ax.set_xlim(0, 100)
    ax.set_xlabel("% of datasets passing")
    ax.legend(frameon=False, loc="lower right")
    style(ax, "Fewer than 1 in 10 NSW datasets has a machine-readable file")
    save(fig, "rule_pass_rates.png")


def freshness() -> None:
    fresh = read("05_freshness")
    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.bar(fresh["promised_update"], fresh["pct_overdue"], color=BLUE)
    for x, (pct, n) in enumerate(zip(fresh["pct_overdue"], fresh["datasets_checked"], strict=True)):
        ax.text(x, pct + 2, f"n={n}", ha="center", fontsize=8, color=INK)
    ax.set_ylim(0, 110)
    ax.set_ylabel("% overdue")
    style(ax, "Datasets promising frequent updates are mostly overdue")
    save(fig, "freshness.png")


def one_fix_away() -> None:
    fixes = read("04_one_fix_away").iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.barh(fixes["rule"], fixes["datasets_one_fix_away"], color=BLUE)
    ax.set_xlabel("Datasets that fail only this rule")
    style(ax, "A named contact would complete 467 more datasets")
    save(fig, "one_fix_away.png")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    rule_pass_rates()
    freshness()
    one_fix_away()
