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

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(ROOT, "charts")
BLUE, GREY, INK = "#2f5bea", "#9aa3b2", "#1a1d24"


def style(ax, title: str) -> None:
    ax.set_title(title, loc="left", fontsize=12, color=INK)
    ax.spines[["top", "right"]].set_visible(False)


def save(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=150)
    plt.close(fig)


def daily_price() -> None:
    daily = pd.read_csv(os.path.join(ROOT, "outputs", "daily_prices.csv"), parse_dates=["date"])
    with open(os.path.join(ROOT, "outputs", "metrics.json")) as fh:
        test_from = pd.Timestamp(json.load(fh)["test_from"])
    u91 = daily[daily["fuel"] == "U91"]
    fig, ax = plt.subplots(figsize=(9, 3.4))
    ax.plot(u91["date"], u91["price"], color=BLUE, lw=1.6)
    ax.axvspan(test_from, u91["date"].max(), color=GREY, alpha=0.15, lw=0)
    ax.text(test_from, u91["price"].max(), "  test months", va="top", color=INK, fontsize=9)
    ax.set_ylabel("Cents per litre")
    style(ax, "Average U91 price across Greater Sydney stations, at noon each day, 2026")
    save(fig, "daily_u91_price.png")


def weekday_effect() -> None:
    weekdays = pd.read_csv(os.path.join(ROOT, "outputs", "01_weekday_prices.csv"))
    u91 = weekdays[weekdays["fuel"] == "U91"]
    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.bar(u91["weekday_name"].str[:3], u91["cents_vs_week_avg"], color=BLUE)
    ax.axhline(0, color=GREY, lw=1)
    ax.set_ylim(-8, 8)
    ax.set_ylabel("Cents vs that week's average")
    style(ax, "U91 by day of the week: under half a cent between best and worst")
    save(fig, "weekday_effect.png")


def brand_premium() -> None:
    brands = pd.read_csv(os.path.join(ROOT, "outputs", "03_brand_premium.csv"))
    u91 = brands[brands["fuel"] == "U91"].iloc[::-1]
    colours = [BLUE if v < 0 else GREY for v in u91["cents_vs_sydney_avg"]]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.barh(u91["brand"], u91["cents_vs_sydney_avg"], color=colours)
    ax.axvline(0, color=INK, lw=1)
    ax.set_xlabel("Cents per litre vs the Sydney average on the same day")
    style(ax, "U91 by brand, Greater Sydney, 2026")
    save(fig, "brand_premium.png")


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    daily_price()
    weekday_effect()
    brand_premium()


if __name__ == "__main__":
    main()
