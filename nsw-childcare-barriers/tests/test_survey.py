import os
import sqlite3
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from choice_model import design, fit, hit_rate, log_loss  # noqa: E402
from load import CATEGORIES, FEATURES, bws_rows, dce_rows, load, picked_code, subsidy_dollars  # noqa: E402


def respondent(
    case_id: int = 1, biggest: str = "COST", smallest: str = "TRAVEL", most: str = "PLAN A"
) -> dict:
    """One wide survey row in the published file's layout, with every screen identical."""
    row = {"CaseID": case_id, "GROUP": "ECEC full user household", "Segment6": "Full User Sydney"}
    for s in range(1, 9):
        row |= {f"{code}_SET{s}": f"{code.title()} barrier's text" for code in CATEGORIES}
        row[f"BWS{s}_Biggest"] = f"{CATEGORIES[biggest]}; {biggest.title()} barriers text"
        row[f"BWS{s}_Smallest"] = f"{CATEGORIES[smallest]}; {smallest.title()} barriers text"
    for s in range(1, 6):
        for p in "ABC":
            row |= {f"{code}_SET{s}_PLAN{p}": "No change" for code in FEATURES}
            row[f"DIRECT_SET{s}_PLAN{p}"] = "$15 per day" if p == "A" else "No change"
        row[f"DCE{s}_most_preferred"], row[f"DCE{s}_least_preferred"] = most, "PLAN C"
    return row


def test_answers_map_to_categories_and_dollars():
    assert picked_code("Cost of childcare; High out-of-pocket costs") == "COST"
    assert subsidy_dollars("$35 per day") == 35
    assert subsidy_dollars("No change") == 0
    with pytest.raises(ValueError, match="Unknown barrier category"):
        picked_code("Something else; text")


def test_bws_marks_one_biggest_and_one_smallest_per_screen():
    bws = bws_rows(pd.DataFrame([respondent()]))
    assert len(bws) == 8 * 9
    per_screen = bws.groupby("screen")[["is_biggest", "is_smallest"]].sum()
    assert (per_screen == 1).all().all()
    assert bws.loc[bws["is_biggest"] == 1, "category"].unique().tolist() == ["Cost of childcare"]


def test_bws_rejects_inconsistent_answers():
    with pytest.raises(ValueError, match="same barrier"):
        bws_rows(pd.DataFrame([respondent(biggest="COST", smallest="COST")]))
    bad = respondent()
    bad["BWS1_Biggest"] = "Cost of childcare; a barrier that was never shown"
    with pytest.raises(ValueError, match="was not shown"):
        bws_rows(pd.DataFrame([bad]))


def test_dce_rows_and_load():
    dce = dce_rows(pd.DataFrame([respondent()]))
    assert len(dce) == 5 * 3
    assert dce.loc[dce["plan"] == "A", "subsidy"].eq(15).all()
    assert dce.groupby("screen")["is_most"].sum().eq(1).all()
    with pytest.raises(ValueError, match="bad answers"):
        dce_rows(pd.DataFrame([respondent(most="PLAN C")]))
    summary = load(sqlite3.connect(":memory:"), pd.DataFrame([respondent(1), respondent(2)]))
    assert summary["respondents"] == 2 and summary["by_region"] == {"Sydney": 2}


def test_design_drops_no_change_and_names_levels():
    dce = dce_rows(pd.DataFrame([respondent()]))
    assert design(dce).columns.tolist() == ["subsidy: $15 a day"]


OTHER_FEATURES = ["access", "flexibility", "staff", "facilities", "information", "service_type"]


def test_model_learns_a_clear_preference_and_beats_guessing():
    """Simulated parents always pick the plan with a subsidy: the model must find that and predict it."""
    rng = np.random.default_rng(0)
    rows = []
    for case in range(200):
        subsidised = rng.integers(3)
        for p in range(3):
            chosen = p == subsidised
            rows.append(
                {"case_id": case, "screen": 1, "subsidy": 10 if chosen else 0, "is_most": int(chosen)}
                | {f: "No change" for f in OTHER_FEATURES}
            )
    dce = pd.DataFrame(rows)
    x = design(dce)
    x["noise"] = rng.normal(size=len(dce))  # a second column so the fit is not perfectly separated alone
    model = fit(dce, x)
    utility = x @ model.params
    assert model.params["subsidy: $10 a day"] > 2
    assert hit_rate(dce, utility) == 1.0
    assert log_loss(dce, utility) < np.log(3)
