# Philadelphia Tango Festival website: notes for Claude

## Styling: consistency over experimentation

Meredith's rule: always strive for CSS consistency instead of free experimentation.

- Reuse the shared styles in `website/styles/main.css` (headlines, `.subhead`, teasers, cards, buttons, dividers). Don't invent a one-off look for a single element or page.
- When something needs to stand out, change only what was asked (for example, a color). Keep font sizes, weights, title colors, spacing, shadows and layout the same as comparable elements.
- If a new style is really needed, make it a shared class that other pages can use, not an inline style or a page-only rule.
- The look follows the Philadelphia Argentine Tango School site (local code in `../../Philadelphia Tango School Website/pats`). Match it rather than diverging from it.
- Page layout: inner pages have a clean banner (one height on every inner page; only the homepage differs) with the page title centered in red below it. A light gray divider line goes between teasers, and above the first teaser only when there is text between the title and that teaser; with no text there, no line (the CSS handles this automatically).
- After any CSS change, bump the `main.css?v=` cache-buster on every page so browsers load the new file.

## Building pages

- The Complete Schedule page is generated from the schedule spreadsheet: run `python website/scripts/build_schedule_2027.py` from this folder whenever the spreadsheet changes. It rewrites only the part of `website/complete-schedule/index.html` between the `SCHEDULE START` and `SCHEDULE END` comments, and prints the page to `website/complete-schedule/schedule.pdf` (the download) with headless Chrome or Edge. The same run fills the activity cards on the For Non-Dancers page (between `NONDANCERS START` and `NONDANCERS END`) with the lectures, masterclasses, book presentation, concerts and milongas.
- The menu is plain HTML in every page (`#menu-drawer`), with its behavior in `website/scripts/menu.js`. A menu change has to be made on every page.

## Publishing

- The site deploys from `main` via GitHub Pages. Pushing to `main` makes changes live, so only do it when Meredith says so.

## SEO

- `python website/scripts/build_seo.py` sets every page's title, meta description, canonical link and share-preview tags (between `SEO START` and `SEO END` in the head), adds the festival Event data to the homepage, and rewrites `website/sitemap.xml` and `website/robots.txt`. Page titles and descriptions live in the script's `PAGES` list; hidden pages are in `NOINDEX`. Rerun it whenever a page is added, removed or renamed, and update the Event data each festival year.
