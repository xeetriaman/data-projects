"""Compare promotion and resignation rates for women and men, with and without adjustment.

Usage:
    python src/gap.py

For each measure the women-to-men rate ratio is estimated three ways:
- crude: all employees pooled (the simple baseline);
- same industry: Mantel-Haenszel ratio within industry (and level) groups;
- same employer: Mantel-Haenszel ratio within employer (and level) groups, so women are only
  compared with men at their own workplace.
Employment status is not adjusted for: WGEA records a promotion under the status of the new
manager role, so a part-time employee promoted into a full-time role would be counted against
the full-time pool.
A 95% interval comes from resampling whole employers (cluster bootstrap), because people at the
same employer are not independent.
To check the results are not a one-year accident, resignations and promotions at any level (both
defined the same way in the 2023-24 and 2024-25 files) are also compared in each year.
Writes outputs/metrics.json and outputs/industry_gaps.csv.
"""

import json
import os

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(__file__), "..")
BOOTSTRAP_DRAWS = 1000
SEED = 2025
# measure -> (event column, levels whose staff are at risk)
MEASURES = {
    "promotion_to_manager": ("promoted_to_manager", ["Non-manager"]),
    "resignation": ("resignations", ["Manager", "Non-manager"]),
}
ADJUSTMENTS = {
    "crude": [],
    "same_industry": ["industry", "level"],
    "same_employer": ["employer_abn", "level"],
}
# file suffix for each reporting year (see fetch_data.py)
YEARS = {"2023-24": "_2024", "2024-25": ""}
# measure -> (event column, compare within level). A promotion is recorded on the level of the
# role promoted into, so promotions at any level are compared within employer only.
REPLICATION_MEASURES = {
    "resignation": ("resignations", True),
    "promotion_any_level": ("promotions", False),
}


def by_gender(data: pd.DataFrame, event: str, strata: list[str]) -> pd.DataFrame:
    """One row per employer and stratum with events and headcount for women (w_) and men (m_)."""
    keys = ["employer_abn"] + [s for s in strata if s != "employer_abn"]
    wide = data.pivot_table(
        index=keys, columns="gender", values=[event, "headcount"], aggfunc="sum", fill_value=0
    )
    out = pd.DataFrame(
        {
            "w_events": wide[(event, "Women")],
            "w_n": wide[("headcount", "Women")],
            "m_events": wide[(event, "Men")],
            "m_n": wide[("headcount", "Men")],
        }
    ).reset_index()
    out["stratum"] = out.groupby(strata).ngroup() if strata else 0
    return out


def mh_rate_ratio(w_events, w_n, m_events, m_n) -> float:
    """Mantel-Haenszel rate ratio (women / men), one array entry per stratum.

    Strata with no women or no men carry no comparison and get zero weight.
    """
    w_events, w_n, m_events, m_n = (np.asarray(x, dtype=float) for x in (w_events, w_n, m_events, m_n))
    total = w_n + m_n
    weight = np.divide(1.0, total, out=np.zeros_like(total), where=(w_n > 0) & (m_n > 0))
    return float(np.sum(w_events * m_n * weight) / np.sum(m_events * w_n * weight))


def ratio_from_rows(rows: pd.DataFrame, employer_weights: np.ndarray | None = None) -> float:
    """Sum rows into strata (optionally weighting employers) and return the MH ratio."""
    weights = np.ones(len(rows)) if employer_weights is None else employer_weights
    n_strata = rows["stratum"].max() + 1
    sums = [
        np.bincount(rows["stratum"], weights=rows[c] * weights, minlength=n_strata)
        for c in ("w_events", "w_n", "m_events", "m_n")
    ]
    return mh_rate_ratio(*sums)


def bootstrap_interval(rows: pd.DataFrame, draws: int = BOOTSTRAP_DRAWS, seed: int = SEED) -> list[float]:
    """95% interval for the ratio, resampling employers with replacement."""
    rng = np.random.default_rng(seed)
    employer = rows["employer_abn"].factorize()[0]
    n_employers = employer.max() + 1
    estimates = []
    for _ in range(draws):
        times_drawn = np.bincount(rng.integers(0, n_employers, n_employers), minlength=n_employers)
        estimates.append(ratio_from_rows(rows, times_drawn[employer]))
    return [round(float(q), 3) for q in np.percentile(estimates, [2.5, 97.5])]


