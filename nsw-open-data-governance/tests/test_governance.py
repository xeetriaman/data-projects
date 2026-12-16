import os
import sqlite3
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from load import build, clean_format, format_class, load, text_length  # noqa: E402


def package(id="a", fmt="CSV", created="2026-12-01", **fields) -> dict:
    p = {
        "id": id,
        "name": id,
        "title": f" Dataset {id} ",
        "organization": {"title": "Agency"},
        "license_id": "cc-by",
        "isopen": True,
        "notes": "<p>" + "x" * 120 + "</p>",
        "contact_point": "data@agency.nsw.gov.au",
        "update_freq": "annually",
        "num_tags": 2,
        "metadata_created": "2020-01-01T00:00:00",
        "extras": [],
        "resources": [{"format": fmt, "created": created + "T10:00:00", "last_modified": None}],
    }
    return p | fields


def checks(*packages: dict) -> pd.DataFrame:
    con = sqlite3.connect(":memory:")
    load(con, *build(list(packages)))
    return pd.read_sql_query("select * from dataset_checks order by dataset_id", con).set_index("dataset_id")


def test_formats_are_cleaned_and_classed():
    assert clean_format(" Excel  (.xlsx) ") == "XLSX"
    assert format_class("XLSX") == "structured"
    assert format_class("WMS") == "structured"
    assert format_class("PDF") == "document"
    assert format_class("ZIP") == "unknown"
    assert format_class("") == "unknown"


def test_description_length_ignores_html_and_spacing():
    assert text_length("<p>Road&nbsp;crashes</p>\n\n<br/>  in NSW ") == len("Road crashes in NSW")
    assert text_length(None) == 0


def test_a_complete_dataset_passes_every_rule():
    row = checks(package()).loc["a"]
    rules = ["open_licence", "machine_readable", "described", "named_contact", "schedule_stated", "tagged"]
    assert row[rules].eq(1).all()
    assert row["overdue"] == 0


def test_each_gap_fails_its_own_rule():
    rows = checks(
        package("pdf", fmt="PDF"),
        package("closed", isopen=False, license_id="lsba"),
        package("short", notes="<b>Short</b>"),
        package("nobody", contact_point="", author=None, maintainer="  "),
        package("named", contact_point=None, maintainer="Data Team"),
        package("unknown", update_freq="unknown"),
        package("untagged", num_tags=0),
        package("empty", resources=[]),
    )
    assert rows.loc["pdf", "machine_readable"] == 0
    assert rows.loc["closed", "open_licence"] == 0
    assert rows.loc["short", "described"] == 0
    assert rows.loc["nobody", "named_contact"] == 0
    assert rows.loc["named", "named_contact"] == 1
    assert rows.loc["unknown", "schedule_stated"] == 0
    assert rows.loc["untagged", "tagged"] == 0
    assert rows.loc["empty", "machine_readable"] == 0


def test_overdue_is_twice_the_schedule_and_only_for_file_datasets():
    rows = checks(
        package("today", update_freq="monthly", created="2026-12-16"),  # sets the snapshot date
        package("late", update_freq="monthly", created="2026-11-01"),  # 45 days old, allowed 62
        package("overdue", update_freq="monthly", created="2026-10-01"),  # 76 days old
        package("service", update_freq="daily", fmt="WMS", created="2020-01-01"),
        package("no_schedule", update_freq="asNeeded", created="2020-01-01"),
    )
    assert rows.loc["late", "overdue"] == 0
    assert rows.loc["overdue", "overdue"] == 1
    assert pd.isna(rows.loc["service", "overdue"])
    assert pd.isna(rows.loc["no_schedule", "overdue"])


def test_a_dataset_listed_twice_is_an_error():
    with pytest.raises(ValueError, match="twice"):
        build([package("a"), package("a")])
