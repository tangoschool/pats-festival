"""SEO tags, sitemap.xml and robots.txt for philadelphiatangofestival.com.

Run from the repo folder:  python website/scripts/build_seo.py

For every page it sets the <title>, the meta description, a canonical link,
and the share-preview tags (Open Graph / Twitter), all in one block right after
<title>. Running it again replaces that block, so it is safe to rerun.

- PAGES: current pages, with their title and description (edit wording here).
- Pages not listed in PAGES or NOINDEX are kept as an archive: their title is
  tidied and the description is taken from the first paragraph of the page.
- NOINDEX: old, test and unlinked pages, kept online but hidden from Google
  and left out of the sitemap.
- The homepage also gets Event data (schema.org) for the festival.

Add new pages to PAGES (or NOINDEX) and rerun whenever pages change.
"""

import html
import json
import re
import subprocess
from pathlib import Path

from build_pricing_2027 import PASSES, SINGLES

PRICES = [p for _, _, items in PASSES for *_, ps in items for p in ps] + [p for *_, ps in SINGLES for p in ps]

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://www.philadelphiatangofestival.com"
NAME = "Philadelphia Tango Festival"
SHARE_IMAGE = SITE + "/images/fest27-share.jpg"
REGISTER = "https://register.philadelphiatangoschool.com/workshops/2027-philadelphia-tango-festival"

# path: (title before " | Philadelphia Tango Festival", description)
PAGES = {
    "": ("15th Philadelphia Tango Festival, May 28–31, 2027",
         "The 15th Philadelphia Tango Festival, May 28–31, 2027 (Memorial Day weekend). "
         "Theme: Connection in Tango. Workshops, seminars, milongas and concerts with live music."),
    "teachers": ("Teachers",
                 "The 2027 Philadelphia Tango Festival teachers: Cecilia García & Serkan Gokcesu, "
                 "Pablo & Emilie Tegli, Amanda Garley & Phi Lee Lam, Andres Amarilla, and Ignacio Ondartz & Meredith Klein."),
    "musicians": ("Musicians",
                  "Live tango music at the 2027 Philadelphia Tango Festival with pianist José “Pepe” Colángelo, "
                  "harmonica player Franco Luciani, Juan Villarreal, Emiliano Messiez and Sergio Reyes."),
    "djs": ("DJs",
            "The tango DJs of the 2027 Philadelphia Tango Festival: Gabriel Gaumond, Amanda Garley, "
            "Karen Johnson and Ignacio Ondartz."),
    "concerts": ("Concerts",
                 "Tango concerts at the 2027 Philadelphia Tango Festival with José “Pepe” Colángelo, "
                 "Franco Luciani, Juan Villarreal and more, open to dancers and non-dancers."),
    "seminars": ("Seminars",
                 "Two multi-session seminars at the 2027 Philadelphia Tango Festival, "
                 "each exploring the festival theme, Connection in Tango."),
    "absolute-beginner-track": ("Beginner Track",
                                "Start dancing Argentine tango at the 2027 Philadelphia Tango Festival with a "
                                "four-class beginner track. The Beginner Pass is the festival’s best deal."),
    "complete-schedule": ("Complete Schedule",
                          "Day-by-day schedule of the 2027 Philadelphia Tango Festival, May 28–31: workshops, "
                          "seminars, milongas, practicas, concerts and lectures. Download the PDF."),
    "pricing": ("Pricing & Passes",
                "Passes and prices for the 2027 Philadelphia Tango Festival. "
                "Early Bird Deadline: March 31. Pre-Registration Deadline: May 21."),
    "registration": ("Registration",
                     "Register for the 2027 Philadelphia Tango Festival, May 28–31, Memorial Day weekend in Philadelphia."),
    "for-non-dancers": ("For Non-Dancers",
                        "Concerts, lectures, masterclasses and a book presentation at the 2027 "
                        "Philadelphia Tango Festival, for music lovers who don’t dance tango."),
    "history-of-the-philly-tango-fest": ("Festival History",
                                         "The Philadelphia Tango Festival year by year since 2010, "
                                         "with flyers, photos and videos from past festivals."),
    "venue": ("Venue",
              "The Philadelphia Tango Festival takes place at the Lithuanian Music Hall, "
              "2715 E Allegheny Ave., Philadelphia, PA 19134."),
    "housing": ("Where to Stay",
                "Where to stay for the Philadelphia Tango Festival: places to stay near the "
                "Lithuanian Music Hall and around Philadelphia."),
    "parking": ("Parking", "Parking for the Philadelphia Tango Festival at the Lithuanian Music Hall. Details will be posted closer to the festival."),
    "transportation": ("Transportation",
                       "Getting to the Philadelphia Tango Festival by bus, train and public transit "
                       "from New York, Washington, the suburbs and beyond."),
    "restaurants": ("Restaurants",
                    "Restaurants near the Lithuanian Music Hall, recommended for Philadelphia Tango Festival dancers."),
    "cafe": ("Cafe Zita", "Meals, snacks and drinks at Cafe Zita, right at the Philadelphia Tango Festival venue."),
    "vendors": ("Vendors", "Tango clothing and shoes from the vendors at the Philadelphia Tango Festival."),
    "volunteers": ("Volunteers", "Volunteer at the 2027 Philadelphia Tango Festival."),
    "safer-spaces": ("Safer Spaces",
                     "The Safer Spaces program at the Philadelphia Tango Festival: how we keep the festival "
                     "welcoming and safe, and who to contact."),
    "refund-policy": ("Refund Policy", "The Philadelphia Tango Festival refund policy."),
    "bochinche-records": ("Bochinche Records",
                          "Bochinche Records, the record label of the Philadelphia Argentine Tango School, "
                          "bringing tango dancers and tango musicians back together."),
    "what-to-see-and-do-in-philly": ("What to See & Do in Philly",
                                     "Things to see and do in Philadelphia during the Philadelphia Tango Festival."),
    "contact-us": ("Contact Us", "Questions about the Philadelphia Tango Festival? Contact us."),
}

