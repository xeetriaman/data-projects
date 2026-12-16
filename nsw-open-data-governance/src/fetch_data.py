"""Download the metadata of every dataset in the data.nsw.gov.au catalogue.

Usage:
    python src/fetch_data.py

The catalogue runs on CKAN. Its package_search API returns up to 1,000 datasets a page, so the
pages are saved unchanged as data/raw/page_<n>.json and flattened by src/load.py.
"""

import json
import os
import urllib.request

ROOT = os.path.join(os.path.dirname(__file__), "..")
SEARCH = "https://data.nsw.gov.au/data/api/3/action/package_search?rows={rows}&start={start}&sort=id+asc"
PAGE = 1000
HEADERS = {"User-Agent": "Mozilla/5.0"}  # the site refuses Python's default user agent


def fetch(url: str) -> dict:
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=120) as response:
        body = json.load(response)
    if not body.get("success"):
        raise RuntimeError(f"Catalogue API failed for {url}")
    return body["result"]


def main() -> None:
    folder = os.path.join(ROOT, "data", "raw")
    os.makedirs(folder, exist_ok=True)
    total = fetch(SEARCH.format(rows=0, start=0))["count"]
    saved = 0
    for page, start in enumerate(range(0, total, PAGE)):
        result = fetch(SEARCH.format(rows=PAGE, start=start))
        with open(os.path.join(folder, f"page_{page:02d}.json"), "w") as f:
            json.dump(result["results"], f)
        saved += len(result["results"])
    print(f"{saved} of {total} datasets saved")
    if saved != total:
        raise RuntimeError("The catalogue changed while downloading; run again")


if __name__ == "__main__":
    main()
