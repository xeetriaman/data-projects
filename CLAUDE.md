# data-projects

Aman Chhetri's data portfolio: one folder per project (Python, SQL, tests). Dashboards for each live on his site (`xeetriaman/aman-portfolio`).

## Skills

- `ponytail` (`.claude/skills/ponytail`): on every code change. Smallest complete change, reuse what exists.

## Project layout (every folder)

`README.md` (question, findings with real numbers, how it works, limits, run it yourself, data source and licence) · `requirements.txt` · `src/` small modules · `sql/` numbered queries · `outputs/` small CSV/JSON results · `charts/` · `tests/`.

## Commands

- In the project folder: `pip install -r requirements.txt`, run the pipeline, then `pytest -q`. Do not push failing tests.
- From the repo root: `ruff check .` and `ruff format .` (settings in `pyproject.toml`). CI runs lint and every project's tests on each push.
- After rerunning a pipeline, restore chart PNGs that changed only in bytes (`git checkout -- '*.png'`) unless the chart itself changed.

## Rules

- Senior-level, simple Python: type hints, small functions, clear names, no dead code, no new dependency without a reason.
- Compare every model with a simple baseline, tested fairly (no leakage). Every number quoted comes from actual output; never fabricate data.
- Change only the project folder you are working on (plus its row in the top-level README table).
- Never mention AI assistance. Commit as "Aman Chhetri <amanchhetri.aus@gmail.com>".
