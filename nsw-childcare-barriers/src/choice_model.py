"""Fit a conditional logit choice model to the discrete choice experiment and test it on unseen parents.

Usage:
    python src/choice_model.py

Each screen showed three government plans; the parent picked the one they liked most. The model gives every
feature level a weight (relative to "No change" for that feature), and a plan's chance of being picked is
exp(sum of its weights) divided by the same for all three plans on screen.

Test: parents are split 80/20 at random, so no parent's answers are in both sets. The model is fitted on the
80% and must predict the plan the other 20% picked. It is compared with two baselines that need no model:
- "Always the most popular position": the position (A, B or C) picked most often in training.
- "Highest subsidy": the plan with the largest daily subsidy, ties going to the most popular position.

Writes outputs/model_metrics.json and outputs/plan_feature_effects.csv (fitted on all parents).
"""

import json
import os
import sqlite3

import numpy as np
import pandas as pd
from statsmodels.discrete.conditional_models import ConditionalLogit

ROOT = os.path.join(os.path.dirname(__file__), "..")
FEATURES = ["subsidy", "access", "flexibility", "staff", "facilities", "information", "service_type"]
BASE = "No change"
SEED, TEST_SHARE = 42, 0.2


def design(dce: pd.DataFrame) -> pd.DataFrame:
    """One 0/1 column per feature level except "No change", named '<feature>: <level>'."""
    levels = dce[FEATURES].astype(str).replace({"0": BASE})
    levels["subsidy"] = levels["subsidy"].where(levels["subsidy"] == BASE, "$" + levels["subsidy"] + " a day")
    dummies = pd.get_dummies(levels, prefix_sep=": ", dtype=float)
    return dummies.drop(columns=[f"{f}: {BASE}" for f in FEATURES])


def task_ids(dce: pd.DataFrame) -> pd.Series:
    """One id per screen a parent answered: the group the three plans compete within."""
    return dce["case_id"].astype(str) + "-" + dce["screen"].astype(str)


def fit(dce: pd.DataFrame, x: pd.DataFrame):
    return ConditionalLogit(dce["is_most"], x, groups=task_ids(dce)).fit(disp=False)


def hit_rate(dce: pd.DataFrame, score: pd.Series) -> float:
    """Share of screens where the plan with the highest score is the plan the parent picked."""
    best = score.groupby(task_ids(dce)).idxmax()
    return float(dce.loc[best, "is_most"].mean())


def log_loss(dce: pd.DataFrame, utility: pd.Series) -> float:
    """Mean -log(probability the model gave the picked plan). Guessing gives log(3) = 1.099."""
    tasks = task_ids(dce)
    prob = np.exp(utility) / np.exp(utility).groupby(tasks).transform("sum")
    return float(-np.log(prob[dce["is_most"] == 1]).mean())


def split(dce: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    people = dce["case_id"].drop_duplicates().sample(frac=1, random_state=SEED)
    test_ids = set(people.iloc[: round(len(people) * TEST_SHARE)])
    is_test = dce["case_id"].isin(test_ids)
    return dce[~is_test], dce[is_test]


def evaluate(dce: pd.DataFrame) -> dict:
    x = design(dce)
    train, test = split(dce)
    model = fit(train, x.loc[train.index])
    utility = x.loc[test.index] @ model.params
    top_plan = train.loc[train["is_most"] == 1, "plan"].value_counts().idxmax()
    position = (test["plan"] == top_plan).astype(float)
    return {
        "train_parents": int(train["case_id"].nunique()),
        "test_parents": int(test["case_id"].nunique()),
        "test_screens": int(task_ids(test).nunique()),
        "hit_rate": {
            "choice_model": round(hit_rate(test, utility), 4),
            "most_popular_position": round(hit_rate(test, position), 4),
            "highest_subsidy": round(hit_rate(test, test["subsidy"] + 0.1 * position), 4),
            "random_guess": round(1 / 3, 4),
        },
        "log_loss": {
            "choice_model": round(log_loss(test, utility), 4),
            "random_guess": round(float(np.log(3)), 4),
        },
        "most_popular_position": f"Plan {top_plan}",
    }


def effects(dce: pd.DataFrame) -> pd.DataFrame:
    """Weights fitted on every parent, as odds ratios against "No change" with 95% intervals."""
    model = fit(dce, design(dce))
    ci = model.conf_int()
    table = pd.DataFrame(
        {
            "feature": [name.split(": ", 1)[0] for name in model.params.index],
            "level": [name.split(": ", 1)[1] for name in model.params.index],
            "weight": model.params.round(4).values,
            "odds_ratio": np.exp(model.params).round(3).values,
            "odds_ratio_low": np.exp(ci[0]).round(3).values,
            "odds_ratio_high": np.exp(ci[1]).round(3).values,
            "p_value": model.pvalues.round(4).values,
        }
    )
    return table.sort_values("odds_ratio", ascending=False)


def main() -> None:
    dce = pd.read_sql_query("select * from dce", sqlite3.connect(os.path.join(ROOT, "data", "survey.db")))
    metrics = evaluate(dce)
    table = effects(dce)
    table.to_csv(os.path.join(ROOT, "outputs", "plan_feature_effects.csv"), index=False)
    with open(os.path.join(ROOT, "outputs", "model_metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)
    print(json.dumps(metrics, indent=2))
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
