#!/usr/bin/env python3
"""Rebuild /complete-schedule/ from the 2027 draft schedule spreadsheet.

Run from the pats-festival folder:  python website/scripts/build_schedule_2027.py
Re-run it whenever the spreadsheet changes. It rewrites only the table inside
website/complete-schedule/index.html (header, menu and footer stay as they are)
and writes website/complete-schedule/schedule.csv.
"""
import csv
import html
import re
from pathlib import Path

import openpyxl

XLSX = Path(r"C:\Users\Meredith K\Documents\1. Philadelphia Tango School\Philadelphia Tango Festival"
            r"\2027 Festival\Claude Collaboration\2027 Festival Schedule (draft) (2).xlsx")
ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "complete-schedule" / "index.html"
CSV_OUT = ROOT / "complete-schedule" / "schedule.csv"

DAYS = {"FRIDAY": "FRI", "SATURDAY": "SAT", "SUNDAY": "SUN", "MONDAY": "MON"}

# Text fixes applied to the spreadsheet text before it goes on the site.
FIXES = [
    (" & La Luli", ""),  # removed from the site at Meredith's request
    ('Jose "Pepe Colangelo"', 'Jose "Pepe" Colangelo'),
    ("by the Jose", "by Jose"),
]


def passes_for(text, day):
    """Which passes include this activity (from the 2027 Passes sheet)."""
    head = text.upper()[:90]
    if "SEMINAR - CREATING CONNECTION" in head:
        return "FULL, CC-SEM (whole seminar only)"
    if "SEMINAR - A JOURNEY" in head:
        return "FULL, JS-SEM (whole seminar only)"
    if "BEGINNER TRACK" in head:
        return f"FULL, EBS, {day}, BEG, TRACK"
    if "MASTERCLASS" in head:
        return f"FULL, EBS, HALF, {day}, CLM"
    if "PRACTICA" in head:
        return f"FULL, EBS, HALF, {day}, BEG, M&P"
    if "MILONGA" in head and "WORKSHOP" not in head:
        extra = " (single tickets limited)" if day == "SAT" else ""
        return f"FULL, EBS, HALF, {day}, BEG, M&P{extra}"
    if any(k in head for k in ("CONCERT", "CONVERSATION", "BOOK PRESENTATION", "LECTURE")):
        return f"FULL, EBS, HALF, {day}, BEG, CLM"
    if "WORKSHOP" in head:
        return f"FULL, EBS, HALF, {day}"
    return ""


def cell_html(text, day):
    if not text:
        return ""
    if text.startswith("Caf"):  # cafe hours
        return html.escape(text).replace("\n", "<br>")
    esc = html.escape(text)
    # Bold the time and kind of activity: "8-9 pm: CONCERT"
    m = re.match(r"^(.*?(?:am|pm)[^:]*:\s*[^.\-]*?)(\s-\s|\.\s|$)", esc)
    if m:
        esc = f"<strong>{m.group(1)}</strong>" + esc[len(m.group(1)):]
    esc = esc.replace("\n", "<br>")
    p = passes_for(text, day)
    if p:
        esc += f'<br><span class="schedule-passes"><strong>Passes:</strong> {html.escape(p)}</span>'
    return esc


def main():
    ws = openpyxl.load_workbook(XLSX, data_only=True)["Schedule"]
    rows, csv_rows, day = [], [], None
    for r in ws.iter_rows(min_row=4, values_only=True):
        cells = [("" if c is None else str(c)).strip().replace("\r\n", "\n") for c in r[:3]]
        for i, c in enumerate(cells):
            for a, b in FIXES:
                c = c.replace(a, b)
            cells[i] = c
        if not any(cells) or cells[0] == "Ballroom":
            continue
        first = cells[0].split(",")[0]
        if first in DAYS:
            day = DAYS[first]
            rows.append(f'                      <tr class="schedule-day">\n'
                        f'                        <td colspan="3" style="text-align: center;"><strong>{html.escape(cells[0])}</strong></td>\n'
                        f'                      </tr>')
            csv_rows.append([cells[0], "", ""])
            continue
        csv_rows.append(cells)
        tds = "\n".join(f"                        <td>{cell_html(c, day)}</td>" for c in cells)
        rows.append(f"                      <tr>\n{tds}\n                      </tr>")

    with CSV_OUT.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Ballroom", "Middle Hall", "Café"])
        w.writerows(csv_rows)

    page = PAGE.read_text(encoding="utf-8")
    page = re.sub(r"(<tbody>\n).*?(\n\s*</tbody>)", lambda m: m.group(1) + "\n".join(rows) + m.group(2),
                  page, count=1, flags=re.S)
    PAGE.write_text(page, encoding="utf-8", newline="\n")
    print(f"Wrote {len(rows)} rows to {PAGE} and {CSV_OUT}")


if __name__ == "__main__":
    main()
