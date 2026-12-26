"""Extract SpiceJet's own monthly operating statistics (ICAO ATR Form A) from DGCA's Excel files.

Each yearly file has ONE sheet ('Monthly_Template') holding FOUR tables stacked on top of each
other: scheduled domestic, scheduled international, non-scheduled (charter) domestic and
non-scheduled international. Each table has 12 month rows and a TOTAL row.
Approach: walk down the sheet; when we see a title row, remember which table we are in;
then read month rows until the next title.
"""
import logging
from pathlib import Path

import openpyxl
import pandas as pd

from src.utils import month_number, month_start, parse_number

log = logging.getLogger(__name__)

# Column positions in each month row (0 = first column) -> tidy column names
COLUMNS = {
    1: "departures",
    2: "block_hours",
    3: "km_flown_thousand",
    4: "passengers",
    5: "passenger_km_thousand",
    6: "available_seat_km_thousand",
    7: "pax_load_factor_pct",
    8: "freight_tonnes",
    9: "mail_tonnes",
    10: "cargo_tonnes_total",
    16: "weight_load_factor_pct",
}


def _segment(title):
    """'( Scheduled Domestic Services)' -> 'scheduled_domestic' etc."""
    t = "".join(ch for ch in title.lower() if ch.isalpha())
    if "nonscheduled" in t:
        return "nonscheduled_international" if "international" in t else "nonscheduled_domestic"
    return "scheduled_international" if "international" in t else "scheduled_domestic"


def extract_file(path):
    ws = openpyxl.load_workbook(str(path), data_only=True)["Monthly_Template"]
    rows, year, segment = [], None, None
    for r in ws.iter_rows(values_only=True):
        title = r[2]
        if isinstance(title, str) and "Monthly Traffic" in title:
            year, segment = int(r[0]), _segment(title)
            continue
        month = month_number(r[0]) if isinstance(r[0], str) else None
        if year is None or month is None or str(r[0]).strip().upper().startswith("TOTAL"):
            continue
        record = {name: parse_number(r[idx]) for idx, name in COLUMNS.items()}
        if record["passengers"] is None and record["departures"] is None:
            continue  # month not reported yet (e.g. Nov and Dec 2026)
        rows.append(dict(year=year, month=month, month_start=month_start(year, month),
                         segment=segment, source_file=Path(path).name, **record))
    return pd.DataFrame(rows)


def extract_folder(folder):
    frames = [extract_file(p) for p in sorted(Path(folder).glob("*.xlsx"))]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
