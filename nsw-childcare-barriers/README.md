# What Stops NSW Parents Using Childcare? A Choice Survey Analysis, 2023

What stops NSW parents of young children from using formal childcare, and which government plan would they pick to fix it? In early 2023 NSW Treasury surveyed 2,015 parents and carers of children aged 0 to 5 using two standard market research methods: **best-worst scaling** (each parent saw 8 screens of 9 barriers and picked the biggest and smallest) and a **discrete choice experiment** (5 screens of 3 government plans, each a mix of seven features, picking the most and least preferred). This project turns the raw response file into tidy tables, ranks the 28 barriers in SQL, and fits a choice model that puts a weight on every plan feature, tested on parents it never saw.

## Key findings

1. **Cost is the biggest barrier by far.** "High out-of-pocket costs" was picked as the biggest barrier on screen 34.9% of the times it was shown (2,815 of 8,060) and scores +0.260 on the best-worst scale (−1 to +1). "Uncertainty about the out-of-pocket costs" is second at +0.242. The next barrier, finding a provider with suitable hours, scores only +0.085.
2. **Getting there and paperwork are the smallest barriers.** Long travel time (−0.129), transport (−0.121) and enrolment paperwork (−0.096) are the barriers parents most often called the smallest. Waiting lists sit in the middle at +0.033.
3. **Parents already using childcare feel the cost most.** Cost scores +0.379 for full users, +0.211 for partial users and +0.187 for non-users. All three groups put the two cost barriers first and suitable hours third. Outside Sydney cost weighs a little more (+0.274 against +0.237) and location a little less (−0.160 against −0.104).
4. **Any subsidy helps a plan, but its size barely matters.** In the choice model every subsidy level from \$5 to \$40 a day raises a plan's odds of being picked by 1.23 to 1.46 times against no subsidy, and the 95% intervals all overlap. \$5 a day did as well as \$40 a day.
5. **Flexibility and location matter as much as money.** Care outside normal working hours (odds ratio 1.42), centres near transport hubs (1.40), longer opening hours (1.39), more long day care (1.38) and centres near home (1.36) sit alongside the subsidies. Better interior or exterior facilities had no effect (1.00 and 1.01, p > 0.8).
6. **The model predicts unseen parents better than simple rules, but only modestly.** Tested on 403 parents (2,015 choices) left out of fitting, it picked their preferred plan 40.4% of the time, against 37.5% for "always the most popular position" (Plan A), 34.0% for "the plan with the highest subsidy" and 33.3% for a random guess. Its log loss is 1.072 against 1.099 for guessing. Preferences differ a lot between parents, so a single set of weights can only go so far.

![Barrier scores](charts/barrier_scores.png)

![Plan feature effects](charts/plan_effects.png)

## How it works

| Step | File | What it does |
|---|---|---|
| 1. Extract | `src/fetch_data.py` | Downloads the published response file (2,015 rows, 678 columns) from data.nsw.gov.au. |
| 2. Reshape and load | `src/load.py` | Turns the wide file into three SQLite tables: `respondent` (childcare use and region), `bws` (145,080 rows, one per barrier shown) and `dce` (30,225 rows, one per plan shown, with the subsidy as dollars). It checks every answer against what was on screen: one biggest and one different smallest barrier per screen, the picked barrier must be one shown, and the most and least preferred plans must differ. |
| 3. Analyse with SQL | `sql/0*.sql`, `src/run_sql.py` | Best-worst scores for every barrier (`rank()`), the same within each childcare-use group (`rank() over (partition by ...)`), category scores for Sydney against the rest of NSW, and raw pick rates for every plan feature level. Results go to `outputs/`. |
| 4. Choice model | `src/choice_model.py` | A conditional logit (statsmodels `ConditionalLogit`) on the most preferred plan, with one weight per feature level against "No change". Parents are split 80/20 at random so nobody's answers are in both sets; the model is scored on the held-out 20% against the baselines above. The reported effects are then refitted on all parents. |
| 5. Charts and tests | `src/charts.py`, `tests/` | Draws the charts. Tests cover answer parsing, the screen-level checks, loading, the feature coding and that the model recovers a known preference from simulated choices. |

## Limits

- The survey has no weights in the published file, so results describe the 2,015 respondents (a quota sample by childcare use and region), not every NSW family.
- Best-worst scores are relative: a barrier with a negative score can still matter to some families. Children with special needs, for example, are a small group, so that barrier ranks low overall.
- The model uses only the most preferred choice and one set of weights for everyone. Using the least preferred answers too, or letting weights vary by parent (a mixed or latent class logit), would describe the differences between families better.
- The subsidy is shown on screen as a daily amount. The published questionnaire shows the plans only as images, so this analysis treats the amount as a daily support payment and does not convert other features into dollars, given that the amount itself had no clear effect.
- Picks are uneven by position (Plan A 37.0%, B 36.4%, C 26.7%), which is why "always the most popular position" beats a random guess. The data cannot say whether that is position bias or how the plans were built.

## Run it yourself

```bash
pip install -r requirements.txt
python src/fetch_data.py   # about 23 MB
python src/load.py
python src/run_sql.py
python src/choice_model.py
python src/charts.py
python -m pytest tests
```

## Data

NSW Treasury, [ECEC Survey 2023](https://data.nsw.gov.au/data/dataset/ecec-survey-2023) (survey of NSW parents and carers, January and February 2023), downloaded 24 December 2026 from data.nsw.gov.au. Licensed under Creative Commons Attribution: © State of New South Wales (NSW Treasury), 2023. The raw file and database are not stored in this repository; the scripts rebuild them.

## Tools

Python (pandas, statsmodels, Matplotlib), SQL (SQLite, window functions), pytest.
