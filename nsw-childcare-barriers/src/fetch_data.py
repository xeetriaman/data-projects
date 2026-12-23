"""Download the NSW Treasury Early Childhood Education and Care (ECEC) Survey 2023 from data.nsw.gov.au.

Usage:
    python src/fetch_data.py

Saves the response file unchanged as data/raw/ecec_survey_2023.csv (about 23 MB, one row per respondent).
"""

import os
import urllib.request

ROOT = os.path.join(os.path.dirname(__file__), "..")
URL = (
    "https://data.nsw.gov.au/data/dataset/d6190b60-0c23-4255-9c5f-0d1a29406a4f/resource/"
    "53c1e02f-6081-411d-8a60-bd265e0899cb/download/ecec-survey-2023.csv"
)
HEADERS = {"User-Agent": "Mozilla/5.0"}  # the site refuses Python's default user agent


def main() -> None:
    folder = os.path.join(ROOT, "data", "raw")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "ecec_survey_2023.csv")
    with urllib.request.urlopen(urllib.request.Request(URL, headers=HEADERS), timeout=120) as response:
        body = response.read()
    with open(path, "wb") as f:
        f.write(body)
    print(f"{len(body):,} bytes saved to {path}")


if __name__ == "__main__":
    main()
