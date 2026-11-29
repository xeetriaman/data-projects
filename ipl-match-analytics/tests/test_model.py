import os
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from build_dataset import phase, team, venue  # noqa: E402
from model import build_features, chase_features, rate  # noqa: E402


def match(team1, team2, winner, venue_name="Wankhede Stadium", bat_second=None, season=2020):
    return {
        "season": season,
        "venue": venue_name,
        "team1": team1,
        "team2": team2,
        "toss_winner": team1,
        "bat_second": bat_second or team2,
        "winner": winner,
    }


def test_rate_shrinks_small_samples_towards_half():
    assert rate(0, 0) == 0.5
    assert 0.5 < rate(1, 1) < 1
    assert rate(90, 100) == pytest.approx(0.88, abs=0.01)


def test_features_use_only_earlier_matches():
    m = pd.DataFrame(
        [
            match("CSK", "MI", "CSK"),
            match("CSK", "MI", "CSK"),
            match("CSK", "MI", "MI"),
        ]
    )
    f = build_features(m)

    # First match: nothing known yet, so every rate is the 50% prior.
    assert f.loc[0, ["a_form", "b_form", "a_h2h", "venue_chase_rate"]].tolist() == [0.5] * 4
    # Second match sees only the first result, never its own.
    assert f.loc[1, "a_form"] == rate(1, 1)
    assert f.loc[1, "b_form"] == rate(0, 1)
    # Third match sees two CSK wins; its own MI win is not yet counted.
    assert f.loc[2, "a_h2h"] == rate(2, 2)
    assert f.target.tolist() == [1, 1, 0]


def test_team_a_is_alphabetical_so_listing_order_does_not_matter():
    f1 = build_features(pd.DataFrame([match("MI", "CSK", "CSK")]))
    f2 = build_features(pd.DataFrame([match("CSK", "MI", "CSK")]))
    assert f1.target.tolist() == f2.target.tolist() == [1]


def test_chase_features_guard_against_zero_balls():
    c = chase_features(pd.DataFrame({"runs_needed": [12, 5], "balls_left": [6, 0], "wickets_left": [4, 1]}))
    assert c.required_rate.tolist() == [12.0, 30.0]
    assert c.rr_x_wkts.tolist() == [72.0, 270.0]


def test_renamed_teams_and_grounds_share_one_name():
    assert team("Delhi Daredevils") == "Delhi Capitals"
    assert team("Mumbai Indians") == "Mumbai Indians"
    assert venue("M.Chinnaswamy Stadium, Bengaluru") == venue("M Chinnaswamy Stadium")
    assert venue("Feroz Shah Kotla") == "Arun Jaitley Stadium"


@pytest.mark.parametrize(
    ("over", "expected"), [(0, "powerplay"), (5, "powerplay"), (6, "middle"), (14, "middle"), (15, "death")]
)
def test_phase_boundaries(over, expected):
    assert phase(over) == expected
