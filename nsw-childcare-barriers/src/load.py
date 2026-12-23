"""Reshape the survey's wide response file into three tidy tables in SQLite.

Usage:
    python src/load.py

Builds data/survey.db with:
- `respondent`: one row per parent, with their childcare use and region.
- `bws`: best-worst scaling, one row per barrier shown in each of the 8 screens (9 barriers a screen), with
  whether it was picked as the biggest or smallest barrier.
- `dce`: discrete choice experiment, one row per government plan shown in each of the 5 screens (3 plans a
  screen), with its seven features and whether it was picked as the most or least preferred.
Load counts go to outputs/load_summary.json.
"""

import json
import os
import re
import sqlite3

import pandas as pd

ROOT = os.path.join(os.path.dirname(__file__), "..")
BWS_SETS, DCE_SETS, PLANS = 8, 5, "ABC"

# Each BWS screen shows one barrier from each of these nine categories. Answers are stored as
# "<category label>; <barrier text>", so the label tells which column holds the barrier picked.
CATEGORIES = {
    "FIND": "Finding the right childcare provider",
    "SPECIAL": "Unique needs for childcare",
    "TIME": "Managing time",
    "ENROL": "Enrolment in childcare",
    "TRAVEL": "Location of childcare",
    "QUALITY": "Quality of provider",
    "FACILITY": "Facilities of childcare provider",
    "STAFF": "Staff and teaching",
    "COST": "Cost of childcare",
}
FEATURES = {
    "DIRECT": "subsidy",
    "ACCESS": "access",
    "CAPA": "flexibility",
    "STAFF": "staff",
    "FACILITY": "facilities",
    "TOOL": "information",
    "TYPE": "service_type",
}
USAGE = {
    "ECEC non-user household": "Non-user",
    "ECEC partial user household (a)": "Partial user",
    "ECEC partial user household (b)": "Partial user",
    "ECEC full user household": "Full user",
}


def respondents(raw: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "case_id": raw["CaseID"],
            "usage": raw["GROUP"].map(USAGE),
            "region": raw["Segment6"].str.contains("Sydney").map({True: "Sydney", False: "Rest of NSW"}),
        }
    )


def picked_code(answer: str) -> str:
    """'Cost of childcare; High out-of-pocket costs' -> 'COST'."""
    label = answer.split("; ", 1)[0]
    codes = [code for code, name in CATEGORIES.items() if name == label]
    if not codes:
        raise ValueError(f"Unknown barrier category in answer: {answer!r}")
    return codes[0]


def bws_rows(raw: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, r in raw.iterrows():
        for s in range(1, BWS_SETS + 1):
            best, worst = r[f"BWS{s}_Biggest"], r[f"BWS{s}_Smallest"]
            best_code, worst_code = picked_code(best), picked_code(worst)
            if best_code == worst_code:
                raise ValueError(f"Case {r['CaseID']} set {s}: same barrier picked as biggest and smallest")
            for code, category in CATEGORIES.items():
                barrier = r[f"{code}_SET{s}"]
                picked = best if code == best_code else worst if code == worst_code else None
                # answers are cut at 120 characters, so the shown text must start with the answer's text
                if picked is not None and not letters(barrier).startswith(letters(picked.split("; ", 1)[1])):
                    raise ValueError(f"Case {r['CaseID']} set {s}: answer {picked!r} was not shown")
                rows.append(
                    {
                        "case_id": r["CaseID"],
                        "screen": s,
                        "category": category,
                        "barrier": barrier,
                        "is_biggest": int(code == best_code),
                        "is_smallest": int(code == worst_code),
                    }
                )
    return pd.DataFrame(rows)


def letters(text: str) -> str:
    """Lower-case letters and digits only, as answers drop some punctuation the screens showed."""
    return re.sub(r"[^a-z0-9]", "", text.lower())


def subsidy_dollars(level: str) -> int:
    """'$15 per day' -> 15; 'No change' -> 0."""
    return 0 if level == "No change" else int(level.removeprefix("$").removesuffix(" per day"))


def dce_rows(raw: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, r in raw.iterrows():
        for s in range(1, DCE_SETS + 1):
            most, least = r[f"DCE{s}_most_preferred"], r[f"DCE{s}_least_preferred"]
            if most == least or not {most, least} <= {f"PLAN {p}" for p in PLANS}:
                raise ValueError(f"Case {r['CaseID']} set {s}: bad answers {most!r}, {least!r}")
            for p in PLANS:
                row = {"case_id": r["CaseID"], "screen": s, "plan": p}
                row |= {name: r[f"{code}_SET{s}_PLAN{p}"] for code, name in FEATURES.items()}
                row["subsidy"] = subsidy_dollars(row["subsidy"])
                row |= {"is_most": int(most == f"PLAN {p}"), "is_least": int(least == f"PLAN {p}")}
                rows.append(row)
    return pd.DataFrame(rows)


def load(con: sqlite3.Connection, raw: pd.DataFrame) -> dict:
    people, bws, dce = respondents(raw), bws_rows(raw), dce_rows(raw)
    if not raw["CaseID"].is_unique or people["usage"].isna().any():
        raise ValueError("Respondents must be unique and each in a known childcare-use group")
    people.to_sql("respondent", con, index=False, if_exists="replace")
    bws.to_sql("bws", con, index=False, if_exists="replace")
    dce.to_sql("dce", con, index=False, if_exists="replace")
    return {
        "respondents": len(people),
        "bws_rows": len(bws),
        "dce_rows": len(dce),
        "barriers": int(bws["barrier"].nunique()),
        "by_usage": people["usage"].value_counts().to_dict(),
        "by_region": people["region"].value_counts().to_dict(),
    }


def main() -> None:
    raw = pd.read_csv(os.path.join(ROOT, "data", "raw", "ecec_survey_2023.csv"), low_memory=False)
    summary = load(sqlite3.connect(os.path.join(ROOT, "data", "survey.db")), raw)
    with open(os.path.join(ROOT, "outputs", "load_summary.json"), "w") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
