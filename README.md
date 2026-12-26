# The collapse of SpiceJet: an end-to-end analytics project

**Question:** what went wrong at SpiceJet, and where? Evidence from DGCA monthly traffic reports
(Jan 2024 to Oct 2026), SpiceJet's own traffic statistics, the DGCA Handbook on Civil Aviation and
SpiceJet's financial statements.

> Status note: as of mid December 2026 SpiceJet faces insolvency petitions and suspended flights
> but is not formally declared bankrupt. Keep that wording in your write-up.

## Architecture

```
PDF / xlsx / docx  ->  Python (extract, clean, validate)  ->  CSV  ->  Snowflake RAW
                                                                          |
                                                       dbt staging -> marts (+ tests, docs)
                                                                          |
                                                                  Power BI dashboard
```

## Run it

```
pip install -r requirements.txt
python -m src.pipeline              # extract, clean, validate (needs data/raw/, see docs/GUIDE.md)
python -m pytest -q                 # unit tests
python scripts/load_duckdb.py       # free local warehouse
cd dbt && dbt build --profiles-dir .   # models + 50 tests (copy profiles.yml.example first)
```

Full beginner walkthrough, exercises and the Snowflake steps: **[docs/GUIDE.md](docs/GUIDE.md)**.

## What is in the repo

| Path | Purpose |
|---|---|
| `src/extract/` | one extractor per source (DGCA PDFs, SpiceJet xlsx, Screener, Handbook docx) |
| `src/clean.py`, `src/validate.py` | cleaning rules and 15 data quality checks |
| `src/load/snowflake_loader.py` | loads processed CSVs into Snowflake RAW (`--dry-run` supported) |
| `sql/00_snowflake_setup.sql` | warehouse, database, schemas, role |
| `dbt/` | staging views, mart tables, seeds, singular and generic tests |
| `answer_key/` | reference output of the pipeline, to compare against your own run |
| `tests/` | pytest tests |

## Data quality

The pipeline reconciles independent sources: DGCA PDF passengers vs SpiceJet's own Excel files (worst gap
about 1,600 passengers over 34 months), DGCA Handbook annual totals vs the sum of monthly figures
(within 0.01%), balance sheet identity, and quarterly vs annual profit.

## Data sources

All inputs are public. Source files are not committed; download them and place them
in the folders below (see data/README.md).

| Folder | Source | How to get it |
|---|---|---|
| data/raw/dgca_monthly/ | DGCA monthly domestic traffic reports | dgca.gov.in > Data & Reports > Aviation Data and Statistics > Air Transport > Domestic Air Transport > Monthly Statistics. Download one PDF per month (Jan 2024 to Oct 2026) and rename to dgca_traffic_YYYY_MM.pdf. |
| data/raw/handbooks/ | DGCA Handbook on Civil Aviation Statistics | Same section: Air Transport > Civil Aviation Statistics - Handbook. Files used: 2022-23, 2023-24, 2024-25, 2025-26. |
| data/raw/screener/ | SpiceJet financial statements (annual and quarterly, consolidated) | screener.in/company/SPICEJET/consolidated/ > "Export to Excel". Save as SpiceJet.xlsx. |
| data/raw/spicejet_monthly/ | SpiceJet monthly traffic and operating statistics (scheduled domestic services), one workbook per year, published by DGCA | dgca.gov.in > Data & Reports > Aviation Data and Statistics > Air Transport > Domestic Air Transport > Monthly Statistics. Open each year (2024, 2025, 2026), select SpiceJet, download the workbook, and save as spicejet24.xlsx, spicejet25.xlsx and spicejet26.xlsx. |
The pipeline checks that the month printed inside each PDF matches the month in its filename,
so a wrongly named file is caught.


## Known limitations

* DGCA publishes no industry-wide on-time figure. `otp_pct_weighted` is a passenger-weighted proxy.
* OTP is measured at 4 airports in 2024, 6 in 2025 and 10 in 2026, so levels are not comparable across years.
* Screener regrouped cost lines in FY26; individual cost lines are not comparable across that break.
* The events timeline in `dbt/seeds/events.csv` is unverified until you check each date against two sources.
* Snowflake loading was not tested against a live account; the dbt models were tested on DuckDB.
