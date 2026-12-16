# NSW Open Data Governance Audit, 2026

How usable is NSW Government open data? data.nsw.gov.au is the state's open data catalogue: 17,229 datasets from 220 organisations, gathered from nine source portals. This project audits every one of them against six metadata rules that decide whether someone can find, trust and reuse a dataset, adds a freshness check for datasets that promise regular updates, and turns the results into an agency scorecard and a list of the cheapest fixes. The rules are written in SQL so they can be rerun on every catalogue snapshot.

## Key findings

1. **Only 171 of 17,229 datasets (1.0%) pass all six rules.** The weakest rule is the one that matters most for reuse: just 1,638 datasets (9.5%) offer a machine-readable file or API (CSV, Excel, JSON, GeoJSON, a map service and the like). The rest offer only PDFs, web pages, ZIP files or nothing at all.
2. **Half the catalogue is documents, not data.** 8,512 entries (49.4%) are harvested from the OpenGov archive of government publications, one PDF report per entry, with no licence, contact or update schedule. Leaving them out, the picture improves but is still patchy: 63.7% have an open licence, 41.3% a named contact and 18.8% a machine-readable format.
3. **Licences are mostly unstated, not closed.** 10,838 datasets (62.9%) say only "Licence Specified by Agency", and 675 more say "License Not Specified", including all 194 harvested from the City of Sydney and 389 of the 413 from Spatial Services. A reuser has to go to the source portal to find out whether they may use the data.
4. **Promised update schedules are not kept.** Of 106 file-based datasets that promise daily, weekly, fortnightly or monthly updates, 101 had no new file within twice that period. Annual datasets mostly keep their promise: 18 of 146 (12.3%) were overdue.
5. **A small fix list would lift the most datasets.** 467 datasets fail only the named-contact rule (246 of them from the Department of Climate Change, Energy, the Environment and Water) and 366 fail only the machine-readable rule (89 from the Department of Customer Service). Adding a contact field to one harvest feed would more than triple the number of fully compliant datasets.
6. **Agencies that publish directly do best.** Among organisations with at least 25 datasets, NSW Ministry of Health passes 5.17 of 6 rules on average and the Department of Customer Service 5.03. Datasets published straight to data.nsw pass all six rules 28.4% of the time; no harvested source has a single dataset that does.

![Rule pass rates](charts/rule_pass_rates.png)

![Overdue datasets by promised schedule](charts/freshness.png)

![Datasets one fix away from passing every rule](charts/one_fix_away.png)

## The rules

| Rule | A dataset passes when |
|---|---|
| Open licence | The catalogue marks its licence as open (Creative Commons Attribution, Attribution-ShareAlike or CC0). |
| Machine-readable format | At least one resource is a table, geospatial file or API: CSV, XLS/XLSX, JSON, GeoJSON, XML, KML, SHP, GeoTIFF, WMS/WFS/ArcGIS REST and similar. |
| Description | The description has at least 100 characters of text once HTML is removed. |
| Named contact | A contact point, maintainer or author (name or email) is given. |
| Update schedule stated | The update frequency is filled in and not "unknown". |
| Keywords | It has at least one tag. |
| Freshness (extra check) | For datasets that promise a regular schedule and contain only downloadable files: the newest file is no older than twice the schedule at the snapshot date (16 December 2026). |

## How it works

| Step | File | What it does |
|---|---|---|
| 1. Extract | `src/fetch_data.py` | Pages through the CKAN `package_search` API of data.nsw.gov.au, 1,000 datasets at a time, and saves the 18 pages unchanged in `data/raw/`. It stops if the count changes mid-download. |
| 2. Load | `src/load.py` | Flattens each dataset into one row of `dataset` and each file, link or service into `resource` (29,275 rows) in SQLite. Cleans format names (`Excel (.xlsx)` → `XLSX`), classes each as structured, document or unknown, measures description length without HTML, and refuses duplicates. |
| 3. Rules | `sql/rules/dataset_checks.sql` | One view with a pass/fail column per rule for every dataset, plus the freshness check. |
| 4. Analyse with SQL | `sql/0*.sql`, `src/run_sql.py` | Pass rates, scores by source portal and agency (`rank()`), datasets one fix away from full compliance (`row_number()`), freshness by schedule and the score distribution. Results go to `outputs/`. |
| 5. Charts and tests | `src/charts.py`, `tests/` | Draws the charts. Tests cover format cleaning, description length, each rule failing on its own, the freshness cut-off and service exclusion, and duplicate detection. |

## Limits

- The audit checks metadata, not the data inside the files. A dataset can pass every rule and still hold poor data.
- Licences are judged from the catalogue. Some datasets with an unstated licence are open on their source portal; the point is that the catalogue does not say so.
- ZIP files (3,925 resources) count as unknown, because the catalogue does not say what is inside. Many flood studies hold GIS data in ZIPs, so the machine-readable rate is a lower bound.
- Freshness uses each file's upload date, as the last-modified date is filled for only 899 of 29,275 resources. Re-harvesting can give old files a new date, so the overdue counts are also a lower bound. Services and links are left out because they update in place. 278 datasets could be checked.
- The rules are my own reading of common open data guidance (open licence, open formats, contact and update information). Other weightings would rank agencies differently.

## Run it yourself

```bash
pip install -r requirements.txt
python src/fetch_data.py   # about 81 MB of catalogue metadata
python src/load.py
python src/run_sql.py
python src/charts.py
python -m pytest tests
```

## Data

NSW Government, [data.nsw.gov.au catalogue](https://data.nsw.gov.au/data/dataset) metadata, downloaded 17 December 2026 through the public CKAN API. Catalogue metadata is published by the NSW Government under Creative Commons Attribution 4.0. The raw pages and database are not stored in this repository; the scripts rebuild them.

## Tools

Python (pandas, Matplotlib), SQL (SQLite, views, window functions), pytest.
