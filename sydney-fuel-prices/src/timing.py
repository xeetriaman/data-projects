"""Can a simple rule time fill-ups better than filling on a fixed day? Tested on months the rule never saw.

Usage:
    python src/timing.py

A driver needs a fill every 4 to 7 days. Strategies, each scored by the average price paid per litre
(each fill buys the litres used since the last one):
- Fixed day (baseline): fill every 7 days, averaged over all seven starting weekdays.
- Best weekday (baseline): fill every 7 days on the weekday that was cheapest in the training months.
- Low-price rule: from day 4 after a fill, fill as soon as today's Sydney average price is within
  `threshold` cents of its lowest level in the last 28 days; otherwise fill on day 7. The threshold is
  chosen on January to June 2026 and tested on July to November 2026.

Also compares timing with where you buy (from the SQL outputs: brand and postcode savings).
Writes outputs/metrics.json and outputs/daily_prices.csv.
"""

import calendar
import json
import os
import sqlite3

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(__file__), "..")
FUELS = ["U91", "E10"]
TEST_START = "2026-07-01"
MIN_GAP, MAX_GAP = 4, 7  # days between fills
LOOKBACK = 28  # days of past prices the rule compares today with
THRESHOLDS = np.arange(0, 10.5, 0.5)
NEVER = -np.inf  # a threshold that never triggers: fill every MAX_GAP days
TANK_LITRES, FILLS_PER_YEAR = 50, 52


def simulate(prices: np.ndarray, low: np.ndarray, start: int, threshold: float) -> float:
    """Average cents per litre paid, after a fill on day `start`."""
    paid, litres, last = 0.0, 0, start
    for day in range(start + MIN_GAP, len(prices)):
        gap = day - last
        if gap >= MIN_GAP and (gap == MAX_GAP or prices[day] <= low[day] + threshold):
            paid += prices[day] * gap
            litres += gap
            last = day
    return paid / litres


def average_over_starts(prices: np.ndarray, low: np.ndarray, threshold: float) -> float:
    """Average result over the seven possible starting days, so luck with the first day does not count."""
    return float(np.mean([simulate(prices, low, start, threshold) for start in range(MAX_GAP)]))


def best_weekday(prices: pd.Series) -> int:
    """Weekday (Monday = 0) with the lowest price relative to its own Monday-to-Sunday week."""
    week = prices.index.to_period("W")
    relative = prices - prices.groupby(week).transform("mean")
    return int(relative.groupby(prices.index.weekday).mean().idxmin())


def on_weekday(prices: pd.Series, low: np.ndarray, weekday: int) -> float:
    start = int(np.argmax(prices.index.weekday == weekday))
    return simulate(prices.to_numpy(), low, start, NEVER)


def evaluate(prices: pd.Series) -> dict:
    """Pick the weekday and threshold on the training months, then score every strategy on the test months."""
    low = prices.rolling(LOOKBACK, min_periods=1).min().to_numpy()  # past and today only
    test = (prices.index >= TEST_START).nonzero()[0]
    train_p, test_p = prices.iloc[: test[0]], prices.iloc[test[0] :]
    train_low, test_low = low[: test[0]], low[test[0] :]

    train_scores = {float(t): average_over_starts(train_p.to_numpy(), train_low, t) for t in THRESHOLDS}
    threshold = min(train_scores, key=train_scores.get)
    weekday = best_weekday(train_p)

    fixed = average_over_starts(test_p.to_numpy(), test_low, NEVER)
    results = {
        "fixed_day": fixed,
        "best_weekday": on_weekday(test_p, test_low, weekday),
        "low_price_rule": average_over_starts(test_p.to_numpy(), test_low, threshold),
    }
    return {
        "threshold_cents": threshold,
        "best_weekday": calendar.day_name[weekday],
        "train_fixed_day": round(average_over_starts(train_p.to_numpy(), train_low, NEVER), 2),
        "train_low_price_rule": round(train_scores[threshold], 2),
        "test_cents_per_litre": {name: round(v, 2) for name, v in results.items()},
        "test_saving_vs_fixed_cents": {name: round(fixed - v, 2) for name, v in results.items()},
        "test_saving_per_year_dollars": {name: dollars_per_year(fixed - v) for name, v in results.items()},
    }


def dollars_per_year(cents_per_litre: float) -> float:
    return round(cents_per_litre * TANK_LITRES * FILLS_PER_YEAR / 100, 2)


def where_to_buy() -> dict:
    """U91 savings from choosing where to buy, from the brand and postcode SQL outputs."""
    brands = pd.read_csv(os.path.join(ROOT, "outputs", "03_brand_premium.csv")).query("fuel == 'U91'")
    postcodes = pd.read_csv(os.path.join(ROOT, "outputs", "04_postcode_spread.csv"))
    cheapest = brands.iloc[0]
    saving = float(postcodes["cheapest_vs_avg"].median())
    return {
        "cheapest_brand": cheapest["brand"],
        "cheapest_brand_vs_avg_cents": float(cheapest["cents_vs_sydney_avg"]),
        "cheapest_brand_saving_per_year_dollars": dollars_per_year(-cheapest["cents_vs_sydney_avg"]),
        "brand_gap_cents": round(
            float(brands["cents_vs_sydney_avg"].max() - cheapest["cents_vs_sydney_avg"]), 1
        ),
        "postcodes": len(postcodes),
        "median_postcode_cheapest_vs_avg_cents": saving,
        "median_postcode_saving_per_year_dollars": dollars_per_year(saving),
    }


def load_daily() -> pd.DataFrame:
    with sqlite3.connect(os.path.join(ROOT, "data", "warehouse.db")) as con:
        return pd.read_sql_query(
            "select date, fuel, avg(price) as price, count(*) as stations from fact_daily_price "
            "where fuel in ('E10', 'U91') group by date, fuel order by date",
            con,
            parse_dates=["date"],
        )


def main() -> None:
    daily = load_daily()
    daily.assign(price=daily["price"].round(2)).to_csv(
        os.path.join(ROOT, "outputs", "daily_prices.csv"), index=False
    )
    metrics = {"test_from": TEST_START, "tank_litres": TANK_LITRES, "fills_per_year": FILLS_PER_YEAR}
    for fuel in FUELS:
        prices = daily[daily["fuel"] == fuel].set_index("date")["price"]
        metrics[fuel] = evaluate(prices)
    metrics["where_to_buy_u91"] = where_to_buy()
    with open(os.path.join(ROOT, "outputs", "metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
