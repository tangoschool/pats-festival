#!/usr/bin/env python3
"""Rebuild /complete-schedule/ from the 2027 draft schedule spreadsheet.

Run from the pats-festival folder:  python website/scripts/build_schedule_2027.py
Re-run it whenever the spreadsheet changes. It rewrites only the part of
website/complete-schedule/index.html between the SCHEDULE START and
SCHEDULE END comments (header, menu and footer stay as they are), fills the
activity list on /for-non-dancers/ (between NONDANCERS START and END), and writes
website/complete-schedule/schedule.pdf, a printable copy of the page
(made by printing the page with Chrome or Edge in the background).

Each spreadsheet cell reads like "3:15-4:30 pm: WORKSHOP - Title. Description.
- Teachers (Level)". The script splits that into time, kind of activity,
title, teachers, level and description, and lays each day out as a list of
time slots, with classes that happen at the same time side by side.
"""
import functools
import html
import http.server
import re
import subprocess
import tempfile
import threading
from pathlib import Path

import openpyxl

XLSX = Path(r"C:\Users\Meredith K\Documents\1. Philadelphia Tango School\Philadelphia Tango Festival"
            r"\2027 Festival\Claude Collaboration\2027 Festival Schedule (draft) (2).xlsx")
ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "complete-schedule" / "index.html"
PDF_OUT = ROOT / "complete-schedule" / "schedule.pdf"
BROWSERS = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]

ROOMS = ["Ballroom", "Middle Hall", "Café"]

# Text fixes applied to the spreadsheet text before it goes on the site.
FIXES = [
    ("TANGO VOCALS EXPERIENTIAL WORKSHOP", "Masterclass for Tango Singers"),
    ('Jose "Pepe Colangelo"', 'José “Pepe” Colángelo'),
    ('Jose "Pepe" Colangelo', 'José “Pepe” Colángelo'),
    ("José “Pepe” Colangelo", "José “Pepe” Colángelo"),
    ("Jos\u00e9 \u201cPepe\u201d Colangelo", "José “Pepe” Colángelo"),
    ("JOSE PEPE COLANGELO", "José “Pepe” Colángelo"),
    ("by the José", "by José"),
    ("Int. & up", "Int. & Up"),
    ("Int. & Up.", "Int. & Up"),
]

# Kinds of activity, how they are labeled, and the CSS class that colors them.
KINDS = [
    ("GUIDED PRACTICA", "Guided Practica", "practica"),
    ("PRACTICA", "Practica", "practica"),
    ("MILONGA", "Milonga", "milonga"),
    ("SEMINAR", "Seminar", "seminar"),
    ("BEGINNER TRACK", "Beginner Track", "beginner"),
    ("MASTERCLASS", "Masterclass", "masterclass"),
    ("WORKSHOP", "Workshop", "workshop"),
    ("CONCERT", "Concert", "concert"),
    ("CONVERSATION", "Conversation", "talk"),
    ("BOOK PRESENTATION", "Book Presentation", "talk"),
]

SMALL = {"a", "an", "and", "as", "at", "by", "for", "from", "in", "of", "on", "or", "the", "to", "with", "y", "de", "del"}


def title_case(s):
    """Turn ALL-CAPS spreadsheet titles into Title Case; leave mixed case alone."""
    if not re.search(r"[A-Z]{3,}", s) or re.search(r"[a-z]{3,}", re.sub(r"“[^”]*”|José|Colángelo|Pepe", "", s)):
        return s
    words = s.split(" ")
    out = []
    for i, w in enumerate(words):
        lw = w.lower()
        if i and lw in SMALL:
            out.append(lw)
        elif w.isupper() and len(w) > 1:
            out.append(w.capitalize())
        else:
            out.append(w)
    return " ".join(out)


def tidy(s):
    s = re.sub(r"\s+", " ", s).strip()
    return s.strip(" -/")


