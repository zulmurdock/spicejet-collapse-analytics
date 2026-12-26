"""Checks the PDF extractor against numbers read by eye from the reports.
Skipped automatically if the raw PDFs are not in data/raw/dgca_monthly/."""
import pytest

from src.config import RAW
from src.extract.dgca_pdf import extract_report

FOLDER = RAW / "dgca_monthly"


def _pdf(year, month):
    matches = sorted(FOLDER.glob(f"*{year}_{month:02d}.pdf"))
    if not matches:
        pytest.skip(f"report {year}-{month:02d} not in {FOLDER}")
    return matches[0]


def _spicejet(df):
    """The extractor returns RAW airline names; the cleaning step maps them to 'SpiceJet'."""
    return df[df.airline_raw.str.upper().str.replace(" ", "") == "SPICEJET"]


def test_oct_2026_spicejet():
    out = extract_report(_pdf(2026, 10))
    share = _spicejet(out["market_share"])
    # The table is cumulative within a year, so pick the October row explicitly
    assert share[share.month == 10].market_share_pct.iloc[0] == 1.0
    ops = _spicejet(out["ops"])
    assert ops[ops.metric == "cancellation_rate_pct"].value.iloc[0] == 18.0


def test_dec_2024_spicejet_otp():
    out = extract_report(_pdf(2024, 12))
    ops = _spicejet(out["ops"])
    assert ops[ops.metric == "otp_pct"].value.iloc[0] == 61.5


def test_jan_2024_has_ten_airline_columns():
    out = extract_report(_pdf(2024, 1))
    jan = out["market_share"][out["market_share"].month == 1]
    assert len(jan) == 10
