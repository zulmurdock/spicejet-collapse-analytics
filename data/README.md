# Data folder

Source files are not committed. They are public, but large and not mine to redistribute.
Download them, place them as shown below, then run `python -m src.pipeline` from the project root.

| Folder | What goes in | Where to get it |
|---|---|---|
| `data/raw/dgca_monthly/` | 34 monthly DGCA traffic report PDFs, Jan 2024 to Oct 2026, named `dgca_traffic_YYYY_MM.pdf` | dgca.gov.in > Data & Reports > Aviation Data and Statistics > Air Transport > Domestic Air Transport > Monthly Statistics. One PDF per month. |
| `data/raw/handbooks/` | DGCA Handbook on Civil Aviation Statistics (`.docx`) for 2022-23, 2023-24, 2024-25 and 2025-26 | Same section: Air Transport > Civil Aviation Statistics - Handbook. |
| `data/raw/spicejet_monthly/` | `spicejet24.xlsx`, `spicejet25.xlsx`, `spicejet26.xlsx`: SpiceJet monthly traffic and operating statistics (scheduled domestic services), one workbook per year | dgca.gov.in > Data & Reports > Aviation Data and Statistics > Air Transport > Domestic Air Transport > Monthly Statistics. Open each year, select SpiceJet, download the workbook and rename it. |
| `data/raw/screener/` | `SpiceJet.xlsx`, the financial statements export (annual and quarterly, consolidated) | screener.in/company/SPICEJET/consolidated/ > "Export to Excel" (an account may be needed). |
| `data/processed/` | created by the pipeline, ignored by git | n/a |

The month inside each PDF is checked against the month in its filename, so a wrongly named file is caught.
