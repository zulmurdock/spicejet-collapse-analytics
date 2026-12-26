"""Extract tables from DGCA "Performance of domestic airlines" monthly report PDFs.

What one report contains (and what we take from it):
  * Market share table  : passengers (lakh) and share (%) per airline, for EVERY month of the
                          year so far (cumulative). -> dgca_market_share
  * Load factor table   : passenger load factor (%) per airline per month so far. -> dgca_load_factor
  * Charts (this month only): cancellation rate, on-time performance (OTP), flights delayed
                          more than 2 hours, complaints per 10,000 passengers. -> dgca_ops

Read this file top to bottom. The functions are small on purpose, and each one does one job.
"""
import logging
import re
from pathlib import Path

import pandas as pd
import pdfplumber

from src.config import INTERIM
from src.utils import MONTH_ABBR, MONTH_FULL, month_start, parse_number

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------------------
# 1. Which airline is in which column?
# ---------------------------------------------------------------------------------------
# The PDF text gives us rows of numbers but the airline names are in a wrapped header that is
# hard to read reliably. The number of airlines changed over time, so we use a small lookup
# keyed by (year, number_of_numbers_in_a_row). We CHECK the result later (validate.py): shares
# must add up to 100 and pax / total pax must match the printed share. A wrong column order
# would fail those checks, so mistakes cannot hide.
_BASE_2024_MS = ["Alliance Air", "Air India", "Vistara", "AIX Connect", "Akasa Air", "Indigo",
                 "SpiceJet", "Fly Big", "Indiaone Air", "Star Air"]
_BASE_2024_LF = ["Alliance Air", "AIX Connect", "Air India", "Akasa Air", "Indigo", "SpiceJet",
                 "Vistara", "Fly Big", "Indiaone Air", "Star Air"]  # different order!
_2025 = ["Alliance Air", "Air India Group", "Akasa Air", "Indigo", "SpiceJet", "Fly Big",
         "Fly91", "Indiaone Air", "Star Air"]
_2026 = ["Alliance Air", "Air India Group", "Akasa Air", "Indigo", "SpiceJet", "Fly91",
         "Indiaone Air", "Star Air"]

MARKET_SHARE_COLUMNS = {
    (2024, 10): _BASE_2024_MS,                         # Jan 2024: no Zoom, no Fly91 yet
    (2024, 11): _BASE_2024_MS + ["Zoom"],              # Feb 2024: Zoom added
    (2024, 12): _BASE_2024_MS + ["Zoom", "Fly91"],     # Mar 2024 onwards
    (2025, 9): _2025,
    (2026, 8): _2026,
}
LOAD_FACTOR_COLUMNS = {
    (2024, 10): _BASE_2024_LF,
    (2024, 11): _BASE_2024_LF + ["Zoom"],
    (2024, 12): _BASE_2024_LF + ["Zoom", "Fly91"],
    (2025, 9): _2025,
    (2026, 8): _2026,
}

OTP_AIRPORT_WORDS = {"four": 4, "six": 6, "ten": 10}


# ---------------------------------------------------------------------------------------
# 2. Reading the PDF
# ---------------------------------------------------------------------------------------
def read_pdf(path, use_cache=True):
    """Return (full_text, n_pages, n_short_pages). 'Short' pages have almost no text, which
    can mean a scanned image page that we cannot read with this method.

    Reading a PDF with pdfplumber is slow (about 5 seconds per report), so the text is cached in
    data/interim/text_cache/. Delete that folder if you ever want to force a fresh read."""
    path = Path(path)
    cache = INTERIM / "text_cache" / (path.name + ".txt")
    if use_cache and cache.exists() and cache.stat().st_mtime >= path.stat().st_mtime:
        pages = cache.read_text(encoding="utf-8").split("\f")
    else:
        with pdfplumber.open(str(path)) as doc:
            pages = [(p.extract_text() or "") for p in doc.pages]
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text("\f".join(pages), encoding="utf-8")
    short = sum(1 for t in pages if len(t.strip()) < 150)
    return "\n".join(pages), len(pages), short


def report_month(text):
    """Find 'analysed for the month of October 2026' in the text -> (2026, 10)."""
    m = re.search(r"for the\s+month of\s+(\w+)\s+(\d{4})", text)
    if not m:
        raise ValueError("could not find 'for the month of <Month> <Year>' in the report")
    return int(m.group(2)), MONTH_FULL.index(m.group(1)) + 1


def _section(text, start_pattern, end_pattern):
    """Return the lines of text between two headings."""
    start = re.search(start_pattern, text)
    if not start:
        raise ValueError(f"section not found: {start_pattern}")
    rest = text[start.end():]
    end = re.search(end_pattern, rest)
    return (rest[: end.start()] if end else rest).splitlines()