def parse(text):
    """Split one spreadsheet cell into its parts."""
    text = tidy(text.replace("\n", " "))
    m = re.match(r"^(\d[\d:]*\s*(?:am|pm)?\s*-\s*\d[\d:]*\s*(?:am|pm))\s*:\s*(.*)$", text, re.I)
    if not m:
        return None
    time, rest = m.group(1), m.group(2)
    time = re.sub(r"\s*-\s*", "–", time)

    kind, label, css = None, "Event", "talk"
    # "LECTURE - CONVERSATION & DEMONSTRATION ...": label it a lecture, then
    # read the rest as usual
    lecture = re.match(r"LECTURE\s*[-:]?\s*", rest, re.I)
    if lecture:
        rest = rest[lecture.end():]
    for key, lab, c in KINDS:
        if rest.upper().startswith(key):
            kind, label, css = key, lab, c
            rest = rest[len(key):]
            break
    rest = rest.lstrip(" -:.")
    if lecture:
        label, css = "Lecture", "lecture"

    # Teachers and level at the end: "- Cecilia & Serkan (Int. & Up)"
    who, level = "", ""
    m = re.search(r"\s-\s+([^-()]+?)\s*\(([^)]+)\)\s*$", rest)
    if m:
        who, level = m.group(1).strip(), m.group(2).strip()
        rest = rest[:m.start()]
    else:
        m = re.search(r"\s-\s+([A-Z][^.()-]+?)\s*$", rest)
        if m and kind in ("MASTERCLASS", "GUIDED PRACTICA") and len(m.group(1)) < 40:
            who = m.group(1).strip()
            rest = rest[:m.start()]

    title, desc = "", ""
    if kind in ("SEMINAR", "BEGINNER TRACK"):
        # "CREATING CONNECTION - Class #1 of 3: Grounding... - Building connection..."
        parts = [p.strip() for p in re.split(r"\s+-\s+", rest)]
        if kind == "SEMINAR":
            name = title_case(parts[0])
            cls = parts[1] if len(parts) > 1 else ""
            cm = re.match(r"Class #?(\d+) of (\d+):\s*(.*)", cls)
            if cm:
                title = f"{name}: {title_case(cm.group(3))}"
                label = f"Seminar · Class {cm.group(1)} of {cm.group(2)}"
            else:
                title = name
            desc = " - ".join(parts[2:])
        else:
            cm = re.match(r"Class #?(\d+) of (\d+):\s*(.*)", rest)
            body = cm.group(3) if cm else rest
            if cm:
                label = f"Beginner Track · Class {cm.group(1)} of {cm.group(2)}"
            tm = re.match(r"(.+?[^.]{3})\.\s+(.*)", body)
            title, desc = (tm.group(1), tm.group(2)) if tm else (body, "")
    elif kind in ("WORKSHOP",):
        # "Turns - Technique & Fundamentals. Work on..." -> "Turns: Technique & Fundamentals"
        tm = re.match(r"(.+?)(?:\.\s+|$)(.*)", rest)
        title, desc = tm.group(1).strip(), tm.group(2).strip()
        title = title_case(re.sub(r"\s+-\s+", ": ", title))
    elif kind == "MASTERCLASS":
        rest = rest.lstrip("- ")
        tm = re.match(r"(.+?)(?:\.\s+|\s+-\s+)(.*)", rest)
        if tm:
            title, desc = title_case(tm.group(1).strip()), tm.group(2).strip()
        else:
            title = title_case(rest)
        if title.lower().startswith("by "):
            who = title[3:]
            title = "Masterclass for Tango Musicians"
    elif kind == "CONCERT":
        parts = [p.strip() for p in re.split(r"\s+-\s+", rest, maxsplit=1)]
        am = re.match(r"Pianist (.+?) & Vocalist (.+?), presenting their album \"?([^\"]+)\"?", rest)
        if am:
            title = f"Album Presentation: “{am.group(3)}”"
            who = f"{am.group(1)} (piano) & {am.group(2)} (vocals)"
        elif len(parts) == 2:
            title, who = title_case(parts[0]), parts[1]
        else:
            title = title_case(rest)
    elif kind == "CONVERSATION":
        title = "Conversation & Demonstration"
        desc = re.sub(r"^&\s*DEMONSTRATION\s*", "", rest, flags=re.I)
        desc = re.sub(r"^by tango legend,\s*Pianist\s*", "With tango legend, pianist ", desc, flags=re.I)
        desc = desc.rstrip(".") + "."
    elif kind == "BOOK PRESENTATION":
        title, _, by = rest.partition(", by ")
        who = by
    elif kind == "MILONGA":
        mm = re.match(r"with DJ (.+?) and LIVE MUSIC by (?:the )?(.+?)\.\s*(.*)$", rest, re.I)
        if mm:
            title = f"Live music: {mm.group(2)}"
            who = f"DJ {mm.group(1)}"
            desc = mm.group(3)
        else:
            desc = rest
    else:
        # Practicas: the whole text is the description
        desc = rest
        if desc and not desc.endswith("."):
            desc += "."
        desc = desc[0].upper() + desc[1:] if desc else ""
    desc = tidy(desc)
    level = {"Beg": "Beginners", "Adv": "Advanced"}.get(level, level)
    if desc and desc[0].islower():
        desc = desc[0].upper() + desc[1:]
    return {
        "time": time, "start": time.split("–")[0], "label": label, "css": css,
        "title": tidy(title).rstrip("."), "who": who, "level": level, "desc": desc,
    }


