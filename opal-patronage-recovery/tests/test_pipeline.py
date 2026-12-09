import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from pipeline import bronze, gold, silver, spark_session  # noqa: E402

HEADER = "Year_Month,Card_type,Line,Trip\n"


@pytest.fixture(scope="module")
def spark():
    session = spark_session()
    yield session
    session.stop()


def raw(spark, tmp_path, rows_by_mode: dict[str, str]):
    for mode in ("train", "metro", "bus", "ferry", "lightrail"):
        (tmp_path / f"{mode}.csv").write_text(HEADER + rows_by_mode.get(mode, ""))
    return bronze(spark, str(tmp_path))


def test_both_month_formats_parse_and_light_rail_station_rows_are_summed(spark, tmp_path):
    data = raw(
        spark,
        tmp_path,
        {
            "train": "Jul-16,Adult,T4 Line,100\n",
            "lightrail": "Jul-2016,Adult,L1 Line,20\nJul-2016,Adult,L1 Line,20\n",  # two stations
        },
    )
    clean, rejected = silver(data)
    rows = {(r["mode"], str(r["month"])): r["trips"] for r in clean.collect()}
    assert rows == {("Train", "2016-07-01"): 100, ("Light rail", "2016-07-01"): 40}
    assert rejected == {"bad_month": 0, "missing_line_or_card": 0, "bad_trips": 0}


def test_card_groups_put_contactless_with_adult_and_child_tickets_with_child(spark, tmp_path):
    cards = ["CTP", "Adult", "Sgl Trip Rail Adult", "Day Pass Child/Youth w/o SAF", "Employee"]
    data = raw(spark, tmp_path, {"train": "".join(f"Jul-16,{c},T4 Line,1\n" for c in cards)})
    groups = {r["card_type"]: r["card_group"] for r in silver(data)[0].collect()}
    assert groups == {
        "CTP": "Adult",
        "Adult": "Adult",
        "Sgl Trip Rail Adult": "Adult",
        "Day Pass Child/Youth w/o SAF": "Child/Youth",
        "Employee": "Other",
    }


def test_bad_rows_are_counted_once_and_left_out(spark, tmp_path):
    rows = ["Foo-16,Adult,R1,5", "Jul-16,Adult,R1,-3", "Jul-16,Adult,R1,x", "Jul-16,,R1,4"]
    rows.append("Jul-16,Adult,R1,7")  # the only good row
    clean, rejected = silver(raw(spark, tmp_path, {"bus": "\n".join(rows) + "\n"}))
    assert rejected == {"bad_month": 1, "missing_line_or_card": 1, "bad_trips": 2}
    assert [r["trips"] for r in clean.collect()] == [7]


def test_metro_estimates_round_and_gold_keeps_every_trip(spark, tmp_path):
    data = raw(
        spark,
        tmp_path,
        {"metro": "May-2019,Adult,Sydney Metro,10.6\nMay-2019,CTP,Sydney Metro,1.2\n"},
    )
    clean, _ = silver(data)
    [row] = gold(clean).collect()
    assert (row["mode"], row["card_group"], row["trips"]) == ("Metro", "Adult", 12)
