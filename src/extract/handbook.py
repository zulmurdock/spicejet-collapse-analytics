"""Extract airline-wise passengers / load factor and the operating financial summary from the
DGCA 'Handbook on Civil Aviation Statistics' Word files (one per financial year).

Word tables are awkward: merged cells repeat, and numbers use Indian comma style (2,24,95,187).
We find each table by the caption paragraph just before it ('Table 2: Year-on-year comparison...').
"""
import re
from pathlib import Path

import docx
import pandas as pd
from docx.table import Table
from docx.text.paragraph import Paragraph

from src.utils import parse_number


def _iter_captioned_tables(document):
    """Yield (caption_text, Table) in document order."""
    caption = ""
    for element in document.element.body.iterchildren():
        if element.tag.endswith("}p"):
            text = Paragraph(element, document).text.strip()
            if re.match(r"^(Table|Chart)\s*\d+", text):
                caption = text
        elif element.tag.endswith("}tbl"):
            yield caption, Table(element, document)


def _row_cells(row):
    """Cell texts of a row, collapsing merged cells (same underlying cell object)."""
    seen, out = set(), []
    for cell in row.cells:
        if id(cell._tc) not in seen:
            seen.add(id(cell._tc))
            out.append(cell.text.strip().replace("\n", " "))
    return out


def _fy_from_filename(path):
    m = re.search(r"(\d{4})-(\d{2})", Path(path).name)
    return f"{m.group(1)}-{m.group(2)}" if m else None


def extract_file(path):
    document = docx.Document(str(path))
    handbook_fy = _fy_from_filename(path)
    pax_rows, fin_rows, skipped = [], [], 0
    for caption, table in _iter_captioned_tables(document):
        low = caption.lower()
        if "comparison of number of scheduled domestic passenger" in low:
            rows = [_row_cells(r) for r in table.rows]
            header = " ".join(" ".join(r) for r in rows[:3])
            years = re.findall(r"(\d{4}-\d{2})(\s*\(P\))?", header)
            if len(years) < 2:
                continue
            (fy_prev, _), (fy_cur, prov) = years[0], years[1]
            for cells in rows:
                is_data_row = bool(re.match(r"^\d+\.?$", cells[0]))
                if is_data_row and len(cells) != 8:
                    skipped += 1          # a data row with merged/missing cells; counted in the log
                if not is_data_row or len(cells) != 8:
                    continue
                for fy, pax, plf, provisional in ((fy_prev, cells[2], cells[5], False),
                                                  (fy_cur, cells[3], cells[6], bool(prov))):
                    pax_rows.append(dict(fiscal_year=fy, airline_raw=cells[1], passengers=parse_number(pax),
                                         pax_load_factor_pct=parse_number(plf), is_provisional=provisional,
                                         handbook=handbook_fy, source_file=Path(path).name))
        elif "financial summary" in low:
            for r in table.rows:
                cells = _row_cells(r)
                if len(cells) == 5 and re.match(r"^\d+$", cells[0]):
                    fin_rows.append(dict(fiscal_year=handbook_fy, airline_raw=cells[1],
                                         operating_revenue_mn=parse_number(cells[2]),
                                         operating_expenses_mn=parse_number(cells[3]),
                                         operating_result_mn=parse_number(cells[4]),
                                         source_file=Path(path).name))
    return pd.DataFrame(pax_rows), pd.DataFrame(fin_rows), skipped


def extract_folder(folder):
    pax, fin, notes = [], [], []
    for p in sorted(Path(folder).glob("*.docx")):
        a, b, skipped = extract_file(p)
        pax.append(a)
        fin.append(b)
        notes.append(dict(file=p.name, passenger_rows=len(a) // 2, financial_rows=len(b), skipped_rows=skipped))
    cat = lambda parts: pd.concat([x for x in parts if len(x)], ignore_index=True) if any(len(x) for x in parts) else pd.DataFrame()
    return cat(pax), cat(fin), pd.DataFrame(notes)
