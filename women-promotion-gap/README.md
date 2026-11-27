# Women's Promotion Gap in Australian Workplaces, 2024–25

Are women promoted into management as often as men in Australian workplaces? This project takes the Workplace Gender Equality Agency's 2024–25 public dataset (8,115 employers, 5.24 million employees), builds an employer-level workforce table, answers three questions in SQL, and tests whether the gap in promotions and resignations holds up once women are compared with men in the same industry and at the same employer. The 2023–24 file (7,201 employers, 4.94 million employees) is used to check that the pattern repeats in a second year.

## Key findings

1. **Women thin out on the way up.** Women are 52.8% of non-managers, 50.4% of promotions into management, and 43.1% of managers. In 18 of 19 industries their share of managers is below their share of non-managers. Finance is a clear case: 56.0% of non-managers, 51.0% of promotions, 43.4% of managers.
2. **Pooled, women are 9% less likely to be promoted.** 0.91 women per 100 non-managers were promoted into management during the year, against 1.00 men: a ratio of 0.91 (95% interval 0.86–0.97).
3. **Most of that gap is about where women work, not how their own employer treats them.** Comparing women only with men at the same employer, the ratio is 0.975 (0.94–1.01): a 2.5% gap that cannot be told apart from no gap. Women are concentrated in health care and education, which promote few non-managers into management for anyone.
4. **Some industries still show a real gap inside the same workplace.** Women were promoted at 0.79 times the rate of men at the same employer in Financial and Insurance Services (0.71–0.88), 0.87 in Wholesale Trade, 0.88 in Education and Training and 0.89 in Professional, Scientific and Technical Services. The opposite holds in Transport, Postal and Warehousing (1.25), Manufacturing (1.22) and Accommodation and Food Services (1.18), where women are a minority of staff.
5. **Women resign a little more often, mostly for the same reason.** 22.8 women per 100 resigned against 20.9 men, a ratio of 1.09 (1.04–1.15). At the same employer and level it falls to 1.02 (1.00–1.04). The widest industry gaps are in Agriculture, Forestry and Fishing (36.9 against 31.3 per 100) and Information Media and Telecommunications (19.8 against 14.5).
6. **The same pattern shows up in 2023–24.** Women resigned at 1.11 times the rate of men pooled (1.06–1.16), falling to 1.03 (1.01–1.06) at the same employer, close to 2024–25's 1.09 and 1.02. For promotions at any level (the only promotion measure in both files), women trail pooled in both years, 0.96 (0.92–1.01) and 0.90 (0.84–0.95), but at the same employer they are promoted as often or slightly more often: 1.08 (1.06–1.10) in 2023–24 and 1.03 (0.99–1.07) in 2024–25. Where women work explains the pooled gap in both years.

![Women compared with men, pooled and adjusted](charts/ratio_by_adjustment.png)

![The same pattern in two reporting years](charts/replication_by_year.png)

![Promotion into management by industry](charts/industry_promotion_gaps.png)

## How it works

| Step | File | What it does |
|---|---|---|
| 1. Fetch | `src/fetch_data.py` | Downloads the WGEA 2025 and 2024 public data zips from data.gov.au and joins two files from each: workforce composition (headcount) and workforce management statistics (promotions and resignations). Writes `data/employers.csv` (ABN, industry, size) and `data/workforce.csv` (one row per employer, level, employment status and gender), plus `_2024` versions for 2023–24. |
| 2. Analyse with SQL | `sql/*.sql`, `src/run_sql.py` | Loads both tables into SQLite and answers three questions: women's share of non-managers, promotions and managers by industry; promotion rates by employment status; and resignation rates by industry, ranked by the gap (window functions). |
| 3. Compare | `src/gap.py` | Works out the women-to-men rate ratio for promotion into management and for resignation three ways: pooled (the baseline), within the same industry, and within the same employer, using the Mantel-Haenszel method. A 95% interval comes from resampling whole employers 1,000 times. Also gives the same-employer ratio for each industry, and repeats the pooled and same-employer comparison in both years for the measures defined the same way in each. |
| 4. Charts | `src/charts.py` | Draws the charts in `charts/`. |
| 5. Tests | `tests/` | Checks the ratio on hand-worked examples, that adjustment removes a gap caused only by where people work, that the bootstrap is repeatable, and the cleaning and joining rules for both years' file layouts. |

### Testing it fairly

- **Rates, not counts.** Promotions into management are divided by the number of non-managers, the pool they come from, so an industry with more women does not look better just because it has more women.
- **A simple baseline first.** The pooled ratio is what a quick dashboard would show. Every adjusted figure is reported next to it so the difference is visible.
- **Like with like.** The Mantel-Haenszel ratio compares women and men inside each employer (or industry) and then combines those comparisons, giving more weight to larger workplaces. Employers with only women or only men in a group add nothing to the comparison.
- **A second year.** A result from one year could be chance or a one-off. Repeating the comparison on the 2023–24 file, with the same code, checks it.
- **Honest uncertainty.** People at the same employer are not independent, so intervals come from resampling employers, not individual people.

### Limits

- **Employment status is not adjusted for.** WGEA records a promotion under the status of the new manager role, so part-time staff promoted into full-time manager roles land in the full-time row. This is why full-time women appear to be promoted at 2.05 per 100 against 1.50 for full-time men (`outputs/02_promotion_by_hours.csv`). Splitting by hours would therefore flatter women, so the main results do not.
- The 2023–24 file does not separate promotions from non-manager to manager, so the headline promotion result (findings 2–4) cannot be repeated exactly. The second-year check uses all promotions instead, which include moves between manager levels. A promotion is recorded on the level of the new role, so that measure is compared within employer only, not within level.
- WGEA covers employers with 100 or more staff, mostly private sector, so small businesses and most of the public sector are missing. Gender is reported as women and men only.
- Grouped "Subsidiaries of" rows have no ABN or industry and were dropped, along with employers missing from either file: 189,320 employees (3.5%). 226 promotions had no matching non-manager group and were dropped.
- Headcount is on one snapshot date while promotions and resignations are counted over the year, so the rates are close approximations, not exact probabilities.
- This shows whether a gap exists, not why. A same-employer gap could come from differences in roles, experience or applications that this data cannot see.

## Run it yourself

```bash
pip install -r requirements.txt
python src/fetch_data.py
python src/run_sql.py
python src/gap.py
python src/charts.py
python -m pytest tests
```

## Improvement log

- **2026-11-28: second reporting year.** Added the 2023–24 WGEA file to test whether the findings were a one-year result. Resignations and promotions at any level are defined the same way in both files, so both are compared pooled and at the same employer in each year (new chart `charts/replication_by_year.png`, results under `replication` in `outputs/metrics.json`). The resignation result repeats: same-employer ratio 1.03 in 2023–24 against 1.02 in 2024–25. For promotions at any level, the pooled gap (0.96 and 0.90) disappears or reverses at the same employer (1.08 and 1.03) in both years. The 2024–25 results are unchanged.

## Data

Workplace Gender Equality Agency, WGEA Dataset, 2025 and 2024 public data files (reporting periods 1 April 2024 to 31 March 2025, and 1 April 2023 to 31 March 2024), published on [data.gov.au](https://data.gov.au/data/dataset/wgea-dataset) under CC BY 4.0.

## Tools

Python (pandas, NumPy, Matplotlib), SQL (SQLite, window functions), pytest.
