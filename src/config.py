"""Project-wide paths and constants. Change things here, not inside the scripts."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
PROCESSED = ROOT / "data" / "processed"
AIRLINE_MAP_CSV = ROOT / "dbt" / "seeds" / "airline_map.csv"

# The DGCA monthly reports we expect to have: Jan 2024 .. Oct 2026
FIRST_MONTH = (2024, 1)
LAST_MONTH = (2026, 10)


def expected_months():
    """List of (year, month) pairs from FIRST_MONTH to LAST_MONTH, inclusive."""
    y, m = FIRST_MONTH
    out = []
    while (y, m) <= LAST_MONTH:
        out.append((y, m))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out