# ---------------------------------------------------------------------------------------
# 3. Market share table and load factor table
# ---------------------------------------------------------------------------------------
_MONTH_TOKEN = r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|IstQtr|IIndQtr|IIIrdQtr|IVthQtr|TOTAL)"


def parse_market_share(text, year, source):
    """Return one row per (month, airline) with passengers (lakh) and market share (%).

    In the text each month looks like:
        Pax Carried 0.57 40.34 7.29 ...
        Jan                      <- month label comes AFTER the passengers line
        Market Share 0.4 26.5 ...
    Quarter rows (IstQtr...) and TOTAL are skipped.
    """
    lines = _section(text, r"MARKET SHARE OF SCHEDULED DOMESTIC AIRLINES", r"Passenger Complaints")
    kind_row = re.compile(r"^(?:" + _MONTH_TOKEN + r"\s+)?(Pax Carried|Market Share)\s+(.*)$")
    label_only = re.compile(r"^" + _MONTH_TOKEN + r"$")
    rows, columns = [], None
    pax, pax_label, last_label = None, None, None
    for raw in lines:
        line = re.sub(r"\s+", " ", raw.strip())
        if not line:
            continue
        m = label_only.match(line)
        if m:
            last_label = m.group(1)
            continue
        m = kind_row.match(line)
        if not m:
            continue
        label, kind, rest = m.groups()
        values = [parse_number(t) for t in rest.split()]
        if columns is None:
            key = (year, len(values))
            if key not in MARKET_SHARE_COLUMNS:
                raise ValueError(f"unknown market share layout {key}; known: {sorted(MARKET_SHARE_COLUMNS)}")
            columns = MARKET_SHARE_COLUMNS[key]
        if len(values) != len(columns):
            raise ValueError(f"row has {len(values)} values, expected {len(columns)}: {line[:80]}")
        if kind == "Pax Carried":
            pax, pax_label, last_label = values, label, None
        else:
            month_label = label or pax_label or last_label
            if month_label in MONTH_ABBR_TITLE and pax is not None:
                month = MONTH_ABBR_TITLE.index(month_label) + 1
                for name, p, s in zip(columns, pax, values):
                    if p is None and s is None:
                        continue  # airline did not operate yet ("-")
                    rows.append(dict(year=year, month=month, month_start=month_start(year, month),
                                     airline_raw=name, pax_lakh=p, market_share_pct=s,
                                     source_file=source))
            pax, pax_label, last_label = None, None, None
    return pd.DataFrame(rows)


MONTH_ABBR_TITLE = [m.title() for m in MONTH_ABBR]  # ['Jan', 'Feb', ...]


def parse_load_factor(text, year, source):
    """Return one row per (month, airline) with passenger load factor (%).
    Table 1 at the end of the report: 'Jan 80.1 87.6 87.3 ...'"""
    lines = _section(text, r"MONTH-WISE SEAT FACTOR OF SCHEDULED OPERATORS", r"Table\s*2")
    row = re.compile(r"^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) ([\d.\-\* ]+)$")
    rows, columns = [], None
    for raw in lines:
        line = re.sub(r"\s+", " ", raw.strip())
        m = row.match(line)
        if not m:
            continue
        values = [parse_number(t) for t in m.group(2).split()]
        if columns is None:
            key = (year, len(values))
            if key not in LOAD_FACTOR_COLUMNS:
                raise ValueError(f"unknown load factor layout {key}; known: {sorted(LOAD_FACTOR_COLUMNS)}")
            columns = LOAD_FACTOR_COLUMNS[key]
        if len(values) != len(columns):
            raise ValueError(f"load factor row has {len(values)} values, expected {len(columns)}: {line[:80]}")
        month = MONTH_ABBR_TITLE.index(m.group(1)) + 1
        for name, v in zip(columns, values):
            if v is not None:
                rows.append(dict(year=year, month=month, month_start=month_start(year, month),
                                 airline_raw=name, load_factor_pct=v, source_file=source))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------
# 4. Charts (this month only): cancellations, OTP, delays > 2h, complaints
# ---------------------------------------------------------------------------------------
def chart_pairs(text, label_pattern, title_pattern=None):
    """Read a bar chart that pdfplumber turned into text.

    A chart comes out as lines like 'Spice Jet 18.00', then an axis line of many numbers,
    then the axis label (e.g. 'Cancellation Rate (%)'). We find the label, walk upwards over
    the 'Name value' lines, and return [(name, value), ...].
    Some charts (OTP) have a title line just above the first bar, which we use to pick the right one.
    """
    lines = [l.strip() for l in text.splitlines()]
    pair = re.compile(r"^(.+?)\s+(\d+(?:\.\d+)?)$")
    for i, line in enumerate(lines):
        if not re.search(label_pattern, line):
            continue
        j = i - 1
        if j >= 0 and re.match(r"^[\d.]+(\s+[\d.]+){3,}$", lines[j]):  # skip the axis numbers line
            j -= 1
        found = []
        while j >= 0:
            m = pair.match(lines[j])
            if not m or re.match(r"^[\d.]+$", m.group(1)):
                break
            found.insert(0, (m.group(1), float(m.group(2))))
            j -= 1
        if found and (title_pattern is None or (j >= 0 and re.search(title_pattern, lines[j]))):
            return found
    return []


