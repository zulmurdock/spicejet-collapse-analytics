"""Run the whole extract -> clean -> validate pipeline.

    python -m src.pipeline                 # reads data/raw/, writes data/processed/
    python -m src.pipeline --raw some/dir  # use another raw folder

Outputs in data/processed/: the cleaned tables (these become the Snowflake RAW tables),
plus extraction_log.csv, revisions.csv and validation_report.csv for your README.
"""
import argparse
import logging
import sys

import pandas as pd

from src import clean, validate
from src.config import PROCESSED, RAW, expected_months
from src.extract import dgca_pdf, handbook, screener, spicejet_xlsx

log = logging.getLogger("pipeline")


def run(raw=RAW, out=PROCESSED):
    out.mkdir(parents=True, exist_ok=True)

    # ---- 1. Extract ---------------------------------------------------------------
    ms_raw, lf_raw, ops_raw, pdf_log = dgca_pdf.extract_folder(raw / "dgca_monthly")
    sj = spicejet_xlsx.extract_folder(raw / "spicejet_monthly")
    sc = screener.extract_folder(raw / "screener")
    hb_pax_raw, hb_fin_raw, hb_log = handbook.extract_folder(raw / "handbooks")

    # Manifest check: did we get every expected report, and did every file parse?
    got = {(int(r.year), int(r.month)) for r in pdf_log.itertuples() if r.status == "ok"}
    missing = [m for m in expected_months() if m not in got]
    log.info("DGCA reports parsed: %d ok, %d failed, missing months: %s",
             (pdf_log.status == "ok").sum(), (pdf_log.status != "ok").sum(), missing)

    # ---- 2. Clean ---------------------------------------------------------------
    ms, rev_ms, un1 = clean.clean_market_share(ms_raw)
    lf, rev_lf, un2 = clean.clean_load_factor(lf_raw)
    ops, un3 = clean.clean_ops(ops_raw)
    hb_pax, rev_hb, un4 = clean.clean_handbook_pax(hb_pax_raw)
    hb_fin, un5 = clean.clean_handbook_fin(hb_fin_raw)
    unmapped = sorted(set(un1 + un2 + un3 + un4 + un5))
    if unmapped:
        log.warning("Airline names not in dbt/seeds/airline_map.csv (add them!): %s", unmapped)

    tables = {
        "dgca_market_share": ms, "dgca_load_factor": lf, "dgca_ops": ops,
        "spicejet_traffic": sj, "screener_financials": sc,
        "handbook_airline_year": hb_pax, "handbook_financials": hb_fin,
    }

    # ---- 3. Validate -------------------------------------------------------------
    report = validate.run_all(tables)

    # ---- 4. Write -------------------------------------------------------------
    for name, df in tables.items():
        df.to_csv(out / f"{name}.csv", index=False)
    pdf_log.to_csv(out / "extraction_log.csv", index=False)
    pd.concat([rev_ms.assign(table="market_share"), rev_lf.assign(table="load_factor")], ignore_index=True).to_csv(out / "revisions.csv", index=False)
    rev_hb.to_csv(out / "revisions_handbook.csv", index=False)
    report.to_csv(out / "validation_report.csv", index=False)

    print("\n=== Tables written to", out, "===")
    for name, df in tables.items():
        print(f"  {name:24s} {len(df):6d} rows")
    print(f"  revisions (DGCA monthly): {len(rev_ms) + len(rev_lf)} airline-months; handbook: {len(rev_hb)}")
    print("\n=== Validation ===")
    for r in report.itertuples():
        print(f"  [{'PASS' if r.passed else 'FAIL'}] {r.check}   ({r.detail})")
    failed = int((~report.passed).sum())
    print(f"\n{len(report) - failed}/{len(report)} checks passed")
    return failed == 0 and not missing and not (pdf_log.status != "ok").any()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(RAW))
    ap.add_argument("--out", default=str(PROCESSED))
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    from pathlib import Path
    sys.exit(0 if run(Path(args.raw), Path(args.out)) else 1)
