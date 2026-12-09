#!/usr/bin/env python3
"""Rebuild the passes on /pricing/ from the list below.

Run from the pats-festival folder:  python website/scripts/build_pricing_2027.py
To change a price or a description, edit PASSES or SINGLES here and re-run.
It rewrites only the part of website/pricing/index.html between the
PRICING START and PRICING END comments.

The cards reuse the schedule page's card styles and colors (.sched-event and
its color classes), so a seminar is purple on both pages, a milonga magenta,
and so on.
"""
import html
import re
from pathlib import Path

PAGE = Path(__file__).resolve().parents[1] / "pricing" / "index.html"

PRICE_LABELS = ["Early Bird", "Pre-Registration", "At the Door"]
PRICE_DATES = ["through March 31", "through May 21", "May 28–31"]

# (group title, intro, [(name, what it includes, color class, (early, pre, door))])
PASSES = [
    ("Festival Passes", "", [
        ("Full Festival Pass",
         "All festival activities, including both seminars. Full Pass holders should select their workshops in advance to save their space.",
         "workshop", (600, 650, 700)),
        ("Everything But Seminars Pass",
         "All activities except those labeled “Seminar.”",
         "workshop", (500, 550, 600)),
        ("Festival Half Pass",
         "All milongas, practicas, concerts, lectures and masterclasses, plus a choice of 6 workshops. (Seminar sessions may not be chosen as workshops.)",
         "workshop", (450, 500, 550)),
    ]),
    ("For Beginners",
     '<strong>The best deal of the festival. Only available for purchase by those who have been dancing tango less than two years.</strong> See the <a href="/absolute-beginner-track/">Beginner Track</a>.', [
        ("Beginner Pass",
         "Four beginner workshops, plus all milongas, practicas, concerts and lectures.",
         "beginner", (180, 200, 220)),
        ("Beginner Track",
         "The four beginner classes only.",
         "beginner", (110, 130, 150)),
    ]),
    ("Seminars",
     'Three classes each, sold as a whole seminar only. Both are included in the Full Festival Pass. See the <a href="/seminars/">seminars</a>.', [
        ("“Creating Connection” with Cecilia García & Serkan Gokcesu",
         "The three-class seminar, Saturday to Monday, 1:30–2:45 pm.",
         "seminar", (150, 160, 170)),
        ("“A Journey Through Sacadas” with Pablo & Emilie Tegli",
         "The three-class seminar, Saturday to Monday, 3–4:15 pm.",
         "seminar", (150, 160, 170)),
    ]),
    ("Milongas, Concerts & More", "", [
        ("Milongas & Practicas Pass",
         "All milongas and practicas.",
         "milonga", (240, 260, 280)),
        ("Concerts, Lectures & Masterclasses Pass",
         "3 concerts, 2 lectures and 2 masterclasses.",
         "concert", (200, 220, 240)),
    ]),
    ("Day Passes", "", [
        ("Friday Pass", "All Friday activities.", "practica", (140, 160, 180)),
        ("Saturday Pass", "All Saturday activities, except seminars.", "practica", (200, 220, 240)),
        ("Sunday Pass", "All Sunday activities, except seminars.", "practica", (200, 220, 240)),
        ("Monday Pass", "All Monday activities, except seminars.", "practica", (180, 200, 220)),
    ]),
]

# (name, note, color class, (early, pre, door))
SINGLES = [
    ("Workshop", "Any intermediate or advanced workshop (not seminar sessions).", "workshop", (50, 55, 60)),
    ("Beginner workshop", "Any beginner workshop.", "beginner", (35, 40, 45)),
    ("Milonga", "Only a limited number of single tickets for the Saturday milonga.", "milonga", (65, 70, 75)),
    ("Practica", "", "practica", (25, 30, 35)),
    ("Concert", "", "concert", (45, 50, 55)),
    ("Lecture", "", "lecture", (30, 35, 40)),
    ("Masterclass", "", "masterclass", (45, 50, 55)),
]


def prices(p):
    cells = "".join(
        f'<div class="pass-price"><span class="pass-price-label">{lab}</span>'
        f'<span class="pass-price-amount">${amt}</span>'
        f'<span class="pass-price-date">{date}</span></div>'
        for lab, amt, date in zip(PRICE_LABELS, p, PRICE_DATES))
    return f'<div class="pass-prices">{cells}</div>'


def card(name, desc, css, p, label):
    e = html.escape
    out = [f'<article class="sched-event sched-{css} pass-card">',
           f'  <div class="sched-meta"><span class="sched-badge">{e(label)}</span></div>',
           f'  <h3 class="sched-title">{e(name)}</h3>']
    if desc:
        out.append(f'  <p class="sched-desc">{e(desc)}</p>')
    out.append(f'  {prices(p)}')
    out.append("</article>")
    return "\n".join(out)


def main():
    parts = []
    for title, intro, items in PASSES:
        cards = "\n".join(card(n, d, c, p, "Pass" if "Seminar" not in title else "Seminar")
                          for n, d, c, p in items)
        intro_html = f'<p class="pass-group-intro">{intro}</p>' if intro else ""
        parts.append(
            f'<section class="sched-day pass-group">\n'
            f'<div class="sched-day-head"><h2 class="sched-day-title">{html.escape(title)}</h2></div>\n'
            f'{intro_html}\n<div class="pass-grid">\n{cards}\n</div>\n</section>')
    singles = "\n".join(card(n, d, c, p, "Single ticket") for n, d, c, p in SINGLES)
    parts.append(
        '<section class="sched-day pass-group">\n'
        '<div class="sched-day-head"><h2 class="sched-day-title">Single Tickets</h2></div>\n'
        f'<div class="pass-grid">\n{singles}\n</div>\n</section>')
    block = "\n".join(parts)

    page = PAGE.read_text(encoding="utf-8")
    page, n = re.subn(r"<!-- PRICING START -->.*?<!-- PRICING END -->",
                      lambda m: "<!-- PRICING START -->\n" + block + "\n<!-- PRICING END -->",
                      page, count=1, flags=re.S)
    if n != 1:
        raise SystemExit("PRICING START/END markers not found in the page")
    PAGE.write_text(page, encoding="utf-8", newline="\n")
    print(f"Wrote {sum(len(i) for _, _, i in PASSES) + len(SINGLES)} cards to {PAGE}")


if __name__ == "__main__":
    main()
