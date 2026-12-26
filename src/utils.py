"""Small helper functions used everywhere. Each one is tested in tests/test_utils.py."""
import re
from functools import lru_cache

import pandas as pd

from src.config import AIRLINE_MAP_CSV

MONTH_ABBR = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
MONTH_FULL = ["January", "February", "March", "April", "May", "June", "July",
              "August", "September", "October", "November", "December"]


def parse_number(token):
    """Turn a messy cell/token into a float, or None if there is no value.

    Handles: '1,234.5' (commas, also Indian style 2,24,95,187), '4.15*' (footnote marks),
    '-' or '' (no data), '83.8%' (percent signs).
    """
    if token is None:
        return None
    if isinstance(token, (int, float)):
        return float(token)
    text = str(token).replace(",", "").replace("*", "").replace("%", "").strip()
    if text in ("", "-", "--", "NA", "N/A", "NIL"):
        return None
    try:
        return float(text)
    except ValueError:
        return None


def month_start(year, month):
    """First day of a month as an ISO string, e.g. (2024, 6) -> '2024-06-01'."""
    return f"{int(year):04d}-{int(month):02d}-01"


def month_number(label):
    """'JUNE' -> 6, 'Nov*' -> 11, 'sep' -> 9. Returns None if it is not a month label."""
    text = re.sub(r"[^A-Za-z]", "", str(label)).upper()[:3]
    return MONTH_ABBR.index(text) + 1 if text in MONTH_ABBR else None


def normalise_name(raw):
    """'Air India*' -> 'AIR INDIA', ' Spice  Jet ' -> 'SPICE JET'. Used as the lookup key."""
    return re.sub(r"\s+", " ", str(raw).replace("*", "")).strip().upper()


@lru_cache(maxsize=1)
def _airline_map():
    df = pd.read_csv(AIRLINE_MAP_CSV)
    return {r.raw_name: (r.airline, r.airline_group) for r in df.itertuples()}


def standardise_airline(raw):
    """Return (airline, airline_group) for any raw name. Unknown names are kept (title-cased)
    and reported by clean.py so you can add them to dbt/seeds/airline_map.csv."""
    key = normalise_name(raw)
    mapped = _airline_map().get(key)
    if mapped:
        return mapped
    return (str(raw).replace("*", "").strip(), str(raw).replace("*", "").strip())


def is_known_airline(raw):
    return normalise_name(raw) in _airline_map()