def card(ev, room, show_time):
    e = html.escape
    meta = [f'<span class="sched-badge">{e(ev["label"])}</span>']
    if show_time:
        meta.append(f'<span class="sched-card-time">{e(ev["time"])}</span>')
    meta.append(f'<span class="sched-room">{e(room)}</span>')
    if ev["level"]:
        meta.append(f'<span class="sched-level">{e(ev["level"])}</span>')
    out = [f'<article class="sched-event sched-{ev["css"]}">',
           f'  <div class="sched-meta">{"".join(meta)}</div>']
    if ev["title"]:
        out.append(f'  <h3 class="sched-title">{e(ev["title"])}</h3>')
    if ev["who"]:
        out.append(f'  <p class="sched-who">{e(ev["who"])}</p>')
    if ev["desc"]:
        out.append(f'  <p class="sched-desc">{e(ev["desc"])}</p>')
    out.append("</article>")
    return "\n".join(out)


def render_days(days, keep=None, show_cafe=True):
    """Lay out each day as time slots of cards. keep: only these kinds (css names)."""
    parts = []
    for d in days:
        # Group events that start at the same time into one slot
        slots = []
        for room, ev in d["events"]:
            if keep and ev["css"] not in keep:
                continue
            if slots and slots[-1]["start"] == ev["start"]:
                slots[-1]["items"].append((room, ev))
            else:
                slots.append({"start": ev["start"], "items": [(room, ev)]})
        if not slots:
            continue
        cafe = "" if not show_cafe else f'<p class="sched-cafe">Café open {html.escape(d["cafe"])}</p>' if d["cafe"] else ""
        body = []
        for s in slots:
            times = {ev["time"] for _, ev in s["items"]}
            same = len(times) == 1
            label = next(iter(times)) if same else s["start"] + (" pm" if "pm" in next(iter(times)) and "m" not in s["start"] else "")
            evening = all(ev["css"] in ("milonga", "concert") for _, ev in s["items"]) and len(s["items"]) == 1
            cards = "\n".join(card(ev, room, not same) for room, ev in s["items"])
            body.append(
                f'<div class="sched-slot{" sched-slot-evening" if evening else ""}">\n'
                f'<div class="sched-time">{html.escape(label)}</div>\n'
                f'<div class="sched-events sched-events-{len(s["items"])}">\n{cards}\n</div>\n</div>')
        parts.append(
            f'<section class="sched-day" id="{d["id"]}">\n'
            f'<div class="sched-day-head"><h2 class="sched-day-title">{html.escape(d["name"])}</h2>{cafe}</div>\n'
            + "\n".join(body) + "\n</section>")

    return parts


# Kinds of activity listed on the For Non-Dancers page
NON_DANCER_KINDS = {"lecture", "masterclass", "talk", "concert", "milonga"}
NON_DANCERS = ROOT / "for-non-dancers" / "index.html"


