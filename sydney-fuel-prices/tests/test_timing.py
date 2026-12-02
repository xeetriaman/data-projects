import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from timing import NEVER, best_weekday, evaluate, simulate  # noqa: E402


def test_fixed_schedule_pays_the_price_on_every_seventh_day():
    prices = np.arange(30, dtype=float)
    assert simulate(prices, prices, start=0, threshold=NEVER) == pytest.approx(np.mean([7, 14, 21, 28]))


def test_rule_buys_at_the_low_and_never_waits_past_day_seven():
    # a 10-day saw-tooth: cheap on days 0, 10, 20, ... then dearer each day
    prices = np.array([100 + 5 * (d % 10) for d in range(60)], dtype=float)
    low = pd.Series(prices).rolling(28, min_periods=1).min().to_numpy()
    fills = simulate(prices, low, start=0, threshold=0)
    fixed = simulate(prices, low, start=0, threshold=NEVER)
    assert fills < fixed
    # with a threshold no day meets, it still fills every 7 days, like the fixed schedule
    assert simulate(prices, low, start=0, threshold=-1000) == fixed


def test_best_weekday_is_relative_to_its_week():
    days = pd.date_range("2026-01-05", periods=28)  # four Monday-to-Sunday weeks
    trend = np.arange(28, dtype=float) * 10  # rising prices make Monday look cheapest in raw averages
    prices = pd.Series(trend + np.where(days.weekday == 3, -50, 0), index=days)
    assert best_weekday(prices) == 3


def test_threshold_is_chosen_without_test_months():
    days = pd.date_range("2026-01-01", "2026-11-30")
    prices = pd.Series(150.0 + (days.dayofyear % 9), index=days)
    changed = prices.copy()
    changed[changed.index >= "2026-07-01"] += np.random.default_rng(0).normal(
        0, 20, (changed.index >= "2026-07-01").sum()
    )
    assert evaluate(prices)["threshold_cents"] == evaluate(changed)["threshold_cents"]
