"""Extract the monthly FuelCheck files, clean them, and load a small star-schema warehouse.

Usage:
    python src/etl.py

Reads data/raw/<YYYY-MM>.<csv|xlsx> and writes data/warehouse.db (SQLite):
- dim_station: one row per station (keyed on its cleaned address), latest name and brand, Sydney flag.
- dim_fuel: fuel codes and names.
- dim_date: one row per day with weekday and month.
- fact_price_change: every accepted price change (station, fuel, time, cents per litre).
- fact_daily_price: the price in force at noon each day at every Greater Sydney station, per fuel.

Then runs every check in sql/checks/ (each must return 0 rows) and writes outputs/data_quality.json.
"""

import glob
import json
import os
import sqlite3

import pandas as pd

ROOT = os.path.join(os.path.dirname(__file__), "..")
COLUMNS = {
    "ServiceStationName": "station_name",
    "Address": "address",
    "Suburb": "suburb",
    "Postcode": "postcode",
    "Brand": "brand",
    "FuelCode": "fuel",
    "PriceUpdatedDate": "changed_at",
    "Price": "price",
}
FUELS = {
    "E10": "Ethanol 94 (E10)",
    "U91": "Unleaded 91",
    "P95": "Premium 95",
    "P98": "Premium 98",
    "DL": "Diesel",
    "PDL": "Premium diesel",
    "LPG": "LPG",
    "E85": "Ethanol 85",
    "B20": "Biodiesel 20",
}
PRICE_RANGE = (50.0, 400.0)  # cents per litre; anything outside is a typo or a test entry
# Greater Sydney by postcode: the city and suburbs, Macarthur, and the west out to the Blue Mountains.
SYDNEY_POSTCODES = [(2000, 2234), (2555, 2574), (2740, 2786)]
STALE_AFTER_DAYS = 30  # a station silent this long has probably closed or stopped reporting
FIRST_DAY = "2026-01-01"  # December 2025 is warm-up: a price is only known after a station's first change


def find_header(raw: pd.DataFrame) -> pd.DataFrame:
    """Some Excel files start with a report title and run time; use the row that holds the column names."""
    rows = raw.index[raw.iloc[:, 0].astype(str).str.strip() == "ServiceStationName"]
    if rows.empty:
        raise ValueError("no ServiceStationName header row")
    header = rows[0]
    data = raw.loc[header + 1 :].set_axis(raw.loc[header].str.strip(), axis=1)
    missing = set(COLUMNS) - set(data.columns)
    if missing:
        raise ValueError(f"missing columns {sorted(missing)}")
    return data[list(COLUMNS)].rename(columns=COLUMNS).reset_index(drop=True)


def extract(path: str) -> pd.DataFrame:
    if path.endswith(".csv"):
        raw = pd.read_csv(path, dtype=str, header=None)
    else:
        raw = pd.read_excel(path, dtype=str, header=None, engine="calamine")
    return find_header(raw)


def transform(raw: pd.DataFrame, month: pd.Period) -> tuple[pd.DataFrame, dict[str, int]]:
    """Clean one month of price changes. Returns the clean rows and how many were rejected by each rule."""
    data = raw.apply(lambda col: col.str.strip().str.replace(r"\s+", " ", regex=True))
    data["address"] = data["address"].str.upper()
    data["suburb"] = data["suburb"].str.title()
    data["fuel"] = data["fuel"].str.upper()
    data["postcode"] = pd.to_numeric(data["postcode"], errors="coerce").astype("Int64")
    data["price"] = pd.to_numeric(data["price"], errors="coerce")
    data["changed_at"] = pd.to_datetime(data["changed_at"], errors="coerce", format="mixed")

    rules = {
        "missing_or_unreadable": data.isna().any(axis=1),
        "unknown_fuel": ~data["fuel"].isin(FUELS),
        "outside_file_month": data["changed_at"].dt.to_period("M") != month,
        "price_out_of_range": ~data["price"].between(*PRICE_RANGE),
    }
    rejects = {}
    keep = pd.Series(True, index=data.index)
    for rule, broken in rules.items():  # each row is counted under the first rule it breaks
        rejects[rule] = int((broken & keep).sum())
        keep &= ~broken
    data = data[keep]
    before = len(data)
    data = data.drop_duplicates(["address", "fuel", "changed_at"], keep="last")
    rejects["duplicate"] = before - len(data)
    return data, rejects


def is_sydney(postcode: pd.Series) -> pd.Series:
    return pd.concat([postcode.between(lo, hi) for lo, hi in SYDNEY_POSTCODES], axis=1).any(axis=1)