def write_non_dancers(days):
    block = "\n".join(render_days(days, NON_DANCER_KINDS, show_cafe=False))
    page = NON_DANCERS.read_text(encoding="utf-8")
    page, n = re.subn(r"<!-- NONDANCERS START -->.*?<!-- NONDANCERS END -->",
                      lambda m: "<!-- NONDANCERS START -->\n" + block + "\n<!-- NONDANCERS END -->",
                      page, count=1, flags=re.S)
    if n != 1:
        raise SystemExit("NONDANCERS START/END markers not found in the For Non-Dancers page")
    NON_DANCERS.write_text(page, encoding="utf-8", newline="\n")
    print(f"Wrote {NON_DANCERS}")


def main():
    ws = openpyxl.load_workbook(XLSX, data_only=True)["Schedule"]
    days = []
    for r in ws.iter_rows(min_row=4, values_only=True):
        cells = [("" if c is None else str(c)).strip().replace("\r\n", "\n") for c in r[:3]]
        for i, c in enumerate(cells):
            for a, b in FIXES:
                c = c.replace(a, b)
            cells[i] = c
        if not any(cells) or cells[0] == "Ballroom":
            continue
        first = cells[0].split(",")[0]
        if first in ("FRIDAY", "SATURDAY", "SUNDAY", "MONDAY"):
            name = cells[0].title().replace(", ", ", ")
            days.append({"name": name, "id": first.lower(), "cafe": "", "events": []})
            continue
        for room, c in zip(ROOMS, cells):
            if not c:
                continue
            if c.startswith("Caf"):
                days[-1]["cafe"] = tidy(c.split(":", 1)[1].replace("\n", " ")).replace("-", "–")
                continue
            ev = parse(c)
            if ev is None:
                raise SystemExit(f"Could not read this cell: {c!r}")
            days[-1]["events"].append((room, ev))

    # Day navigation
    nav = "\n".join(f'    <a href="#{d["id"]}">{html.escape(d["name"].split(",")[0])}</a>' for d in days)
    nav += '\n    <a class="sched-nav-download" href="/complete-schedule/schedule.pdf" download>Download PDF</a>'
    parts = [f'<nav class="sched-nav" aria-label="Festival days">\n{nav}\n</nav>']

    parts += render_days(days)

    block = "\n".join(parts)
    page = PAGE.read_text(encoding="utf-8")
    page, n = re.subn(r"<!-- SCHEDULE START -->.*?<!-- SCHEDULE END -->",
                      lambda m: "<!-- SCHEDULE START -->\n" + block + "\n<!-- SCHEDULE END -->",
                      page, count=1, flags=re.S)
    if n != 1:
        raise SystemExit("SCHEDULE START/END markers not found in the page")
    # Version date: when the spreadsheet was last saved
    import datetime
    saved = datetime.date.fromtimestamp(XLSX.stat().st_mtime)
    version = f"{saved:%B} {saved.day}, {saved.year}"
    page, n = re.subn(r'(<span class="sched-version">)[^<]*(</span>)', lambda m: m.group(1) + version + m.group(2), page)
    if n != 1:
        raise SystemExit("sched-version span not found in the page")
    PAGE.write_text(page, encoding="utf-8", newline="\n")
    print(f"Wrote {sum(len(d['events']) for d in days)} events over {len(days)} days to {PAGE}")
    write_non_dancers(days)
    make_pdf()


def make_pdf():
    """Print the schedule page to PDF with headless Chrome or Edge.

    The site uses root-relative links (/styles/main.css), so the page is
    served from a small temporary local web server while it prints. The
    print styles in main.css hide the header, menu, banner and footer.
    """
    browser = next((b for b in BROWSERS if Path(b).exists()), None)
    if not browser:
        print("No Chrome or Edge found: schedule.pdf was NOT updated")
        return
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    handler = functools.partial(Quiet, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_address[1]}/complete-schedule/"
    try:
        with tempfile.TemporaryDirectory() as profile:
            subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-first-run",
                            f"--user-data-dir={profile}", "--no-pdf-header-footer",
                            "--virtual-time-budget=5000", f"--print-to-pdf={PDF_OUT}", url],
                           check=True, capture_output=True, timeout=120)
    finally:
        server.shutdown()
    print(f"Wrote {PDF_OUT}")


if __name__ == "__main__":
    main()
