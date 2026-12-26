"""Extract annual and quarterly financials from a Screener.in Excel export.

Only the 'Data Sheet' tab holds real numbers (the other tabs are formulas that read from it).
The sheet is a long list of blocks: 'PROFIT & LOSS', 'Quarters', 'BALANCE SHEET', 'CASH FLOW:' ...
Each block starts with a 'Report Date' row (the period end dates), followed by one row per line
item. We turn that into a TIDY table: one row per (statement, period_end, line_item).
Values are in Rs crore unless the unit column says otherwise.
"""
import datetime as dt
import re
from pathlib import Path

import openpyxl
import pandas as pd

from src.utils import parse_number

SECTIONS = {
    "PROFIT & LOSS": "annual_pnl",
    "Quarters": "quarterly_pnl",
    "BALANCE SHEET": "balance_sheet",
    "CASH FLOW:": "cash_flow",
}
UNITS = {"no_of_equity_shares": "shares", "face_value": "INR", "price": "INR", "eps": "INR",
         "adjusted_equity_shares_in_cr": "crore shares", "dividend_amount": "INR crore"}


def snake(label):
    return re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")


def extract_file(path):
    ws = openpyxl.load_workbook(str(path), data_only=True)["Data Sheet"]
    rows, section, dates = [], None, None
    for r in ws.iter_rows(values_only=True):
        label = r[0]
        if not isinstance(label, str) or not label.strip():
            continue
        label = label.strip()
        if label in SECTIONS:
            section, dates = SECTIONS[label], None
            continue
        if label == "Report Date":
            dates = [c.date().isoformat() if isinstance(c, dt.datetime) else None for c in r[1:]]
            continue
        if label == "PRICE:":                       # share price row sits under the cash flow dates
            item, stmt = "price", "market"
        elif label.endswith(":") or label in ("META", "DERIVED:") or section is None or dates is None:
            continue
        else:
            item, stmt = snake(label), section
        for date, value in zip(dates, r[1:]):
            num = parse_number(value)
            if date and num is not None:
                rows.append(dict(statement=stmt, period_end=date, line_item=item, value=num,
                                 unit=UNITS.get(item, "INR crore"), source_file=Path(path).name))
    return pd.DataFrame(rows)


def extract_folder(folder):
    frames = [extract_file(p) for p in sorted(Path(folder).glob("*.xlsx"))]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
