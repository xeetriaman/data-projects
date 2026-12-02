import os
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from etl import COLUMNS, daily_prices, find_header, is_sydney, stations, transform  # noqa: E402
from fetch_data import month_of  # noqa: E402

HEADER = list(COLUMNS)
MONTH = pd.Period("2026-03", freq="M")


def raw(*rows: list[str]) -> pd.DataFrame:
    return pd.DataFrame([dict(zip(COLUMNS.values(), r, strict=True)) for r in rows])


def row(price="199.9", at="2026-03-05 08:00:00", fuel="U91", address="1 Main  Rd, Ryde NSW 2112"):
    return ["BP Ryde", address, "RYDE", "2112", "BP", fuel, at, price]


def test_header_found_below_a_report_title():
    sheet = pd.DataFrame(
        [["FC-R07-Price History Checks"] + [None] * 7, [None] * 8, HEADER, row()],
    )
    data = find_header(sheet)
    assert list(data.columns) == list(COLUMNS.values())
    assert data.loc[0, "price"] == "199.9"


def test_missing_column_is_an_error():
    with pytest.raises(ValueError, match="Price"):
        find_header(pd.DataFrame([HEADER[:-1], row()[:-1]]))


def test_transform_cleans_and_counts_each_rejected_row_once():
    data, rejects = transform(
        raw(
            row(),
            row(),  # exact duplicate
            row(price="abc"),  # unreadable price, also out of range: counted once
            row(at="2026-04-01 00:10:00"),  # belongs to the next month's file
            row(price="9999"),
            row(fuel="XYZ", at="2026-03-06 08:00:00"),
        ),
        MONTH,
    )
    assert rejects == {
        "missing_or_unreadable": 1,
        "unknown_fuel": 1,
        "outside_file_month": 1,
        "price_out_of_range": 1,
        "duplicate": 1,
    }
    assert len(data) == 1
    assert data.iloc[0]["address"] == "1 MAIN RD, RYDE NSW 2112"
    assert data.iloc[0]["suburb"] == "Ryde"
    assert data.iloc[0]["price"] == 199.9


def test_sydney_postcodes():
    flags = is_sydney(pd.Series([2000, 2112, 2250, 2560, 2750, 2800], dtype="Int64"))
    assert flags.tolist() == [True, True, False, True, True, False]


def test_station_takes_its_latest_name_and_brand():
    changes, _ = transform(
        raw(
            row(),
            [
                "Shell Ryde",
                "1 Main Rd, Ryde NSW 2112",
                "Ryde",
                "2112",
                "Shell",
                "U91",
                "2026-03-20 08:00:00",
                "189.9",
            ],
        ),
        MONTH,
    )
    dim = stations(changes)
    assert len(dim) == 1
    assert dim.iloc[0][["station_id", "brand", "is_sydney"]].tolist() == [1, "Shell", 1]


def test_daily_price_carries_forward_and_drops_stale_days():
    changes = pd.DataFrame(
        {
            "station_id": [1, 1],
            "fuel": ["U91", "U91"],
            "changed_at": pd.to_datetime(["2026-01-02 09:00", "2026-01-03 15:00"]),
            "price": [180.0, 170.0],
        }
    )
    days = pd.date_range("2026-01-01", "2026-02-05")
    daily = daily_prices(changes, days).set_index("date")["price"]
    assert "2026-01-01" not in daily  # before the first change
    assert daily["2026-01-02"] == 180.0
    assert daily["2026-01-03"] == 180.0  # the 15:00 change comes after noon
    assert daily["2026-01-04"] == 170.0
    assert daily.index.max() == "2026-02-02"  # 30 days after the last change, then stale


def test_month_of_resource_names():
    assert month_of("FuelCheck Price History June 2025") == pd.Period("2025-06", freq="M")
    assert month_of("Fuel Check Price History September 2025 ") == pd.Period("2025-09", freq="M")
    assert month_of("Fuel API - Fuel Prices in Real-Time") is None
