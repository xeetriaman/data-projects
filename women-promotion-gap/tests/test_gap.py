import os
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from fetch_data import PROMOTED_TO_MANAGER, tidy  # noqa: E402
from gap import bootstrap_interval, by_gender, mh_rate_ratio, ratio_from_rows  # noqa: E402


def rows(*strata):
    """Workforce rows from (employer, industry, w_events, w_n, m_events, m_n) tuples."""
    out = []
    for employer, industry, w_events, w_n, m_events, m_n in strata:
        out.append(
            {
                "employer_abn": employer,
                "industry": industry,
                "gender": "Women",
                "promoted_to_manager": w_events,
                "headcount": w_n,
            }
        )
        out.append(
            {
                "employer_abn": employer,
                "industry": industry,
                "gender": "Men",
                "promoted_to_manager": m_events,
                "headcount": m_n,
            }
        )
    return pd.DataFrame(out)


def test_one_stratum_gives_the_plain_rate_ratio():
    # women 10 in 1000, men 20 in 1000
    assert mh_rate_ratio([10], [1000], [20], [1000]) == pytest.approx(0.5)


def test_strata_without_both_genders_are_ignored():
    assert mh_rate_ratio([10, 5], [1000, 50], [20, 0], [1000, 0]) == pytest.approx(0.5)


def test_adjustment_removes_a_gap_caused_only_by_where_people_work():
    # Inside each employer women and men are promoted at the same rate, but most women work
    # at the employer that promotes less. Pooled, women look less likely to be promoted.
    data = rows(("A", "Health", 10, 1000, 1, 100), ("B", "Finance", 5, 100, 50, 1000))
    crude = ratio_from_rows(by_gender(data, "promoted_to_manager", []))
    adjusted = ratio_from_rows(by_gender(data, "promoted_to_manager", ["employer_abn"]))
    assert crude < 0.7
    assert adjusted == pytest.approx(1.0)


def test_bootstrap_interval_contains_the_estimate_and_is_repeatable():
    data = rows(*[(f"E{i}", "Retail", 5 + i % 3, 400, 6, 400) for i in range(30)])
    strata = by_gender(data, "promoted_to_manager", ["employer_abn"])
    low, high = bootstrap_interval(strata, draws=200, seed=1)
    assert low <= ratio_from_rows(strata) <= high
    assert bootstrap_interval(strata, draws=200, seed=1) == [low, high]


def test_tidy_puts_promotions_on_the_non_manager_pool_and_drops_rows_without_abn():
    base = {"anzsic_division": "Retail Trade", "employer_size": "<250", "employment_status": "Full-time"}
    composition = pd.DataFrame(
        [
            {
                **base,
                "employer_abn": 1,
                "manager_category": "Non-manager",
                "gender": "Women",
                "n_employees": 40,
            },
            {
                **base,
                "employer_abn": 1,
                "manager_category": "Non-manager",
                "gender": "Women",
                "n_employees": 10,
            },
            {**base, "employer_abn": 1, "manager_category": "Manager", "gender": "Women", "n_employees": 5},
            {**base, "employer_abn": None, "manager_category": "Manager", "gender": "Men", "n_employees": 9},
        ]
    )
    movements = pd.DataFrame(
        [
            {
                **base,
                "employer_abn": 1,
                "movement_type": PROMOTED_TO_MANAGER,
                "manager_category": "Managers",
                "gender": "Women",
                "n_employees": 2,
            },
            {
                **base,
                "employer_abn": 1,
                "movement_type": "Resignations",
                "manager_category": "Managers",
                "gender": "Women",
                "n_employees": 1,
            },
        ]
    )
    out = tidy(composition, movements).set_index("level")
    assert len(out) == 2
    assert out.loc["Non-manager", "headcount"] == 50
    assert out.loc["Non-manager", "promoted_to_manager"] == 2
    assert out.loc["Manager", "promoted_to_manager"] == 0
    assert out.loc["Manager", "resignations"] == 1


def test_tidy_counts_all_promotions_on_the_new_level_and_skips_the_breakdown_when_absent():
    # The 2023-24 file has only "Promotions", recorded on the level of the role promoted into.
    base = {
        "employer_abn": 1,
        "anzsic_division": "Retail Trade",
        "employer_size": "<250",
        "employment_status": "Full-time",
        "gender": "Men",
    }
    composition = pd.DataFrame(
        [
            {**base, "manager_category": "Non-manager", "n_employees": 80},
            {**base, "manager_category": "Manager", "n_employees": 8},
        ]
    )
    movements = pd.DataFrame(
        [
            {**base, "movement_type": "Promotions", "manager_category": "Managers", "n_employees": 3},
            {**base, "movement_type": "Promotions", "manager_category": "Non-managers", "n_employees": 4},
        ]
    )
    out = tidy(composition, movements).set_index("level")
    assert "promoted_to_manager" not in out.columns
    assert out.loc["Manager", "promotions"] == 3
    assert out.loc["Non-manager", "promotions"] == 4
    assert out.loc["Manager", "resignations"] == 0
