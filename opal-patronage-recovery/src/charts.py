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


def style(ax, title: str) -> None:
    ax.set_title(title, loc="left", fontsize=12, color=INK)
    ax.spines[["top", "right"]].set_visible(False)


def save(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=150)
    plt.close(fig)


def recovery_bars(csv: str, label: str, title: str, name: str) -> None:
    data = pd.read_csv(os.path.join(ROOT, "outputs", csv))
    data = data[data[label] != "All modes"].sort_values("recovery_pct")
    colours = [BLUE if v < 100 else GREY for v in data["recovery_pct"]]
    fig, ax = plt.subplots(figsize=(7, 3.4))
    ax.barh(data[label], data["recovery_pct"].clip(upper=200), color=colours)
    ax.axvline(100, color=INK, lw=1)
    for y, v in enumerate(data["recovery_pct"]):
        ax.text(min(v, 200) + 2, y, f"{v:.0f}%", va="center", fontsize=9, color=INK)
    ax.set_xlim(0, 230)
    ax.set_xlabel("Trips, Nov 2025 to Oct 2026, as % of Nov 2018 to Oct 2019")
    style(ax, title)
    save(fig, name)


def network_trend() -> None:
    trend = pd.read_csv(os.path.join(ROOT, "outputs", "04_monthly_trend.csv"), parse_dates=["month"])
    network = trend[trend["mode"] == "All modes"]
    fig, ax = plt.subplots(figsize=(9, 3.4))
    ax.plot(network["month"], network["trips"] / 1e6, color=BLUE, lw=1.6)
    base = network[network["month"].between("2018-11-01", "2019-10-01")]["trips"].mean() / 1e6
    ax.axhline(base, color=GREY, lw=1, ls="--")
    ax.text(
        network["month"].min(),
        base,
        " monthly average, Nov 2018 to Oct 2019",
        va="bottom",
        color=INK,
        fontsize=9,
    )
    ax.set_ylabel("Opal trips a month (millions)")
    style(ax, "Opal trips across Sydney and NSW public transport, July 2016 to October 2026")
    save(fig, "network_trend.png")


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    network_trend()
    recovery_bars(
        "01_mode_recovery.csv", "mode", "Recovery by mode (bars capped at 200%)", "mode_recovery.png"
    )
    recovery_bars("02_card_recovery.csv", "card_group", "Recovery by card type", "card_recovery.png")


if __name__ == "__main__":
    main()
