"""Download the WGEA public datasets for 2024-25 and 2023-24 and build two tidy tables per year.

Usage:
    python src/fetch_data.py

Writes, for 2024-25 (the main year) and 2023-24 (with a _2024 suffix):
- data/employers.csv: employer_abn, industry (ANZSIC division), employer_size.
- data/workforce.csv: one row per employer, level (Manager / Non-manager), employment status
  and gender, with headcount, promotions, resignations and (2024-25 only) promoted_to_manager.

Headcount is on each employer's snapshot date. Movements are counts over the reporting year
(1 April to 31 March). All promotions are stored on the level of the role promoted into.
Promotions from non-manager to manager are stored on the Non-manager row, because non-managers
are the pool those promotions come from. WGEA only reports that breakdown from 2024-25 onwards.
"""

import io
import os
import urllib.request
import zipfile

import pandas as pd

ROOT = os.path.join(os.path.dirname(__file__), "..")
DOWNLOADS = "https://data.gov.au/data/dataset/4d35cd80-2538-4705-82f3-d0d18e823d98/resource/"
# file year -> (zip URL, suffix for the output file names)
YEARS = {
    2025: (DOWNLOADS + "380faa66-1126-4020-8b89-496821290624/download/wgea_public_dataset_2025.zip", ""),
    2024: (DOWNLOADS + "f12cc138-44a8-45fc-9ba7-97ee5dadd683/download/wgea_public_dataset_2024.zip", "_2024"),
}
KEYS = ["employer_abn", "industry", "employer_size", "level", "employment_status", "gender"]
EMPLOYER_COLUMNS = [
    "employer_abn",
    "anzsic_division",
    "employer_size",
    "employment_status",
    "gender",
    "n_employees",
]
LEVELS = {
    "Manager": "Manager",
    "Managers": "Manager",
    "Non-manager": "Non-manager",
    "Non-managers": "Non-manager",
}
# WGEA spells this movement type "Promtions" in the 2025 file.
PROMOTED_TO_MANAGER = "Promtions from non-manager to manager"


def headcount(composition: pd.DataFrame) -> pd.DataFrame:
    """Employees at the snapshot date, summed over occupations and contract types."""
    data = composition.assign(level=composition["manager_category"].map(LEVELS))
    return total(data, "headcount")


def movements(raw: pd.DataFrame, movement_type: str, name: str, level: str | None = None) -> pd.DataFrame:
    """Count one kind of movement. If level is given, record it on that level's rows."""
    data = raw[raw["movement_type"] == movement_type]
    data = data.assign(level=level if level else data["manager_category"].map(LEVELS))
    return total(data, name)


def total(data: pd.DataFrame, name: str) -> pd.DataFrame:
    """Drop rows without an ABN or industry (grouped 'Subsidiaries of' rows) and sum employees."""
    data = data.rename(columns={"anzsic_division": "industry"}).dropna(subset=["employer_abn", "industry"])
    data = data.astype({"employer_abn": "int64"})
    return data.groupby(KEYS, as_index=False)["n_employees"].sum().rename(columns={"n_employees": name})


def tidy(composition: pd.DataFrame, raw_movements: pd.DataFrame) -> pd.DataFrame:
    """Join headcount, promotions and resignations, keeping employers that reported both files."""
    out = headcount(composition)
    out = out[out["employer_abn"].isin(raw_movements["employer_abn"])]
    counts = [
        movements(raw_movements, "Promotions", "promotions"),
        movements(raw_movements, "Resignations", "resignations"),
    ]
    if (raw_movements["movement_type"] == PROMOTED_TO_MANAGER).any():
        counts.append(
            movements(raw_movements, PROMOTED_TO_MANAGER, "promoted_to_manager", level="Non-manager")
        )
    for table in counts:
        out = out.merge(table, on=KEYS, how="left")
    counts = [c for c in out.columns if c not in KEYS]
    out[counts] = out[counts].fillna(0).astype(int)
    return out.sort_values(KEYS).reset_index(drop=True)


def read(archive: zipfile.ZipFile, name: str, extra: list[str]) -> pd.DataFrame:
    """Read one CSV from the zip; the 2024 zip keeps its files in a subfolder."""
    path = next(n for n in archive.namelist() if n.endswith(name))
    with archive.open(path) as f:
        return pd.read_csv(f, usecols=EMPLOYER_COLUMNS + extra)


def build(year: int, url: str, suffix: str) -> None:
    with urllib.request.urlopen(url) as response:
        archive = zipfile.ZipFile(io.BytesIO(response.read()))
    composition = read(archive, f"wgea_workforce_composition_{year}.csv", ["manager_category"])
    raw_movements = read(
        archive, f"wgea_workforce_management_statistics_{year}.csv", ["movement_type", "manager_category"]
    )
    data = tidy(composition, raw_movements)
    employers = data[["employer_abn", "industry", "employer_size"]].drop_duplicates()
    workforce = data.drop(columns=["industry", "employer_size"])
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    employers.to_csv(os.path.join(ROOT, "data", f"employers{suffix}.csv"), index=False)
    workforce.to_csv(os.path.join(ROOT, "data", f"workforce{suffix}.csv"), index=False)
    print(
        f"{year}: {len(employers):,} employers, {len(workforce):,} workforce rows, "
        f"{workforce['headcount'].sum():,} employees"
    )


def main() -> None:
    for year, (url, suffix) in YEARS.items():
        build(year, url, suffix)


if __name__ == "__main__":
    main()
