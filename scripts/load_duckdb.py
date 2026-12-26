"""Load the processed CSVs into a local DuckDB file (free, no account needed).

Lets you build and test the dbt project on your own laptop BEFORE touching Snowflake.
    python scripts/load_duckdb.py
Creates data/local.duckdb with a schema called `raw` holding the same tables the Snowflake
loader creates.
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "local.duckdb"
TABLES = {
    "dgca_market_share": "dgca_market_share.csv",
    "dgca_load_factor": "dgca_load_factor.csv",
    "dgca_ops": "dgca_ops.csv",
    "spicejet_traffic": "spicejet_traffic.csv",
    "screener_financials": "screener_financials.csv",
    "handbook_airline_year": "handbook_airline_year.csv",
    "handbook_financials": "handbook_financials.csv",
}

con = duckdb.connect(str(DB))
con.execute("CREATE SCHEMA IF NOT EXISTS raw")
for table, csv in TABLES.items():
    path = ROOT / "data" / "processed" / csv
    con.execute(f"CREATE OR REPLACE TABLE raw.{table} AS SELECT * FROM read_csv_auto('{path}')")
    n = con.execute(f"SELECT count(*) FROM raw.{table}").fetchone()[0]
    print(f"raw.{table}: {n} rows")
con.close()
