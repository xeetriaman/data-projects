# Sydney Fuel Prices: An ETL Pipeline and Warehouse, 2026

When is the cheapest time to buy petrol in Sydney, and does it matter as much as where you buy? This project builds a small data pipeline around NSW FuelCheck, the government feed every NSW service station must report its prices to. It extracts twelve monthly files published in two formats and three layouts, cleans and validates 1,376,013 price changes, loads them into a star-schema warehouse with automated data quality checks, and answers four questions in SQL. A fill-up timing rule is then tested against simple baselines on months it never saw.

## Key findings

1. **The day of the week barely matters.** Comparing each day with the average for its own week, the cheapest day for U91 was Wednesday (0.17 cents below the week's average) and the dearest was Sunday (0.19 above): a gap of 0.36 cents a litre, about 18 cents on a 50-litre tank. E10 is the same.
2. **Timing rules did not beat a fixed day.** Tested on July to November 2026, filling every 7 days paid 212.17 cents a litre for U91 on average. Filling on the weekday that was cheapest in January to June (Friday) paid 212.05, a saving of $2.92 a year for a 50-litre weekly fill. A rule that waits for a price near its 28-day low paid 212.38, which is $5.67 a year worse. It did not beat the fixed day in the training months either (189.33 against 189.21).
3. **Where you buy matters more than 25 times as much as when.** Speedway stations charged 6.3 cents a litre less than the Sydney average on the same day, Metro Fuel 5.2 less, while EG Ampol, Ampol Foodary, BP and 7-Eleven charged 3.2 to 3.6 more: a 9.9-cent gap between the cheapest and dearest big brand. Buying Speedway instead of an average-priced station saves about $164 a year.
4. **Shopping around in your own postcode is worth about $169 a year.** Across 78 Sydney postcodes with at least four stations, the cheapest U91 was a median 6.5 cents below the postcode average on the same day. In 2560 (Campbelltown) it was 14.2 cents and in 2170 (Liverpool) 11.1.
5. **2026 was a year of big swings, not the usual weekly cycle.** The Sydney average for U91 ran from 152.4 cents on 30 June to 258.2 cents on 30 March. Only five days in eleven months saw the city average jump by 5 cents or more overnight, the kind of "restoration" that drives the familiar Sydney price cycle, so there was little short-term pattern to time.

![Average U91 price across Sydney](charts/daily_u91_price.png)

![U91 by day of the week](charts/weekday_effect.png)

![U91 by brand](charts/brand_premium.png)

## How it works

| Step | File | What it does |
|---|---|---|
| 1. Extract | `src/fetch_data.py` | Looks up the monthly files in the data.nsw.gov.au catalogue and downloads December 2025 to November 2026 unchanged into `data/raw/` (2 CSV, 10 Excel). |
| 2. Transform | `src/etl.py` | Finds the header row (one Excel file starts with a report title), standardises column names, trims and normalises text, parses timestamps and prices, and rejects rows that break a rule, counting each rejection by reason. |
| 3. Load | `src/etl.py` | Builds a star schema in SQLite (`data/warehouse.db`): `dim_station`, `dim_fuel`, `dim_date`, `fact_price_change` (every accepted change) and `fact_daily_price` (the price in force at noon each day at every Greater Sydney station). |
| 4. Check | `sql/checks/*.sql` | Six data quality checks run after every load. Each selects rows that break a rule (orphan keys, unknown fuels, duplicates, impossible prices, wrong grain, missing days) and the pipeline stops if any returns a row. Results and rejection counts go to `outputs/data_quality.json`. |
| 5. Analyse with SQL | `sql/0*.sql`, `src/run_sql.py` | Weekday effect, overnight price jumps, brand premium and postcode spread, using window functions (`avg() over`, `lag()`, `rank()`). |
| 6. Test a timing rule | `src/timing.py` | Backtests fill-up strategies on the daily Sydney average and summarises the where-to-buy savings in `outputs/metrics.json`. |
| 7. Charts and tests | `src/charts.py`, `tests/` | Draws the charts. Tests cover header detection, every cleaning rule, station deduplication, the noon snapshot and staleness cut-off, and the strategy simulation. |

### Data quality, by the numbers

- 1,376,013 rows read from 12 files. 276 exact duplicates (same station, fuel and second) removed. No rows had missing fields, unknown fuel codes, timestamps outside their file's month or prices outside 50 to 400 cents, but each rule is still checked on every run.
- Stations have no ID in the files, so a station is keyed on its cleaned address: 2,495 stations across NSW, 897 in Greater Sydney. 147 addresses appear under more than one name (mostly rebrands); the latest name and brand is kept.
- `fact_price_change` holds 1,375,737 rows and `fact_daily_price` 1,301,367. All six checks returned zero rows.

### Testing the timing rule fairly

- **Simple baselines first.** Filling every 7 days, averaged over all seven starting weekdays, is what a driver who ignores prices pays. The best weekday is the next simplest rule.
- **No peeking.** The rule's one setting (how close to the 28-day low counts as cheap) and the best weekday are both chosen on January to June 2026, then scored on July to November. The rule only ever looks at today's and past prices.
- **Like for like.** Every strategy fills every 4 to 7 days, and each fill buys the fuel used since the last one, so filling early is not counted as free.

### Limits

- Prices are averaged across stations to time fill-ups; a driver loyal to one station could see a different pattern there. The noon snapshot ignores price changes later in the day.
- Greater Sydney is approximated by postcode (2000–2234, 2555–2574, 2740–2786), which leaves out the Central Coast.
- FuelCheck lists price changes, not sales, so brand and postcode averages weight every station equally regardless of how much it sells. A station that stops reporting for 30 days drops out of the daily table.
- One unusual year. In a year with a regular weekly cycle, timing could matter more; the same pipeline can be rerun on earlier files to check.

## Run it yourself

```bash
pip install -r requirements.txt
python src/fetch_data.py   # about 77 MB
python src/etl.py
python src/run_sql.py
python src/timing.py
python src/charts.py
python -m pytest tests
```

## Data

NSW Government, [FuelCheck price history](https://data.nsw.gov.au/data/dataset/fuel-check), December 2025 to November 2026, published on data.nsw.gov.au under Creative Commons Attribution-ShareAlike. The raw files and warehouse are not stored in this repository; the scripts rebuild them.

## Tools

Python (pandas, NumPy, Matplotlib), SQL (SQLite, window functions), pytest.