NOINDEX = {
    "test-page", "test-schedule", "google-search-verification",
    "pricing-2024-old", "pricing-and-passes-last-minute-2024", "registration-2023-old",
    "2019-registration", "complete-schedule-canceled-2020-festival",
    "early-arrival-event-bryn-mawr-film-institute",
    "covid-policies", "private-lessons", "Lithuanian-Community-Beginner-Pass",
    "TSP-Records", "festival-theme-la-poesia-del-abrazo", "festival-theme-celebrating-Anibal-Troilo",
    "amy-yang-and-kristin-balmer", "ines-muzzopappa-and-gaby-mataloni", "Juan-Villarreal-and-Patricio-Crom",
    "matias-facio", "horacio-romo-pablo-agri-emiliano-messiez-trio", "tango-with-winnie-musicians",
}

EVENT = {
    "@context": "https://schema.org",
    "@type": "Event",
    "name": "15th Philadelphia Tango Festival",
    "description": "Argentine tango festival on Memorial Day weekend. Theme: Connection in Tango. "
                   "Workshops, seminars, milongas and concerts with live music.",
    "startDate": "2027-05-28",
    "endDate": "2027-05-31",
    "eventStatus": "https://schema.org/EventScheduled",
    "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
    "image": [SHARE_IMAGE],
    "url": SITE + "/",
    "location": {
        "@type": "Place",
        "name": "Lithuanian Music Hall",
        "address": {
            "@type": "PostalAddress",
            "streetAddress": "2715 E Allegheny Ave",
            "addressLocality": "Philadelphia",
            "addressRegion": "PA",
            "postalCode": "19134",
            "addressCountry": "US",
        },
    },
    "organizer": {
        "@type": "Organization",
        "name": "Philadelphia Argentine Tango School",
        "url": "https://www.philadelphiatangoschool.com/",
    },
    "performer": [
        {"@type": "Person", "name": "José “Pepe” Colángelo"},
        {"@type": "Person", "name": "Franco Luciani"},
        {"@type": "Person", "name": "Juan Villarreal"},
    ],
    # Price range of every pass and ticket on the pricing page (all deadlines),
    # so it stays right as the deadlines pass. Rerun after a price change.
    "offers": {
        "@type": "AggregateOffer",
        "url": REGISTER,
        "priceCurrency": "USD",
        "lowPrice": min(PRICES),
        "highPrice": max(PRICES),
        "availability": "https://schema.org/InStock",
        "validFrom": "2026-12-10",
    },
}

