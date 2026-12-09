# Opal Patronage Recovery: A PySpark Pipeline, 2016–2026

Has Sydney's public transport recovered from COVID, and who has not come back? This project processes ten years of Opal trip counts for train, metro, bus, ferry and light rail with PySpark. It reads five files in mixed formats into a bronze, silver and gold Parquet lakehouse, runs data quality checks in Spark SQL, and compares the latest 12 months (November 2025 to October 2026) with the same 12 months before COVID (November 2018 to October 2019).

## Key findings

1. **The network is back to 99.1% of its pre-COVID trips.** 740.6 million Opal trips in the latest 12 months against 747.6 million before COVID, about 7.0 million fewer. The network fell to 45.5% of its pre-COVID level in the 12 months to October 2021.
2. **Trains and buses have not recovered; new lines made up the difference.** Train trips are at 87.2% (51.6 million fewer a year) and bus trips at 80.7% (59.3 million fewer). Metro, which opened in May 2019, now carries 73.8 million trips a year, and light rail, with new CBD and Parramatta lines, carries 48.1 million, 4.4 times its 2019 level. Ferries are at 120.3%.
3. **Trains lost riders to the metro in 2025.** Train trips fell 8.6% in the 12 months to October 2025 while metro trips rose 128.4%, the year the metro took over the Chatswood to Sydenham route and part of the Bankstown line.
4. **Adults and seniors are back; students and children are not.** Adult trips, including contactless bank card and phone taps, are at 105.4% and senior/pensioner trips at 100.9%. Concession trips are at 80.7%, child/youth at 66.7% and school student trips at 59.2%. Adult fares now make up 75.5% of all trips, up from 71.0%.

![Opal trips across the network](charts/network_trend.png)

![Recovery by mode](charts/mode_recovery.png)

![Recovery by card type](charts/card_recovery.png)

## How it works

| Step | File | What it does |
|---|---|---|
| 1. Extract | `src/fetch_data.py` | Downloads the five Opal trip files from the Transport for NSW open data hub unchanged into `data/raw/`. |
| 2. Bronze | `src/pipeline.py` | Reads every file with Spark as text, names the columns the same way (bus has `Contract_region` where the others have `Line`), adds the mode and writes 143,956 rows to Parquet. Nothing is dropped. |
| 3. Silver | `src/pipeline.py` | Parses both month formats (`Jul-16` and `Jul-2016`), casts trips to whole numbers (metro counts are decimal estimates), groups the card types (single tickets, day passes, contactless and more) into six groups, and rejects rows with a bad month, a missing line or card type, or missing or negative trips, counting each by reason. Writes 78,386 rows partitioned by mode. |
| 4. Gold | `src/pipeline.py` | Monthly trips by mode and card group (3,516 rows), the table every question is answered from. |
| 5. Check | `sql/checks/*.sql` | Three Spark SQL checks run after every load: one row per grain in silver, no missing months for any mode, and gold totals equal silver totals for every month and mode. The pipeline stops if any returns a row. Results go to `outputs/data_quality.json`. |
| 6. Analyse with Spark SQL | `sql/0*.sql` | Recovery by mode (with a `rollup` network total), by card group (with `sum() over ()` shares), year by year (with `lag()`), and month by month against the same calendar month before COVID (with a rolling 12-month sum). |
| 7. Charts and tests | `src/charts.py`, `tests/` | Draws the charts. Tests run Spark locally on small files and cover both month formats, card grouping, every rejection rule, rounding and gold totals. |

### Decisions worth knowing

- **Light rail rows are summed, never deduplicated.** The light rail file has one row per tap-on station but no station column, so thousands of rows look like exact duplicates. Dropping them would have lost real trips.
- **Contactless taps count as adult.** Card type `CTP` is a bank card or phone tapped on instead of an Opal card, charged the adult fare. Left in "Other", it makes adult trips look as if they collapsed when riders simply changed how they pay.
- **Mode level, not line level.** Line names change too often to compare across ten years: T1 was split into three lines in 2017 and parts merged again in 2024, and bus contract regions were renamed. Every comparison is made at mode level, where renames cancel out.
- **Same months, not calendar years.** The latest data is October 2026, so both periods run November to October, which keeps school holidays and Christmas in both.

### Data quality, by the numbers

- 143,956 rows read from 5 files. No rows had a bad month, a missing line or card type, or missing or negative trips, but every rule is still checked on every run.
- Silver holds 78,386 rows and gold 3,516. All three checks returned zero rows.

### Limits

- Opal counts trips, not people: a rider who now commutes three days a week instead of five shows up as fewer trips.
- Metro opened in May 2019, so its pre-COVID year holds only six months, and its 720.5% is not a like-for-like recovery. The network total is the fairer measure, because riders moved between modes as new lines opened.
- Trips on paper tickets, on services outside Opal, and taps without a tap-off may be missing or counted differently over time.
- No forecast is made. Population growth since 2019 means 99.1% of the old trip count is fewer trips per resident than before.

## Run it yourself

Needs Java 17 for Spark.

```bash
pip install -r requirements.txt
python src/fetch_data.py   # about 7 MB
python src/pipeline.py
python src/charts.py
python -m pytest tests
```

The pipeline is plain PySpark and Spark SQL, so it also runs in a Databricks notebook with the paths changed.

## Data

Transport for NSW, Opal trip counts by month, card type and line for [train and metro](https://opendata.transport.nsw.gov.au/dataset/opal-trips-train), [bus](https://opendata.transport.nsw.gov.au/dataset/opal-trips-bus), [ferry](https://opendata.transport.nsw.gov.au/dataset/opal-trips-ferry) and [light rail](https://opendata.transport.nsw.gov.au/dataset/opal-trips-light-rail), July 2016 to October 2026, published under Creative Commons Attribution. The raw files and Parquet layers are not stored in this repository; the scripts rebuild them.

## Tools

Python, PySpark, Spark SQL (window functions, `rollup`), Parquet, pandas, Matplotlib, pytest.
