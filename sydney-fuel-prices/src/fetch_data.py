"""Download twelve monthly NSW FuelCheck price history files (December 2025 to November 2026).

Usage:
    python src/fetch_data.py

Each file lists every price change reported by NSW service stations that month. The files come
as a mix of CSV and Excel, so they are saved unchanged as data/raw/<YYYY-MM>.<csv|xlsx> and
cleaned by src/etl.py.
"""

import json
import os
import re
import urllib.request

import pandas as pd

ROOT = os.path.join(os.path.dirname(__file__), "..")
PACKAGE = "https://data.nsw.gov.au/data/api/3/action/package_show?id=fuel-check"
# December is warm-up: files list changes only, so a price is known from a station's first change.
MONTHS = pd.period_range("2025-12", "2026-11", freq="M")
HEADERS = {"User-Agent": "Mozilla/5.0"}  # the site refuses Python's default user agent


def fetch(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS)) as response:
        return response.read()


def month_of(resource_name: str) -> pd.Period | None:
    """'FuelCheck Price History June 2025' -> 2025-06. Other resources return None."""
    match = re.search(r"Price History ([A-Za-z]+) (\d{4})$", resource_name.strip())
    if not match:
        return None
    return pd.Period(pd.to_datetime(f"1 {match[1][:3]} {match[2]}", format="%d %b %Y"), freq="M")


def monthly_files() -> dict[pd.Period, str]:
    """Download URL for each month in MONTHS, from the data.nsw.gov.au catalogue."""
    resources = json.loads(fetch(PACKAGE))["result"]["resources"]
    urls = {month_of(r["name"]): r["url"] for r in resources}
    missing = [str(m) for m in MONTHS if m not in urls]
    if missing:
        raise RuntimeError(f"No FuelCheck file for {missing}")
    return {m: urls[m] for m in MONTHS}


def main() -> None:
    folder = os.path.join(ROOT, "data", "raw")
    os.makedirs(folder, exist_ok=True)
    for month, url in monthly_files().items():
        path = os.path.join(folder, f"{month}.{url.rsplit('.', 1)[-1].lower()}")
        with open(path, "wb") as f:
            f.write(fetch(url))
        print(f"{month}: {os.path.getsize(path) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
