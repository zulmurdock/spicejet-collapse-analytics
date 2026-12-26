# Data folder

Source files are not committed (public data, but large and not mine to redistribute).
Download them and place them as follows, then run `python -m src.pipeline`.

- data/raw/dgca_monthly/    DGCA monthly traffic reports, one PDF per month,
                            named dgca_traffic_YYYY_MM.pdf (Jan 2024 to Oct 2026, 34 files)
- data/raw/spicejet_monthly/ SpiceJet monthly operating statistics (xlsx)
- data/raw/screener/        SpiceJet.xlsx export from Screener.in (annual and quarterly)
- data/raw/handbooks/       DGCA Handbook on Civil Aviation Statistics (docx)
- data/processed/           created by the pipeline, ignored by git