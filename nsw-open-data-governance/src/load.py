"""Flatten the downloaded catalogue pages into a small SQLite database and apply the governance rules.

Usage:
    python src/load.py

Builds data/catalogue.db with two tables, `dataset` (one row per dataset) and `resource` (one row per
file, link or service), then creates the `dataset_checks` view from sql/rules/dataset_checks.sql.
Load counts go to outputs/load_summary.json.
"""

import glob
import html
import json
import os
import re
import sqlite3

import pandas as pd

ROOT = os.path.join(os.path.dirname(__file__), "..")

# Formats a program can read without a person opening the file: tables, geospatial data and APIs.
STRUCTURED = {
    "API", "ARCGIS REST SERVICE", "CSV", "ESRI REST", "ESRI SCENESERVER", "GEOJSON", "GEOPACKAGE", "GEORSS",
    "GEOTIFF", "GIS FILE", "JSON", "KML", "KMZ", "MBTILES", "RSS", "SHP", "WEB SERVICE", "WEBSERVICE", "WFS",
    "WMS", "WMTS", "XLS", "XLSM", "XLSX", "XML",
}  # fmt: skip
# Formats made for people to read: reports, pictures and web pages.
DOCUMENT = {
    "DOC", "DOCX", "HTML", "JPEG", "JPG", "PDF", "PNG", "TXT", "VIDEO", "WEBSITE LINK", "WORD",
}  # fmt: skip
# Downloadable files. Services and links are updated in place, so their dates say nothing about freshness.
FILES = {
    "CSV", "DOC", "DOCX", "GEOJSON", "GEOPACKAGE", "GEOTIFF", "GIS FILE", "JPEG", "JPG", "JSON", "KML", "KMZ",
    "MBTILES", "PDF", "PNG", "SHP", "TXT", "XLS", "XLSM", "XLSX", "XML", "ZIP",
}  # fmt: skip
ALIASES = {
    "EXCEL (.XLSX)": "XLSX", "EXCEL (XLSX)": "XLSX", "XSLX": "XLSX", "XLXS": "XLSX",
    "APPLICATION/GEOPACKAGE+SQLITE3": "GEOPACKAGE", "DQS - PDF": "PDF", "DQS - XML": "XML",
}  # fmt: skip


def clean_format(raw: str | None) -> str:
    """' Excel (.xlsx) ' -> 'XLSX': upper case, single spaces, known misspellings fixed."""
    name = re.sub(r"\s+", " ", (raw or "").strip().upper())
    return ALIASES.get(name, name)


def format_class(name: str) -> str:
    """'structured', 'document' or 'unknown' (blank, ZIP, plain links and anything unlisted)."""
    if name in STRUCTURED:
        return "structured"
    if name in DOCUMENT:
        return "document"
    return "unknown"


def text_length(description: str | None) -> int:
    """Characters of readable text in a description, after removing HTML tags and extra spaces."""
    text = html.unescape(re.sub(r"<[^>]+>", " ", description or ""))
    return len(re.sub(r"\s+", " ", text).strip())


def blank(value: object) -> bool:
    return value is None or str(value).strip() == ""


def extra(package: dict, key: str) -> str | None:
    return next((e["value"] for e in package.get("extras", []) if e["key"] == key), None)


CONTACT_FIELDS = ("contact_point", "maintainer", "maintainer_email", "author", "author_email")


def dataset_row(p: dict) -> dict:
    contacts = [p.get(k) for k in CONTACT_FIELDS]
    return {
        "dataset_id": p["id"],
        "name": p["name"],
        "title": p["title"].strip(),
        "organisation": (p.get("organization") or {}).get("title") or "(no organisation)",
        "source": extra(p, "harvest_portal") or "data.nsw (direct)",
        "licence_id": p.get("license_id") or "",
        "is_open_licence": int(bool(p.get("isopen"))),
        "description_chars": text_length(p.get("notes")),
        "has_contact": int(not all(blank(c) for c in contacts)),
        "update_freq": (p.get("update_freq") or "").strip(),
        "num_tags": p.get("num_tags") or 0,
        "created": p["metadata_created"][:10],
    }


def resource_rows(p: dict) -> list[dict]:
    rows = []
    for r in p.get("resources", []):
        name = clean_format(r.get("format"))
        rows.append(
            {
                "dataset_id": p["id"],
                "format": name,
                "format_class": format_class(name),
                "is_file": int(name in FILES),
                # last_modified is rarely filled, so the upload date stands in when it is missing
                "updated": (r.get("last_modified") or r.get("created") or "")[:10] or None,
            }
        )
    return rows


def read_pages(folder: str) -> list[dict]:
    paths = sorted(glob.glob(os.path.join(folder, "page_*.json")))
    if not paths:
        raise FileNotFoundError(f"No catalogue pages in {folder}; run src/fetch_data.py first")
    packages = []
    for path in paths:
        with open(path) as f:
            packages.extend(json.load(f))
    return packages


def build(packages: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
    datasets = pd.DataFrame([dataset_row(p) for p in packages])
    duplicates = datasets["dataset_id"].duplicated().sum()
    if duplicates:
        raise ValueError(f"{duplicates} datasets appear twice; the catalogue changed while downloading")
    resources = pd.DataFrame(
        [r for p in packages for r in resource_rows(p)],
        columns=["dataset_id", "format", "format_class", "is_file", "updated"],
    )
    return datasets, resources


def load(con: sqlite3.Connection, datasets: pd.DataFrame, resources: pd.DataFrame) -> None:
    datasets.to_sql("dataset", con, index=False, if_exists="replace")
    resources.to_sql("resource", con, index=False, if_exists="replace")
    con.execute("create index if not exists resource_dataset on resource(dataset_id)")
    with open(os.path.join(ROOT, "sql", "rules", "dataset_checks.sql")) as f:
        con.executescript(f.read())


def main() -> None:
    datasets, resources = build(read_pages(os.path.join(ROOT, "data", "raw")))
    con = sqlite3.connect(os.path.join(ROOT, "data", "catalogue.db"))
    load(con, datasets, resources)
    summary = {
        "datasets": len(datasets),
        "resources": len(resources),
        "organisations": int(datasets["organisation"].nunique()),
        "datasets_without_resources": int((~datasets["dataset_id"].isin(resources["dataset_id"])).sum()),
        "resources_by_class": resources["format_class"].value_counts().to_dict(),
    }
    with open(os.path.join(ROOT, "outputs", "load_summary.json"), "w") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