def rates(data: pd.DataFrame, event: str) -> dict[str, float]:
    """Crude yearly rate per 100 employees for women and men."""
    totals = data.groupby("gender")[[event, "headcount"]].sum()
    return {
        g.lower(): round(100 * totals.loc[g, event] / totals.loc[g, "headcount"], 2) for g in ("Women", "Men")
    }


def women_shares(data: pd.DataFrame) -> dict[str, float]:
    """Women's share (%) of non-managers, of promotions into management and of managers."""
    women = data["gender"] == "Women"
    non_managers = data["level"] == "Non-manager"
    managers = data["level"] == "Manager"
    share = lambda part, whole: round(100 * part / whole, 1)  # noqa: E731
    return {
        "non_managers": share(
            data.loc[women & non_managers, "headcount"].sum(), data.loc[non_managers, "headcount"].sum()
        ),
        "promotions_to_manager": share(
            data.loc[women, "promoted_to_manager"].sum(), data["promoted_to_manager"].sum()
        ),
        "managers": share(
            data.loc[women & managers, "headcount"].sum(), data.loc[managers, "headcount"].sum()
        ),
    }


def industry_gaps(data: pd.DataFrame) -> pd.DataFrame:
    """Promotion rates in each industry, crude and compared within the same employer."""
    pool = data[data["level"] == "Non-manager"]
    rows = []
    for industry, group in pool.groupby("industry"):
        r = rates(group, "promoted_to_manager")
        strata = by_gender(group, "promoted_to_manager", ["employer_abn"])
        low, high = bootstrap_interval(strata)
        rows.append(
            {
                "industry": industry,
                "non_managers": int(group["headcount"].sum()),
                "women_share_pct": round(
                    100 * group.loc[group["gender"] == "Women", "headcount"].sum() / group["headcount"].sum(),
                    1,
                ),
                "women_rate": r["women"],
                "men_rate": r["men"],
                "crude_ratio": round(r["women"] / r["men"], 3),
                "same_employer_ratio": round(ratio_from_rows(strata), 3),
                "same_employer_ci95_low": low,
                "same_employer_ci95_high": high,
            }
        )
    return pd.DataFrame(rows).sort_values("same_employer_ratio").reset_index(drop=True)


def load(suffix: str = "") -> pd.DataFrame:
    employers = pd.read_csv(os.path.join(ROOT, "data", f"employers{suffix}.csv"))
    workforce = pd.read_csv(os.path.join(ROOT, "data", f"workforce{suffix}.csv"))
    return workforce.merge(employers, on="employer_abn", validate="many_to_one")


def replication() -> list[dict]:
    """Pooled and same-employer ratios in each year, for measures defined the same way in both."""
    out = []
    for year, suffix in YEARS.items():
        data = load(suffix)
        for measure, (event, within_level) in REPLICATION_MEASURES.items():
            same_employer = ["employer_abn", "level"] if within_level else ["employer_abn"]
            for name, strata in {"crude": [], "same_employer": same_employer}.items():
                rows = by_gender(data, event, strata)
                out.append(
                    {
                        "year": year,
                        "measure": measure,
                        "adjustment": name,
                        "employers": int(data["employer_abn"].nunique()),
                        "rate_per_100": rates(data, event),
                        "estimate": round(ratio_from_rows(rows), 3),
                        "ci95": bootstrap_interval(rows),
                    }
                )
    return out


def main() -> None:
    data = load()
    summary = {
        "employers": int(data["employer_abn"].nunique()),
        "employees": int(data["headcount"].sum()),
        "women_share_pct": women_shares(data),
        "measures": {},
    }
    for measure, (event, levels) in MEASURES.items():
        at_risk = data[data["level"].isin(levels)]
        result = {"rate_per_100": rates(at_risk, event), "women_to_men_ratio": {}}
        for name, strata in ADJUSTMENTS.items():
            rows = by_gender(at_risk, event, strata)
            result["women_to_men_ratio"][name] = {
                "estimate": round(ratio_from_rows(rows), 3),
                "ci95": bootstrap_interval(rows),
            }
        summary["measures"][measure] = result
    summary["replication"] = replication()

    out = os.path.join(ROOT, "outputs")
    os.makedirs(out, exist_ok=True)
    industry_gaps(data).to_csv(os.path.join(out, "industry_gaps.csv"), index=False)
    with open(os.path.join(out, "metrics.json"), "w") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
