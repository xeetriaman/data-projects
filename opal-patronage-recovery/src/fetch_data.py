"""Download the monthly Opal trip counts for every Sydney public transport mode.

Usage:
    python src/fetch_data.py

Saves each file unchanged as data/raw/<mode>.csv (about 7 MB in all). Each file counts Opal trips by
month, card type and line (bus: contract region; light rail: one row per tap-on station).
"""

import os
import urllib.request

ROOT = os.path.join(os.path.dirname(__file__), "..")
BASE = "https://opendata.transport.nsw.gov.au/data/dataset"
# mode: (dataset id, resource id) on opendata.transport.nsw.gov.au
FILES = {
    "train": ("a1ebe80d-442e-43cc-9ea9-e075bba96eb5", "7d49ca0b-1fb6-4524-81b0-68c8775b4d82"),
    "metro": ("a1ebe80d-442e-43cc-9ea9-e075bba96eb5", "0ae59bfc-e14d-4d5b-bb27-156a67b9759a"),
    "bus": ("e63d778f-46dd-4ea1-b832-ef917876ce5a", "6095c2b7-8649-4244-902d-4e62c8ea87d9"),
    "ferry": ("519c73ae-f562-4415-9db8-f7eb5bc43cda", "9f572b2b-4180-4355-9223-247ed9087c7a"),
    "lightrail": ("6641ea76-4818-4e38-864f-4e3cb6bb98ee", "2bb651a0-eb15-4729-8dd5-9891b3708e6d"),
}
HEADERS = {"User-Agent": "Mozilla/5.0"}  # the site refuses Python's default user agent


def main() -> None:
    out = os.path.join(ROOT, "data", "raw")
    os.makedirs(out, exist_ok=True)
    for mode, (dataset, resource) in FILES.items():
        url = f"{BASE}/{dataset}/resource/{resource}/download/{mode}.csv"
        with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS)) as response:
            body = response.read()
        if not body.startswith(b"Year_Month,"):
            raise ValueError(f"{mode}: unexpected file, starts {body[:60]!r}")
        with open(os.path.join(out, f"{mode}.csv"), "wb") as f:
            f.write(body)
        print(f"{mode}: {len(body):,} bytes")


if __name__ == "__main__":
    main()
