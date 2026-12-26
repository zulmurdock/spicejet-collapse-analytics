"""Load the cleaned CSVs from data/processed/ into Snowflake RAW tables.

Usage:
    python -m src.load.snowflake_loader --dry-run     # just show what WOULD be loaded (no login needed)
    python -m src.load.snowflake_loader               # really load (needs a filled-in .env)

Safe to re-run: every table is replaced (overwrite=True), so you never get duplicate rows.

NOTE FOR YOU: this file was written without access to a live Snowflake account, so it is
untested against one. The first real run is your test. If it errors, read the message
carefully (usually a wrong account id, role or warehouse name in .env) and fix .env first.
"""
import argparse
import os

import pandas as pd
from dotenv import load_dotenv

from src.config import PROCESSED

# CSV file -> RAW table name. Only the tables dbt needs are loaded.
TABLES = {
    "dgca_market_share.csv": "DGCA_MARKET_SHARE",
    "dgca_load_factor.csv": "DGCA_LOAD_FACTOR",
    "dgca_ops.csv": "DGCA_OPS",
    "spicejet_traffic.csv": "SPICEJET_TRAFFIC",
    "screener_financials.csv": "SCREENER_FINANCIALS",
    "handbook_airline_year.csv": "HANDBOOK_AIRLINE_YEAR",
    "handbook_financials.csv": "HANDBOOK_FINANCIALS",
}


def connect():
    """Open a Snowflake connection using values from the .env file (never hard-code passwords)."""
    import snowflake.connector  # imported here so --dry-run works without the package configured

    load_dotenv()
    needed = ["SNOWFLAKE_ACCOUNT", "SNOWFLAKE_USER", "SNOWFLAKE_PASSWORD"]
    missing = [k for k in needed if not os.getenv(k)]
    if missing:
        raise SystemExit(f"Missing in .env: {missing}. Copy .env.example to .env and fill it in.")
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        role=os.getenv("SNOWFLAKE_ROLE", "SPICEJET_LOADER"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE", "SPICEJET_WH"),
        database=os.getenv("SNOWFLAKE_DATABASE", "SPICEJET"),
        schema=os.getenv("SNOWFLAKE_SCHEMA", "RAW"),
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="print the plan, load nothing")
    args = parser.parse_args()

    frames = {}
    for csv_name, table in TABLES.items():
        path = PROCESSED / csv_name
        if not path.exists():
            raise SystemExit(f"{path} not found. Run `python -m src.pipeline` first.")
        df = pd.read_csv(path)
        df.columns = [c.upper() for c in df.columns]   # Snowflake likes upper-case names
        frames[table] = df
        print(f"{csv_name:32s} -> RAW.{table:24s} {len(df):5d} rows, {len(df.columns)} columns")

    if args.dry_run:
        print("\nDry run: nothing was loaded.")
        return

    from snowflake.connector.pandas_tools import write_pandas

    conn = connect()
    try:
        for table, df in frames.items():
            ok, _, nrows, _ = write_pandas(
                conn, df, table_name=table,
                auto_create_table=True, overwrite=True, quote_identifiers=False,
            )
            print(f"loaded {table}: {nrows} rows (success={ok})")
    finally:
        conn.close()
    print("Done. Now run: cd dbt && dbt seed && dbt build")


if __name__ == "__main__":
    main()
