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


def short(text: str, width: int = 60) -> str:
    return text if len(text) <= width else text[: width - 1].rstrip() + "…"


def barrier_scores() -> None:
    scores = read("01_barrier_scores").iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 7))
    colors = [BLUE if c == "Cost of childcare" else GREY for c in scores["category"]]
    ax.barh([short(b) for b in scores["barrier"]], scores["bw_score"], color=colors)
    ax.axvline(0, color=INK, linewidth=0.8)
    ax.set_xlabel("Best-worst score (picked biggest minus smallest, per time shown)")
    ax.tick_params(axis="y", labelsize=8)
    style(ax, "Cost is the biggest childcare barrier by far")
    save(fig, "barrier_scores.png")


def plan_effects() -> None:
    effects = read("plan_feature_effects").iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 7))
    y = range(len(effects))
    colors = [BLUE if f == "subsidy" else GREY for f in effects["feature"]]
    odds = effects["odds_ratio"]
    err = [odds - effects["odds_ratio_low"], effects["odds_ratio_high"] - odds]
    ax.barh(list(y), odds - 1, left=1, color=colors, xerr=err, ecolor=INK, capsize=2)
    labels = [short(f"{f}: {lv}") for f, lv in zip(effects["feature"], effects["level"], strict=True)]
    ax.set_yticks(list(y), labels)
    ax.axvline(1, color=INK, linewidth=0.8)
    ax.set_xlabel("Odds ratio of being picked, against No change (95% interval)")
    ax.tick_params(axis="y", labelsize=8)
    style(ax, r"Any subsidy lifts a plan, but \$5 a day does as well as \$40")
    save(fig, "plan_effects.png")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    barrier_scores()
    plan_effects()