def parse_ops(text, source):
    """Operational metrics for the report month. 'airline_raw' is 'ALL' for industry-wide figures."""
    year, month = report_month(text)
    base = dict(report_year=year, report_month_number=month, month_start=month_start(year, month),
                source_file=source)
    rows = []

    def add(airline, metric, value):
        rows.append({**base, "airline_raw": airline, "metric": metric, "value": value})

    # Industry-wide numbers are in sentences. \s+ matters: sentences wrap across lines!
    patterns = {
        "cancellation_rate_pct": r"overall cancellation rate of scheduled domestic airlines for the\s+month of\s+\w+\s+\d{4}\s+has been\s+(\d+(?:\.\d+)?)\s*%",
        "delay_over_2h_pct": r"around\s+(\d+(?:\.\d+)?)\s*%\s+of the\s+flights\s+were\s+delayed\s+by\s+more\s+than\s+two\s+hours",
        "complaints_per_10k_pax": r"per 10,000\s+passengers carried for the month of\s+\w+\s+\d{4}\s+has been around\s+(\d+(?:\.\d+)?)",
    }
    for metric, pat in patterns.items():
        m = re.search(pat, text)
        if m:
            add("ALL", metric, float(m.group(1)))

    # Airline-wise numbers are in charts.
    charts = [
        ("cancellation_rate_pct", r"^Cancellation Rate \(%\)$", None),
        ("complaints_per_10k_pax", r"No\. of Complaints/10,000 Pax", None),
        ("delay_over_2h_pct", r"Flights delayed by more than 2 hours", None),
        ("otp_pct", r"^OTP \(%\)$", r"^OTP at "),   # the first OTP chart (airline-wise)
    ]
    for metric, label_pat, title_pat in charts:
        for name, value in chart_pairs(text, label_pat, title_pat):
            add(name, metric, value)

    # How many airports is OTP measured at? (4 in 2024, 6 in 2025, 10 in 2026)
    m = re.search(r"computed\s+for\s+(four|six|ten)\s+(?:major|metro)\s+airports", text)
    airports = OTP_AIRPORT_WORDS[m.group(1)] if m else None
    for r in rows:
        r["otp_airports"] = airports if r["metric"] == "otp_pct" else None
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------
# 5. One report, and a whole folder of reports
# ---------------------------------------------------------------------------------------
def extract_report(path):
    path = Path(path)
    text, n_pages, n_short = read_pdf(path)
    year, month = report_month(text)
    return dict(
        year=year, month=month, n_pages=n_pages, n_short_pages=n_short,
        market_share=parse_market_share(text, year, path.name),
        load_factor=parse_load_factor(text, year, path.name),
        ops=parse_ops(text, path.name),
    )


def extract_folder(folder):
    """Parse every DGCA PDF in a folder. One broken file does NOT stop the run: it is
    recorded in the log with the reason, and the other files carry on.
    Returns (market_share, load_factor, ops, log) as DataFrames."""
    ms, lf, ops, log_rows = [], [], [], []
    for path in sorted(Path(folder).glob("*.pdf")):
        entry = dict(file=path.name, status="ok", year=None, month=None, n_pages=None,
                     n_short_pages=None, filename_month_matches=None, error="")
        try:
            r = extract_report(path)
            entry.update(year=r["year"], month=r["month"], n_pages=r["n_pages"], n_short_pages=r["n_short_pages"])
            fm = re.search(r"(\d{4})[_-](\d{2})", path.name)
            if fm:
                entry["filename_month_matches"] = (int(fm.group(1)), int(fm.group(2))) == (r["year"], r["month"])
            for frame, bucket in ((r["market_share"], ms), (r["load_factor"], lf), (r["ops"], ops)):
                frame = frame.copy()
                frame["report_year"] = r["year"]
                frame["report_month"] = r["month"]
                bucket.append(frame)
        except Exception as exc:  # we want to log ANY problem and continue
            entry.update(status="FAILED", error=str(exc)[:300])
            log.warning("failed to parse %s: %s", path.name, exc)
        log_rows.append(entry)
    cat = lambda parts: pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    return cat(ms), cat(lf), cat(ops), pd.DataFrame(log_rows)
