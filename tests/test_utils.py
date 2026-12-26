"""Tests for the small helper functions. Run with: pytest -v"""
from src.utils import month_number, month_start, normalise_name, parse_number, standardise_airline


def test_parse_number_handles_messy_cells():
    assert parse_number("1,234.5") == 1234.5
    assert parse_number("2,24,95,187") == 22495187.0   # Indian digit grouping
    assert parse_number("4.15*") == 4.15               # footnote asterisk
    assert parse_number("83.8%") == 83.8
    assert parse_number("-") is None                   # dash means "no data"
    assert parse_number("") is None
    assert parse_number(None) is None
    assert parse_number("abc") is None


def test_month_start_is_iso():
    assert month_start(2024, 6) == "2024-06-01"
    assert month_start(2026, 10) == "2026-10-01"


def test_month_number():
    assert month_number("JUNE") == 6
    assert month_number("Nov*") == 11
    assert month_number("sep") == 9
    assert month_number("hello") is None


def test_normalise_name():
    assert normalise_name(" Spice  Jet ") == "SPICE JET"
    assert normalise_name("Air India*") == "AIR INDIA"


def test_standardise_airline_known_names():
    assert standardise_airline("SPICE JET") == ("SpiceJet", "SpiceJet")
    assert standardise_airline("SpiceJet") == ("SpiceJet", "SpiceJet")
    assert standardise_airline("Vistara")[1] == "Air India Group"
    assert standardise_airline("ZOOOM")[0] == "Zoom Air"      # DGCA typo
    assert standardise_airline("AKASA")[0] == "Akasa Air"
    assert standardise_airline("ALL")[0] == "Industry"
