# Beginner guide: the SpiceJet analytics project

You do not need to understand everything on day one. Follow the steps in order. After each
step there is a check so you know it worked. When something fails, read the last 5 lines of the
error message first; it usually names the problem.

The big picture:

```
 raw files (PDF, xlsx, docx)
        |  Python: extract + clean + validate         (src/)
        v
 data/processed/*.csv                                 (clean tables)
        |  Python: load                               (src/load/)
        v
 Snowflake RAW schema                                 (untouched copy)
        |  dbt: staging views -> mart tables + tests  (dbt/)
        v
 Snowflake MARTS schema  ->  Power BI dashboard  ->  written findings
```

Why this shape? Python is good at messy files (PDFs). SQL and dbt are good at
reshaping clean tables and testing them. Splitting the work this way is how real data teams work,
and it is what you can talk about in interviews.

---

## Step 0. Install the tools (30 minutes, once)

1. Install Python 3.11 or newer from python.org. Tick "Add Python to PATH" on Windows.
2. Install VS Code and Git.
3. Unzip this project. Open the folder in VS Code. Open a terminal (Terminal > New Terminal).
4. Create a virtual environment (a private box for this project's packages):

   ```
   python -m venv .venv
   .venv\Scripts\activate          # Windows
   source .venv/bin/activate       # Mac / Linux
   pip install -r requirements.txt
   ```

Check: `python -m pytest -q` runs. Some tests say "skipped" until you add the PDFs. That is fine.

## Step 1. Put the raw files in place

Copy your files into these folders. Do not rename them.

| Folder | What goes in |
|---|---|
| `data/raw/dgca_monthly/` | the 34 monthly DGCA PDFs, named like `dgca_traffic_2024_01.pdf` ... `dgca_traffic_2026_10.pdf` |
| `data/raw/spicejet_monthly/` | `spicejet24.xlsx`, `spicejet25.xlsx`, `spicejet26.xlsx` |
| `data/raw/screener/` | `SpiceJet.xlsx` (the Screener export) |
| `data/raw/handbooks/` | the four DGCA Handbook .docx files |

The month in each PDF filename is checked against the month printed inside the PDF. If you
rename a file wrongly, the pipeline tells you.

## Step 2. Run the pipeline

```
python -m src.pipeline
```

The first run takes about 2 to 3 minutes (reading 34 PDFs is slow). The text is cached, so later runs take
seconds. At the end you should see `15/15 checks passed`.

Open `data/processed/` and look at the CSVs in Excel. Also open `extraction_log.csv` (one row per
PDF) and `validation_report.csv` (what was checked). A data project is only as good as its checks.

## Step 3. Read the code in this order

Spend a day reading, not writing. For each file, read the docstring at the top first.

1. `src/config.py` and `src/utils.py`: paths and small helpers. `tests/test_utils.py` shows what each helper does.
2. `src/extract/spicejet_xlsx.py`: the easiest extractor. Excel in, tidy table out.
3. `src/extract/screener.py`: reshaping a wide sheet into a long table.
4. `src/extract/dgca_pdf.py`: the hard one. The comments explain each gotcha: wrapped lines,
   footnote asterisks, a changing number of airline columns, charts that come out as text.
5. `src/clean.py`: renames airlines using `dbt/seeds/airline_map.csv`, removes duplicates,
   keeps the latest report when a month is revised.
6. `src/validate.py`: the 15 checks. Each is a question you ask of the data ("do shares add to 100?").

### Exercises (these are what make it yours)

Do these before you show the project to anyone. Each one is small.

1. In `utils.py`, break `parse_number` on purpose (return 0 for "-"). Run pytest. Watch the test fail. Undo it.
2. Add a new validation check in `validate.py`: "SpiceJet share is never above 10%". Run the pipeline.
3. Add a new airline spelling to `dbt/seeds/airline_map.csv` and re-run. Find where it appears.
4. In `dgca_pdf.py`, find where `MARKET_SHARE_COLUMNS` is defined. Write down in your own words why it is keyed by (year, number of columns).
5. Pick one month, open the PDF, and check three numbers by eye against `dgca_market_share.csv`.

## Step 4. Try dbt locally first (free, no account)

```
python scripts/load_duckdb.py
cd dbt
copy profiles.yml.example profiles.yml      # Mac/Linux: cp
dbt seed --profiles-dir .
dbt build --profiles-dir .
```

(or just `make dbt-local` if you have `make`.)

Check: the last line says `PASS=50 ... ERROR=0`. dbt built seven staging views, nine mart tables and
ran 50 checks.

Now read the SQL in `dbt/models/`:

* `staging/` : one file per raw table. Rename, cast types, nothing clever.
* `marts/fct_airline_month.sql`: one row per airline per month. Notice how metrics are pivoted from rows to columns with `max(case when ...)`.
* `marts/fct_financials_annual.sql`: ratios are computed here once, not in Power BI.
* `marts/mart_spicejet_vs_peers.sql`: window functions (`lag`, `avg ... over`) for month-on-month and 3-month averages.
* `tests/`: four "singular tests". A test is just a query that should return zero rows.
* `models/*/schema.yml`: simple tests (`not_null`, `unique`, `relationships`) and descriptions.

Run `dbt docs generate` then `dbt docs serve --profiles-dir .` for a clickable lineage graph.
A screenshot of it is a great README image.

Query the result in Python to explore:

```python
import duckdb
con = duckdb.connect("data/local.duckdb", read_only=True)
con.sql("select * from marts.mart_spicejet_vs_peers order by month_start").df()
```

## Step 5. Move to Snowflake

1. Create a free trial account at snowflake.com. Note your account identifier.
2. Open `sql/00_snowflake_setup.sql` in a Snowflake worksheet. Replace `YOUR_SNOWFLAKE_USERNAME`. Run it all. It makes a tiny warehouse that switches itself off after 60 seconds.
3. Copy `.env.example` to `.env`. Fill in account, user, password. **Never commit `.env`.** It is already in `.gitignore`.
4. Test the plan without logging in: `python -m src.load.snowflake_loader --dry-run`
5. Load for real: `python -m src.load.snowflake_loader`
6. In `dbt/profiles.yml` set `target: snowflake`. Set the same variables in your terminal, for example
   (PowerShell) `$env:SNOWFLAKE_ACCOUNT="..."`, or load them from `.env` with your editor.
7. `cd dbt && dbt seed --profiles-dir . && dbt build --profiles-dir .`

Check in Snowflake: schemas `RAW`, `STAGING`, `MARTS` exist, and `SELECT * FROM SPICEJET.MARTS.MART_SPICEJET_VS_PEERS` returns 34 rows.

Honest note: the Snowflake loader and the Snowflake profile were written and checked without a live Snowflake
account. The DuckDB run proves the SQL logic. If Snowflake gives an error, it is most likely a typo in `.env`
or a missing grant. Read the message, fix, re-run. Fixing it yourself is useful interview material.

Cost: an X-Small warehouse costs roughly 1 credit per hour only while running, and trial credits
are generous. Do not leave other warehouses running. Check the Snowflake "Admin > Cost" page once.

## Step 6. The analysis: what went wrong, and where

Your data tells a story in this order. Write each as a question, answer it with a query or chart,
and keep the answer honest about what the data can and cannot prove.

1. **Did SpiceJet lose passengers or just fill fewer seats?** Compare `spicejet_pax_lakh` and `spicejet_load_factor_pct`. (Hint from the data: load factor stayed high, so capacity shrank.)
2. **When did reliability break?** Plot OTP and cancellation rate against the industry (`otp_gap_vs_industry_pts`, `cancellation_gap_vs_industry_pts`). Which moved first? Remember OTP was measured at 4, then 6, then 10 airports; use the gap or `otp_airports` and say so.
3. **Where did the share go?** Plot `share_3m_avg` for SpiceJet, IndiGo and Air India Group. Careful: the 2024 merger moves share between Air India, Vistara and AIX Connect. Use the group table.
4. **Was money the problem before the flights were?** Use `fct_financials_annual`: operating margin, interest coverage, net worth. Interest coverage below 1 means profits did not cover interest.
5. **Costs.** Fuel and employee cost as % of sales. FY26 has `cost_lines_regrouped = true`; say that you did not compare individual cost lines across that break.
6. **Timeline.** `dbt/seeds/events.csv` has dated events with `verified = false`. Check each date against two sources, fix them, set `verified` to true, and only then put them on a chart.

What this data does NOT tell you: why lessors acted, fuel prices, route-level problems, or fleet
groundings. Say that in your README. Saying what you could not prove makes the project more credible, not less.

## Step 7. Dashboard

Power BI: Get Data > Snowflake (server = your account URL, warehouse = SPICEJET_WH) and import the
`MARTS` tables. Build three pages: (1) the share and passenger collapse, (2) reliability vs industry,
(3) financial health. Put one sentence of finding as the title of each chart.
Alternative if you want a free option: a Streamlit app reading the same tables.

## Step 8. Git and GitHub

```
git init
git add .
git status          # check that .env and data/raw are NOT listed
git commit -m "SpiceJet analytics pipeline"
```

Create an empty repository on GitHub and follow the "push an existing repository" commands it shows.
Raw PDFs and the data folders are git-ignored on purpose. Add a note in the README on where to get them.

## Step 9. README

Your README is the first thing a recruiter opens. Include: a one-paragraph question, an architecture
picture (copy the diagram above), how to run it in 5 commands, 3 to 5 findings with charts, data
quality checks, limitations, and what you would do next. Be precise: say "DGCA monthly reports Jan 2024
to Oct 2026" not "airline data".

Optional later: add a GitHub Action that runs `pytest` on every push (a file at
`.github/workflows/test.yml`). It shows you care about quality.

## Step 10. Resume bullets (write these only after you have done the work)

Fill in real numbers from your own results. Templates:

* Built a Python ELT pipeline that parses [34] DGCA monthly PDF reports, Excel and Word sources into [7] clean tables, with [15] automated validation checks (share totals, cross-source reconciliation).
* Modelled the data in Snowflake with dbt ([N] models, [N] tests, documented lineage) to analyse the collapse of SpiceJet's market share from [x]% to [y]%.
* Identified that [your finding], using [method], and presented it in a Power BI dashboard.

Do not claim anything you cannot explain line by line. In an interview, "this broke and here is how I found
and fixed it" (for example, DGCA changing the number of columns between months) is the strongest story you have.

## If you get stuck

* `ModuleNotFoundError`: your virtual environment is not active. Re-run the activate line from Step 0.
* `No such file` for a PDF: check the name and folder in Step 1.
* A validation check fails: open `validation_report.csv`, read the detail column, open the PDF for that month.
* dbt says it cannot find the profile: you are not in the `dbt` folder, or `profiles.yml` is missing.