def stations(changes: pd.DataFrame) -> pd.DataFrame:
    """One row per address. Name, brand and suburb are taken from the latest change (stations rebrand)."""
    latest = changes.sort_values("changed_at").groupby("address").last().reset_index()
    latest = latest.sort_values("address").reset_index(drop=True)
    latest.insert(0, "station_id", latest.index + 1)
    latest["is_sydney"] = is_sydney(latest["postcode"]).astype(int)
    return latest[["station_id", "station_name", "address", "suburb", "postcode", "brand", "is_sydney"]]


def daily_prices(changes: pd.DataFrame, days: pd.DatetimeIndex) -> pd.DataFrame:
    """Price in force at noon each day for each station and fuel, from its most recent change.

    Days before a station's first change, or more than STALE_AFTER_DAYS after its last one, are left out.
    """
    changes = changes.sort_values("changed_at")
    pairs = changes[["station_id", "fuel"]].drop_duplicates()
    grid = pairs.merge(pd.DataFrame({"date": days}), how="cross")
    grid["noon"] = grid["date"] + pd.Timedelta(hours=12)
    daily = pd.merge_asof(
        grid.sort_values("noon"),
        changes[["station_id", "fuel", "changed_at", "price"]],
        left_on="noon",
        right_on="changed_at",
        by=["station_id", "fuel"],
        tolerance=pd.Timedelta(days=STALE_AFTER_DAYS),
    ).dropna(subset=["price"])
    daily["date"] = daily["date"].dt.strftime("%Y-%m-%d")
    return daily[["date", "station_id", "fuel", "price"]].sort_values(["date", "station_id", "fuel"])


def dates(days: pd.DatetimeIndex) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "date": days.strftime("%Y-%m-%d"),
            "weekday": days.weekday,  # Monday = 0
            "weekday_name": days.day_name(),
            "month": days.strftime("%Y-%m"),
        }
    )


def run_checks(con: sqlite3.Connection) -> dict[str, int]:
    """Each file in sql/checks/ selects rows that break a rule. Returns the number of bad rows per check."""
    results = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "sql", "checks", "*.sql"))):
        with open(path) as f:
            results[os.path.splitext(os.path.basename(path))[0]] = len(con.execute(f.read()).fetchall())
    return results


def main() -> None:
    files = sorted(glob.glob(os.path.join(ROOT, "data", "raw", "*.*")))
    if not files:
        raise SystemExit("No raw files: run python src/fetch_data.py first")
    months, quality = [], {"files": {}, "rejected": {}}
    for path in files:
        month = pd.Period(os.path.basename(path).split(".")[0], freq="M")
        raw = extract(path)
        clean, rejects = transform(raw, month)
        months.append(clean)
        quality["files"][str(month)] = {
            "format": path.rsplit(".", 1)[-1],
            "rows_read": len(raw),
            "rows_kept": len(clean),
        }
        for rule, n in rejects.items():
            quality["rejected"][rule] = quality["rejected"].get(rule, 0) + n
        print(f"{month}: read {len(raw):,}, kept {len(clean):,}")

    changes = pd.concat(months, ignore_index=True)
    dim_station = stations(changes)
    changes = changes.merge(dim_station[["station_id", "address"]], on="address")
    days = pd.date_range(FIRST_DAY, changes["changed_at"].max().normalize())
    sydney = changes[changes["station_id"].isin(dim_station.loc[dim_station["is_sydney"] == 1, "station_id"])]

    tables = {
        "dim_station": dim_station,
        "dim_fuel": pd.DataFrame(FUELS.items(), columns=["fuel", "fuel_name"]),
        "dim_date": dates(days),
        "fact_price_change": changes[["station_id", "fuel", "changed_at", "price"]].assign(
            changed_at=changes["changed_at"].dt.strftime("%Y-%m-%d %H:%M:%S")
        ),
        "fact_daily_price": daily_prices(sydney, days),
    }
    path = os.path.join(ROOT, "data", "warehouse.db")
    if os.path.exists(path):
        os.remove(path)
    with sqlite3.connect(path) as con:
        for name, table in tables.items():
            table.to_sql(name, con, index=False)
        con.execute("create index ix_daily on fact_daily_price(fuel, date)")
        quality["checks"] = run_checks(con)
    quality["tables"] = {name: len(table) for name, table in tables.items()}
    quality["stations_with_more_than_one_name"] = int(
        (changes.groupby("address")["station_name"].nunique() > 1).sum()
    )
    with open(os.path.join(ROOT, "outputs", "data_quality.json"), "w") as f:
        json.dump(quality, f, indent=2)
    print(json.dumps({k: quality[k] for k in ["rejected", "checks", "tables"]}, indent=2))
    failed = {name: n for name, n in quality["checks"].items() if n}
    if failed:
        raise SystemExit(f"Data quality checks failed: {failed}")


if __name__ == "__main__":
    main()