START, END = "<!-- SEO START -->", "<!-- SEO END -->"


def esc(s):
    return html.escape(s, quote=True)


def archive_title(old):
    old = html.unescape(re.sub(r"\s+", " ", old)).strip()
    parts = [p.strip() for p in old.split("|")]
    rest = [p for p in parts if p and p != NAME]
    return rest[0] if rest else NAME


def first_paragraph(t):
    body = t.split('<section id="content"', 1)[-1]
    for p in re.findall(r"<p[^>]*>(.*?)</p>", body, re.S):
        text = html.unescape(re.sub(r"<[^>]+>", " ", p))
        text = re.sub(r"\s+", " ", text).strip()
        if len(text) >= 60:
            if len(text) > 160:
                text = text[:157].rsplit(" ", 1)[0].rstrip(",;:") + "…"
            return text
    return ""


def lastmod(path):
    out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", str(path)],
                         capture_output=True, text=True, cwd=ROOT).stdout.strip()
    return out


def main():
    pages = sorted(p for p in ROOT.glob("*/index.html") if not p.parent.name.startswith("_"))
    pages.insert(0, ROOT / "index.html")
    sitemap = []
    for f in pages:
        key = "" if f.parent == ROOT else f.parent.name
        t = f.read_text(encoding="utf-8")
        t = re.sub(r"\s*" + re.escape(START) + r".*?" + re.escape(END), "", t, flags=re.S)
        # drop the old tags this script now writes
        t = re.sub(r'\n\s*<meta (name="(description|robots|twitter:[a-z]+)"|property="og:[a-z_:]+")[^>]*>', "", t)
        t = re.sub(r'\n\s*<link rel="canonical"[^>]*>', "", t)
        t = re.sub(r'\n\s*<script type="application/ld\+json">.*?</script>', "", t, flags=re.S)

        old_title = re.search(r"<title>(.*?)</title>", t, re.S).group(1)
        if key in PAGES:
            short, desc = PAGES[key]
        else:
            short, desc = archive_title(old_title), first_paragraph(t)
        title = short if key == "" else f"{short} | {NAME}"
        url = SITE + "/" + (key + "/" if key else "")

        tags = []
        if key in NOINDEX:
            tags.append('<meta name="robots" content="noindex">')
        if desc:
            tags.append(f'<meta name="description" content="{esc(desc)}">')
        tags += [
            f'<link rel="canonical" href="{url}">',
            f'<meta property="og:type" content="website">',
            f'<meta property="og:site_name" content="{NAME}">',
            f'<meta property="og:title" content="{esc(title)}">',
        ]
        if desc:
            tags.append(f'<meta property="og:description" content="{esc(desc)}">')
        tags += [
            f'<meta property="og:url" content="{url}">',
            f'<meta property="og:image" content="{SHARE_IMAGE}">',
            '<meta property="og:image:width" content="1200">',
            '<meta property="og:image:height" content="628">',
            '<meta name="twitter:card" content="summary_large_image">',
        ]
        if key == "":
            tags.append('<script type="application/ld+json">\n'
                        + json.dumps(EVENT, ensure_ascii=False, indent=2) + "\n  </script>")
        block = "\n  ".join([START] + tags + [END])

        t = re.sub(r"<title>.*?</title>", lambda m: f"<title>{esc(title)}</title>\n  {block}", t, count=1, flags=re.S)
        f.write_text(t, encoding="utf-8", newline="\n")

        if key not in NOINDEX:
            sitemap.append((url, lastmod(f), key))

    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url, mod, key in sitemap:
        lines.append("  <url>")
        lines.append(f"    <loc>{url}</loc>")
        if mod:
            lines.append(f"    <lastmod>{mod}</lastmod>")
        lines.append("  </url>")
    lines.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    (ROOT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\nDisallow: /_backup_html/\n\n"
        f"Sitemap: {SITE}/sitemap.xml\n", encoding="utf-8", newline="\n")

    print(f"{len(pages)} pages tagged, {len(sitemap)} in the sitemap, {len(NOINDEX)} hidden from Google")


if __name__ == "__main__":
    main()
