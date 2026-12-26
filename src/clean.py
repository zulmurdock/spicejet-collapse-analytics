"""Cleaning: standardise airline names, remove duplicate months, keep a record of revisions.

Raw extraction keeps everything exactly as it appeared. This module is where decisions are made,
and every decision is written down here:

  RULE 1: airline names are mapped with dbt/seeds/airline_map.csv (one place to fix names).
  RULE 2: DGCA repeats each month in every later report of the same year. If the figures differ,
          we KEEP THE LATEST REPORT (most revised) and write the differences to revisions.csv.
  RULE 3: missing values stay missing (NULL). We never fill them with 0.
"""
import pandas as pd

from src.utils import is_known_airline, standardise_airline


def add_airline_columns(df, raw_col="airline_raw"):
    """Add 'airline' and 'airline_group' columns; drop airline_raw. Returns (df, unmapped_names)."""
    df = df.copy()
    mapped = df[raw_col].map(standardise_airline)
    df["airline"] = mapped.map(lambda t: t[0])
    df["airline_group"] = mapped.map(lambda t: t[1])
    unmapped = sorted({r for r in df[raw_col].unique() if not is_known_airline(r)})
    return df.drop(columns=[raw_col]), unmapped


def _dedupe_keep_latest(df, key, value_cols, tolerances):
    """Keep the row from the latest report for each key; also return rows that were revised."""
    df = df.sort_values(["report_year", "report_month"]).copy()
    revised = []
    for k, grp in df.groupby(key, sort=False):
        if len(grp) < 2:
            continue
        changed = {c: (grp[c].min(), grp[c].max()) for c in value_cols
                   if grp[c].notna().any() and (grp[c].max() - grp[c].min()) > tolerances[c]}
        if changed:
            rec = dict(zip(key, k if isinstance(k, tuple) else (k,)))
            rec["n_reports"] = len(grp)
            for c, (lo, hi) in changed.items():
                rec[f"{c}_min"], rec[f"{c}_max"] = lo, hi
            revised.append(rec)
    latest = df.drop_duplicates(key, keep="last")
    return latest, pd.DataFrame(revised)


def clean_market_share(raw):
    df, unmapped = add_airline_columns(raw)
    df, revisions = _dedupe_keep_latest(df, ["month_start", "airline"], ["pax_lakh", "market_share_pct"],
                                        {"pax_lakh": 0.005, "market_share_pct": 0.05})
    cols = ["year", "month", "month_start", "airline", "airline_group", "pax_lakh", "market_share_pct", "source_file"]
    return df[cols].sort_values(["month_start", "airline"]).reset_index(drop=True), revisions, unmapped


def clean_load_factor(raw):
    df, unmapped = add_airline_columns(raw)
    df, revisions = _dedupe_keep_latest(df, ["month_start", "airline"], ["load_factor_pct"], {"load_factor_pct": 0.05})
    cols = ["year", "month", "month_start", "airline", "airline_group", "load_factor_pct", "source_file"]
    return df[cols].sort_values(["month_start", "airline"]).reset_index(drop=True), revisions, unmapped


def clean_ops(raw):
    """Operations metrics: one row per (month, airline, metric). Industry-wide rows get airline 'Industry'."""
    df, unmapped = add_airline_columns(raw)
    cols = ["month_start", "airline", "airline_group", "metric", "value", "otp_airports", "source_file"]
    out = df[cols].drop_duplicates(["month_start", "airline", "metric"], keep="last")
    return out.sort_values(["month_start", "metric", "airline"]).reset_index(drop=True), unmapped


def clean_handbook_pax(raw):
    df, unmapped = add_airline_columns(raw)
    df = df.sort_values(["handbook"]).copy()
    revisions = []
    for (fy, airline), grp in df.groupby(["fiscal_year", "airline"]):
        if len(grp) > 1 and (grp.passengers.nunique(dropna=True) > 1 or grp.pax_load_factor_pct.nunique(dropna=True) > 1):
            revisions.append(dict(fiscal_year=fy, airline=airline, handbooks=",".join(grp.handbook),
                                  passengers=",".join(map(str, grp.passengers)),
                                  load_factor=",".join(map(str, grp.pax_load_factor_pct))))
    latest = df.drop_duplicates(["fiscal_year", "airline"], keep="last")
    cols = ["fiscal_year", "airline", "airline_group", "passengers", "pax_load_factor_pct", "is_provisional", "handbook", "source_file"]
    return latest[cols].sort_values(["fiscal_year", "airline"]).reset_index(drop=True), pd.DataFrame(revisions), unmapped


def clean_handbook_fin(raw):
    df, unmapped = add_airline_columns(raw)
    return df.sort_values(["fiscal_year", "airline"]).reset_index(drop=True), unmapped
