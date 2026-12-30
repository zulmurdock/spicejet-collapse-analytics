# SpiceJet: anatomy of a collapse

![tests](https://github.com/zulmurdock/spicejet-collapse-analytics/actions/workflows/test.yml/badge.svg)

**An end-to-end data project: PDFs to Python to Snowflake to dbt to Power BI.**

In January 2024, SpiceJet carried **7.40 lakh passengers a month**. By October 2026 it carried **1.39 lakh**.
This project asks what the public data can and cannot say about how that happened.

> **A note on wording.** As of mid-December 2026, SpiceJet faces insolvency petitions and has suspended
> scheduled flights, but it is **not formally declared bankrupt**. This project says "collapse", not "bankruptcy",
> and the status may have changed since.
---

---

## The answer in 60 seconds

| Question | What the data shows |
|---|---|
| Did it lose passengers, or just fill fewer seats? | Passengers fell **81%** (7.40 to 1.39 lakh). Load factor stayed between roughly 80% and 95%, so the planes were not emptier. This is consistent with a smaller fleet or schedule. |
| Where did the market share go? | SpiceJet fell from **5.6% to 1.0%** (low of 0.6% in Sep 2026). IndiGo and the Air India Group held steady. |
| When did reliability break? | On-time performance slid to **43% in March 2026 and 31% in April**, months before cancellations hit **21% in August**. The industry cancelled 0.84% in October 2026; SpiceJet cancelled 18.0%. |
| Was money a problem before the flights were? | Sales fell **62%** from the FY20 peak (Rs 12,375 cr) to Rs 4,719 cr in FY26. SpiceJet made a profit in only **3 of 10 years**, net worth was negative in **all 10**, and interest coverage was below 1x in **7 of 10**. |
| So why did it collapse? | **The data cannot say.** There is no fleet, lease, fare or cash-flow data here, so causes cannot be measured. The project shows what happened and where the evidence stops. |

---

[![Architecture diagram of zulmurdock/spicejet-collapse-analytics](https://gitdiagram.com/zulmurdock/spicejet-collapse-analytics/diagram.png)](https://gitdiagram.com/zulmurdock/spicejet-collapse-analytics?utm_source=readme&utm_medium=picture)

---
## The dashboard

Four Power BI pages. Each chart title says what to notice.

### 1. Collapse: share and passengers
![Collapse page](screenshots/01-collapse.png)

### 2. Reliability: how it broke
![Reliability page](screenshots/02-reliability.png)

### 3. Finance: the money side
![Finance page](screenshots/03-finance.png)

### 4. Method: how we know, and the limits
![Method page](screenshots/04-method.png)

---

## How it works

```mermaid
flowchart LR
    A[DGCA PDFs, Excel, Word, Screener] --> B[Python: extract, clean, validate]
    B --> C[CSV files]
    C --> D[Snowflake RAW or local DuckDB]
    D --> E[dbt: staging views and mart tables, with tests]
    E --> F[Power BI dashboard]
```

| Step | Tool | What it does |
|---|---|---|
| Extract | Python, pdfplumber, openpyxl, python-docx | Reads 34 monthly DGCA PDFs, SpiceJet workbooks, DGCA Handbook files and a Screener export |
| Clean and check | pandas | Standardises airline names, handles report revisions, runs 15 data quality checks |
| Load | Snowflake (or DuckDB locally) | Keeps an untouched RAW copy of every table |
| Transform | dbt | 7 staging views, 9 mart tables, 2 seed files, 50 tests |
| Report | Power BI | 4 pages, a date table and a measures table |
| Test | pytest | 8 unit tests for the PDF parser and helpers |

---

## Data sources

All inputs are public. Source files are **not** committed; see [`data/README.md`](data/README.md) for exactly
where to download each one and where to put it.

| Source | Used for |
|---|---|
| DGCA monthly traffic reports (PDF), Jan 2024 to Oct 2026 | Market share, load factor, on-time performance, cancellations, delays |
| DGCA Handbook on Civil Aviation Statistics (Word) | Annual totals to cross-check the monthly numbers |
| SpiceJet monthly operating statistics, as filed with DGCA (Excel) | SpiceJet's own passenger and capacity figures |
| Screener.in export for SpiceJet (Excel) | Ten years of financial statements, FY17 to FY26 |

---

## Run it yourself

You need Python 3.10 or newer. No Snowflake account is required: the free local route uses DuckDB.

```bash
# 1. Get the code and install dependencies
git clone https://github.com/zulmurdock/spicejet-collapse-analytics.git
cd spicejet-collapse-analytics
python -m venv .venv
.venv\Scripts\activate          # Windows. On Mac or Linux: source .venv/bin/activate
pip install -r requirements.txt

# 2. Add the raw files (see data/README.md), then check the tests pass
python -m pytest -q             # 8 passed

# 3. Extract, clean and validate. Writes CSVs to data/processed/
python -m src.pipeline          # prints 15 checks; see data/processed/validation_report.csv

# 4. Build the models locally and run all dbt tests
python scripts/load_duckdb.py
copy dbt\profiles.yml.example dbt\profiles.yml     # Mac or Linux: cp
cd dbt
dbt build --target duckdb_dev --profiles-dir .     # models plus 50 tests
```

**Using Snowflake instead:** copy `.env.example` to `.env` and fill in your details, run `sql/00_snowflake_setup.sql`
in Snowflake, then `python -m src.load.snowflake_loader` (add `--dry-run` first), and `dbt build --target snowflake --profiles-dir .`.
Never commit `.env`.

For a slower, beginner-friendly walkthrough, see [`docs/GUIDE.md`](docs/GUIDE.md).

---

## Data quality: how I know the numbers are right

* **Two sources, one answer.** DGCA PDF passenger counts are compared against SpiceJet's own filed workbooks.
  The worst gap across 34 months is about 1,600 passengers.
* **Monthly adds up to annual.** DGCA Handbook yearly totals match the sum of the monthly figures within 0.01%.
* **Accounting checks.** The balance sheet identity holds, and quarterly profit reconciles to annual profit.
* **Nothing silently missing.** The pipeline checks that all 34 expected months parsed and that the month inside
  each PDF matches its filename.
* **Every timeline event needs two sources.** Events with only one are marked in amber on the dashboard (3 of 16).
* **The dashboard was checked against the data.** Every figure on the Finance page was recomputed from the raw Screener export.

---

## Limitations, stated plainly

* **Causes are not measured.** There is no fleet, lease, fare or monthly cash-flow data.
* **No industry-wide on-time figure exists.** DGCA publishes none, so the industry line is a passenger-weighted proxy.
* **On-time performance is not comparable across years.** DGCA measured it at 4 airports in 2024, 6 in 2025 and 10 in 2026.
  Compare within a year, or use the gap to the industry.
* **FY26 cost lines were regrouped** by Screener, and the FY26 results carry an auditor's disclaimer of opinion.
  Individual cost lines are not compared across that break.
* **Debt-to-equity is left empty** when net worth is negative, because the ratio has no useful meaning then.
* **The timeline ends in mid-December 2026.** SpiceJet's situation was changing quickly.
* **Two ways to run the warehouse step.** The dbt logic is tested on local DuckDB so anyone can reproduce it for free; the Snowflake route is what fed the Power BI report.

---

## What is in the repo

```
src/            extractors (one per source), cleaning rules, 15 validation checks, Snowflake loader
dbt/            staging views, mart tables, seeds (airline names, events timeline), tests
sql/            Snowflake setup (warehouse, database, schemas, role)
scripts/        local DuckDB loader
tests/          pytest tests
answer_key/     reference output of the pipeline, to compare with your own run
dashboard/      Power BI file and PDF export
screenshots/    the four dashboard pages used above
docs/           beginner walkthrough
data/           where the raw files go (see data/README.md)
```

---

## What I would do next

* Add fleet and lease data, the missing piece needed to say *why*.
* Add a dbt date model and route-level traffic.
* Run the tests automatically on every push with GitHub Actions.

---

**Mohammadzulnoon Attar** · Sangli, Maharashtra · [GitHub](https://github.com/zulmurdock) · [LinkedIn](https://www.linkedin.com/in/zulnoonattar)
