#!/usr/bin/env python3
"""Write a page of its own for each Lectio Terra post: lectio-terra/<name>/,
the series' contents page, lectio-terra/ itself, and its RSS feed, feed.xml.

Usage:
  python3 scripts/build_lectio_pages.py            rebuild every post that has a page
  python3 scripts/build_lectio_pages.py lt-0003    give these posts a page (and rebuild all)
  python3 scripts/build_lectio_pages.py --all      give every post a page

The Seasons page fills in its post with JavaScript, so search engines
and AI tools that don't run it see an empty page. A post page is the
Seasons page with one post already written into it: the same template
(seasons.html, read fresh each time), the same scripts, and for readers
with JavaScript the same page, margin labels, Wander pane and all. For
everyone else, the post's full text is there in the HTML.

A post's address is kept on its record in data/lectio-data.json, as
"page": "lectio-terra/sugar-maple/", from its subject's name. Like an ID, it
is fixed once published: if the name changes later, the address
doesn't. seasons.js reads it, so turning the page from a post page goes
to the next post's own page.

Each page carries <base href="/">, so the template's links, and the
scripts' fetches of data/, work from lectio-terra/<name>/ as they do from the
root. Links within the post (#footnote-1) are written out in full, since
the base would otherwise send them to the home page.

The sitemap and llms.txt list each post at its page, and seasons.html
names the page as canonical when it shows that post, so search engines
treat the page as the post's one address.

scripts/check_data.py says when a page no longer matches its post or
the template. Run this after editing a post, seasons.html or partials/
(after build_shared.py).
"""

import json
import re
import sys
import hashlib
import subprocess
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from email.utils import format_datetime
from html import escape, unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from datafile import FEED_CREDIT, load, save  # noqa: E402
import signs  # noqa: E402
from copy_lectio import EMPTY_EDGE, SUBSTACK_LINE  # noqa: E402
from post_render import render_post_body  # noqa: E402
from weeks import MONTHS, SEASONS, _offset, essay_day, essay_week, parse, season_name, week_days  # noqa: E402
from image_ld import image_ld  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SITE = 'https://earthlyhours.com'
TEMPLATE = ROOT / 'seasons.html'
# Each post's content digest and the date it last changed, for the
# Article's dateModified (written by main(), read by pages()).
MODIFIED = ROOT / 'lectio-terra' / 'modified.json'
ORCID = 'https://orcid.org/0000-0003-1310-694X'
HOME = ZoneInfo('America/New_York')
CONTENTS_TEMPLATE = ROOT / 'seasons-incipit.html'   # the contents page, lectio-terra/
LECTIO = ROOT / 'data' / 'lectio-data.json'
AUTHOR = 'Ryan Weberling'

# The same web copies setWebImage() in shared.js points at.
WEB_WIDTHS = (800, 1600, 2400)


def web_version(src, width):
    return re.sub(r'\.[^./]+$', f'-{width}.webp', src.replace('images/', 'images/web/', 1))


def slug(name):
    name = re.sub(r"['’]", '', unescape(name).lower())   # Lady's -> ladys
    return re.sub(r'[^a-z0-9]+', '-', name).strip('-')


def subjects():
    return {r['id']: r for r in load('species') + load('phenomena')}


def latin_name(subject):
    """A species' scientific name, or a phenomenon's Latin one (as
    resolveSpeciesFields() in shared.js)."""
    return (subject or {}).get('scientific') or (subject or {}).get('latin')


def plain(html):
    return re.sub(r'\s+', ' ', unescape(re.sub(r'<[^>]+>', '', html))).strip()


def summary(entry, limit=155):
    """The headnote's opening, for the page's description."""
    first = re.search(r'<p>(.*?)</p>', entry.get('bodyHtml', ''), re.S)
    text = plain(first.group(1)) if first else entry['title']
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(' ', 1)[0].rstrip(',;:—') + '…'


# A Substack subheading that only marks the calendar ("Waxing Crescent
# Moon; 30 Days to Summer Solstice"), not the subject.
CALENDAR_NOTE = re.compile(r'\bMoon\b|Days to|Equinox|Solstice|Cross-Quarter')


def tagline(entry):
    """The post's Substack subheading where it describes the subject."""
    sub = (entry.get('subtitle') or '').strip()
    return '' if not sub or CALENDAR_NOTE.search(sub) else sub


def describe(entry, subject):
    """The page's description, for search results and link previews: the
    subheading, then plainly what the page holds (Ryan, 16 November
    2026)."""
    name = subject_name(entry, subject)
    latin = (subject or {}).get('scientific') or (subject or {}).get('latin')
    month = long_date(entry['published']).split(' ')[0] if entry.get('published') else ''
    dry = (f'Curated readings and images for {name}' + (f' ({latin})' if latin else '')
           + (f', in season in {month} in New England' if month else ''))
    who = readers(entry)
    who = (', '.join(who[:-1]) + ' and ' + who[-1] if len(who) > 1 else ''.join(who))
    text = dry + (f', with {who}.' if who else '.')
    lead = tagline(entry)
    if lead:
        text = lead + ('' if lead[-1] in '.!?' else '.') + ' ' + text
    return text


def long_date(iso):
    y, m, d = map(int, iso.split('-'))
    months = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
              'August', 'September', 'October', 'November', 'December']
    return f'{months[m - 1]} {d}, {y}'


# A link from one post to another, as import_substack.py writes it.
POST_LINK = re.compile(r'seasons\.html\?season=\w+&(?:amp;)?entry=([^"&#\s]+)')


_BY_ID = None


def records():
    """The collection's readings, images and writing by ID (drafts aside)."""
    global _BY_ID
    if _BY_ID is None:
        _BY_ID = {r['id']: r for name in ('readings', 'images', 'writing') for r in load(name) if not r.get('draft')}
    return _BY_ID


def figure_records(entry):
    """A post's image records, in the order its body shows them."""
    found = []

    def walk(items):
        for item in items or []:
            if not isinstance(item, dict):
                continue
            for rid in [item.get('image'), *(item.get('figures') or [])]:
                r = records().get(rid) if isinstance(rid, str) else None
                if r and r not in found:
                    found.append(r)
            walk(item.get('items'))
    walk(entry.get('body'))
    return found


def body_html(entry, page, post_pages, alts):
    """The post rebuilt from the collection (post_render.py), as the
    Seasons page shows it; a post without a list of its pieces, as
    imported, without Substack's subscribe line. Its images pointed at
    their web copies and given their descriptions (alts, by file), and its
    links to other posts at their pages."""
    if entry.get('body'):
        html = render_post_body(entry, records())
    else:
        html = EMPTY_EDGE.sub('', SUBSTACK_LINE.sub('', entry.get('bodyHtml', '')).strip())

    def described(m):
        tag = m.group(0)
        src = re.search(r'\ssrc="([^"]+)"', tag)
        if not src or src.group(1) not in alts:
            return tag
        alt = escape(alts[src.group(1)])
        return re.sub(r'\salt="[^"]*"', f' alt="{alt}"', tag) if ' alt="' in tag else tag[:-1] + f' alt="{alt}">'
    html = re.sub(r'<img\b[^>]*>', described, html)
    html = re.sub(r'<video\b([^>]*)>(\s*<source src="([^"]+)")',
                  lambda m: (f'<video{m.group(1)} aria-label="{escape(alts[m.group(3)])}">{m.group(2)}'
                             if m.group(3) in alts else m.group(0)), html)
    html = POST_LINK.sub(lambda m: post_pages.get(m.group(1), m.group(0)), html)

    def image(m):
        attrs, src = m.group(1), m.group(2)
        srcset = ', '.join(f'{web_version(src, w)} {w}w' for w in WEB_WIDTHS)
        return (f'<img{attrs} src="{web_version(src, 1600)}" srcset="{srcset}" '
                f'sizes="(max-width: 680px) 92vw, 640px" data-master="{src}"')
    html = re.sub(r'<img\b([^>]*?)\ssrc="(images/[^"]+)"', image, html)
    html = re.sub(r'<img\b(?![^>]*\bloading=)', '<img loading="lazy"', html)
    return html.replace('href="#', f'href="{page}#')


def json_ld(entry, subject, url, image, description='', modified=None):
    data = {
        '@context': 'https://schema.org',
        '@type': 'Article',
        '@id': url,
        'headline': f'Lectio Terra: {subject_name(entry, subject)}',
        'name': entry['title'],
        'alternativeHeadline': tagline(entry) or None,
        'description': description or None,
        'url': url,
        'author': {'@type': 'Person', 'name': AUTHOR, 'url': ORCID, 'sameAs': ORCID},
        'isPartOf': {'@type': 'CreativeWorkSeries', 'name': 'Lectio Terra',
                     'url': f'{SITE}/lectio-terra/'},
        'publisher': {'@type': 'Organization', 'name': 'The Earthly Book of Hours', 'url': f'{SITE}/'},
    }
    if entry.get('published'):
        data['datePublished'] = entry['published']
        data['dateModified'] = max(modified or entry['published'], entry['published'])
    # The first figure, then every figure whose rights are open, described
    # for Google Images (image_ld.py).
    figures = [image_ld(r, f'{SITE}/{web_version(r["file"], 1600)}') for r in figure_records(entry)
               if (r.get('file') or '').startswith('images/')]
    figures = [f for f in figures if f]
    shown = [f for f in figures if f['contentUrl'] != image]
    first = next((f for f in figures if f['contentUrl'] == image), image or None)
    if first or shown:
        data['image'] = [x for x in [first, *shown] if x] if shown else first
    # Each study is kept from one place (data/site.json's "place").
    place = load('site').get('place')
    data = {k: v for k, v in data.items() if v is not None}
    if place:
        data['spatialCoverage'] = {
            '@type': 'Place',
            'name': place['name'].removeprefix('the '),
            'description': f'Near {place["near"]}, between {place["between"]}; {place["region"]}.',
            'geo': {'@type': 'GeoCoordinates', **place['geo']},
        }
    if subject:
        about = {'@type': 'Thing', 'name': subject['name']}
        if subject.get('id'):
            about['@id'] = about['url'] = f'{SITE}/id/{subject["id"]}/'
        if subject.get('scientific'):
            about['alternateName'] = subject['scientific']
        if subject.get('wikidata'):
            about['sameAs'] = f'https://www.wikidata.org/wiki/{subject["wikidata"]}'
        data['about'] = about
    # The trail Google shows above the result: the site, the series, the post.
    trail = {
        '@context': 'https://schema.org',
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': n, 'name': name, 'item': link}
            for n, (name, link) in enumerate([
                ('The Earthly Book of Hours', f'{SITE}/'),
                ('Lectio Terra', f'{SITE}/lectio-terra/'),
                (subject_name(entry, subject), url),
            ], start=1)
        ],
    }
    return ''.join(
        '<script type="application/ld+json">\n'
        + json.dumps(block, ensure_ascii=False, indent=2).replace('</', '<\\/')
        + '\n</script>\n'
        for block in (data, trail))


def citation_tags(entry, title):
    """For Zotero and other reference managers. DC.type makes Zotero save a
    blog post; citation_ tags alone make it a journal article."""
    tags = [('citation_title', title), ('citation_author', 'Weberling, Ryan')]
    if entry.get('published'):
        tags.append(('citation_publication_date', entry['published'].replace('-', '/')))
    tags.append(('DC.type', 'blogPost'))
    return ''.join(f'<meta name="{name}" content="{escape(value)}">\n' for name, value in tags)


def subject_name(entry, subject):
    if subject:
        return subject['name']
    # As parsePostTitle() in shared.js: "Week 12: Sugar Maple, …" -> "Sugar Maple".
    return re.split(r'[,(]', entry['title'].split(':', 1)[-1])[0].strip()


def readers(entry):
    """The post's readers: its record's list, else what its title gives,
    as parsePostTitle() in shared.js ("Week 37: Northern Red Oak (Susan
    Fenimore Cooper, …)" or the older "Week 12: Sugar Maple, A, B")."""
    if entry.get('readings'):
        return entry['readings']
    title = entry.get('title') or ''
    after = title.split(':', 1)[1].strip() if ':' in title else title.strip()
    m = re.match(r'^([^,(]+?)\s*\((.+)\)\s*$', after)
    parts = m.group(2).split(',') if m else after.split(',')[1:]
    return [p.strip() for p in parts if p.strip()]


def replace_once(text, pattern, new, flags=0):
    result, n = re.subn(pattern, lambda _: new, text, count=1, flags=flags)
    if n != 1:
        raise ValueError(f'seasons.html has changed: no match for {pattern!r}')
    return result


def standard_site_link(entry):
    """The post's standard.site document record, once scripts/syndicate.py
    has made it: the tag that shows the record is the site's own."""
    document = ((load('syndication').get('essays') or {}).get(entry['id']) or {}).get('document')
    return f'<link rel="site.standard.document" href="{escape(document)}">\n' if document else ''


def post_entry(entry):
    """The details seasons.js still needs on a post page, as JSON."""
    data = {'id': entry['id'], 'readingLabels': entry.get('readingLabels') or []}
    if entry.get('published'):
        data['day'] = essay_day(entry)
        data['week'] = essay_week(entry)
    text = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
    return f'<script type="application/json" id="post-entry">{text}</script>\n'



# Links written root-absolute (Ryan, 6 December 2026): the pages carry
# <base href="/">, which browsers honour, but some crawlers, translation
# proxies and preview fetchers ignore it and stack a relative link onto
# the folder (/lectio-terra/lectio-terra/sheet-moss). So every relative
# href, src, poster and srcset outside <script> becomes /…; the base stays
# for the pages' own scripts. build_days.py uses the same.
_SKIP = re.compile(r'^(?:[a-z][a-z0-9+.-]*:|/|#|\?|$)', re.I)
_ATTR = re.compile(r'(\s(?:href|src|poster)=")([^"]*)(")')
_SRCSET = re.compile(r'(\ssrcset=")([^"]*)(")')


def _root(url):
    return url if _SKIP.match(url) else '/' + url


def rootify(html):
    parts = re.split(r'(<script\b.*?</script>)', html, flags=re.S | re.I)
    for n in range(0, len(parts), 2):
        part = _ATTR.sub(lambda m: m.group(1) + _root(m.group(2)) + m.group(3), parts[n])
        parts[n] = _SRCSET.sub(lambda m: m.group(1) + ', '.join(
            ' '.join([_root(bit.split()[0])] + bit.split()[1:]) for bit in m.group(2).split(',') if bit.strip())
            + m.group(3), part)
    return ''.join(parts)

def render(template, season, entry, subject, alone, post_pages, alts, modified=None):
    page = entry['page']
    url = f'{SITE}/{page}'
    name = subject_name(entry, subject)
    title = f'Lectio Terra: {name}'
    description = escape(describe(entry, subject))
    credits = ', '.join(readers(entry))
    first = (entry.get('images') or [{}])[0].get('src', '')
    image = f'{SITE}/{web_version(first, 1600)}' if first.startswith('images/') else ''

    t = template
    t = replace_once(t, r'<head>\n', '<head>\n<!-- Built by scripts/build_lectio_pages.py from data/lectio-data.json and seasons.html; edit those, not this. -->\n<base href="/">\n')
    t = replace_once(t, r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{description}">')
    t = replace_once(t, r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{escape(title)}">')
    t = replace_once(t, r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{description}">')
    t = replace_once(t, r'<meta property="og:type" content="[^"]*">', '<meta property="og:type" content="article">')
    if image:
        t = replace_once(t, r'<meta property="og:image" content="[^"]*">\n(<meta property="og:image:[^\n]*\n)*',
                         f'<meta property="og:image" content="{image}">\n')
    t = replace_once(t, r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">')
    t = replace_once(t, r'<!-- No fixed canonical link here:[^\n]*\n', f'<link rel="canonical" href="{url}">\n' + standard_site_link(entry))
    t = replace_once(t, r'<title>[^<]*</title>', f'<title>{escape(title)} — The Earthly Book of Hours</title>')
    t = replace_once(t, r'</head>', citation_tags(entry, title) + json_ld(entry, subject, url, image, describe(entry, subject), modified) + '</head>')

    t = replace_once(t, r'<body class="season-reading-page">',
                     f'<body class="season-reading-page" data-season="{season}" data-entry="{entry["id"]}">')
    t = replace_once(t, r'\s*<!-- For readers and crawlers without JavaScript[^\n]*\n\s*<noscript>.*?</noscript>', '', re.S)
    # The season and the essay's own day, as a day's page has its date
    # (the site audit, 22 December 2026); the season alone without one.
    subtitle = season.capitalize()
    if entry.get('published'):
        m, d = (int(x) for x in essay_day(entry).split('-'))
        subtitle = season_name(essay_week(entry)) + f' ✦ {MONTHS[m - 1]} {d}'
    t = replace_once(t, r'(?<=aria-describedby="season-reading-subtitle-hint">)(?=</button>)', subtitle)
    t = replace_once(t, r'(?<=<button class="pane-link" id="season-reading-title" type="button" aria-describedby="season-reading-subtitle-hint">)[^<]*', escape(name))
    if latin_name(subject):
        t = replace_once(t, r'(?<=<em id="season-reading-latin">)', escape(latin_name(subject)))
    t = replace_once(t, r'(?<=<p class="season-post-dek" id="season-reading-dek">)', escape(credits))
    t = replace_once(t, r'<div id="season-reading-body"></div>',
                     f'<div id="season-reading-body">\n{body_html(entry, page, post_pages, alts)}\n</div>')
    t = t.replace(signs.PLACE, signs.aside(subject, f'/{page}'), 1)
    if alone:
        # The season's only post: nothing to turn to (as setSeason() in seasons.js).
        t = replace_once(t, r'<span class="season-turn-part" id="season-turn-part">', '<span class="season-turn-part" id="season-turn-part" hidden>')
    t = replace_once(t, r'(?=<script type="module" src="dfos-siwd.js">)', post_entry(entry))
    if entry.get('published'):
        t = replace_once(t, r'(?<=<p class="phenomena-list" id="season-reading-observation">)',
                         f'Published {long_date(entry["published"])}')
    return rootify(t)


def posts(data):
    for season, items in data['seasons'].items():
        for entry in items:
            yield season, entry


def assign_pages(data, wanted, everything):
    """Give the posts asked for an address, keeping any they already have."""
    by_subject = subjects()
    taken = {e['page'] for _, e in posts(data) if e.get('page')}
    added = 0
    for _, entry in posts(data):
        if entry.get('page') or not (everything or entry['id'] in wanted):
            continue
        base = slug(subject_name(entry, by_subject.get(entry.get('subject'))))
        page, n = f'lectio-terra/{base}/', 2
        while page in taken:
            page, n = f'lectio-terra/{base}-{n}/', n + 1
        entry['page'] = page
        taken.add(page)
        added += 1
    return added


def week_range(week):
    """A week's dates, month first: "December 28 – January 3"."""
    days = week_days(week)
    (m1, d1), (m2, d2) = days[0], days[-1]
    return (f'{MONTHS[m1 - 1]} {d1}–{d2}' if m1 == m2
            else f'{MONTHS[m1 - 1]} {d1} – {MONTHS[m2 - 1]} {d2}')


# The Essays opens with the season it is by the reader's date, then goes on
# round the year (Ryan, 29 December 2026). The page itself is the same all
# year, so the browser turns it; currentSeason() is in shared.js.
CURRENT_FIRST = """<script>
(function () {
  var list = document.querySelector('.lectio-contents');
  var now = list && list.querySelector('[data-season="' + currentSeason() + '"]');
  if (!now) return;
  while (list.firstElementChild !== now) list.appendChild(list.firstElementChild);
})();
</script>
"""


def contents(data, by_subject):
    """lectio-terra/ itself: every post with a page, by season, in the
    Seasons Incipit's page (its frame, menu and type)."""
    url = f'{SITE}/lectio-terra/'
    description = 'The essays, Lectio Terra: every weekly essay of The Earthly Book of Hours, by season, with its readers and week.'
    sections = []
    # The book's year, from winter; CURRENT_FIRST then opens it at the reader's season.
    for season in SEASONS:
        items = data['seasons'].get(season) or []
        rows = []
        # In the order of the book's year, from the season's first week.
        for entry in sorted(items, key=lambda e: _offset(*parse(essay_day(e))) if e.get('published') else 999):
            if not entry.get('page'):
                continue
            subject = by_subject.get(entry.get('subject'))
            latin = f' <em class="contents-latin">{escape(latin_name(subject))}</em>' if latin_name(subject) else ''
            details = [escape(', '.join(readers(entry)))]
            if entry.get('published'):
                # Its place in the book, not the day it came out (Ryan, 29 December 2026).
                week = essay_week(entry)
                details.append(f'<span class="contents-week">Week {week}, {week_range(week)}</span>')
            rows.append(f'      <li><a href="{entry["page"]}">{escape(subject_name(entry, subject))}</a>{latin}'
                        f'<span class="contents-details">{" · ".join(d for d in details if d)}</span></li>')
        if rows:
            sections.append(f'    <section data-season="{season}">\n    <h2 class="content-subhead">{season.capitalize()}</h2>\n'
                            f'    <ul class="contents-list">\n' + '\n'.join(rows) + '\n    </ul>\n    </section>')

    t = CONTENTS_TEMPLATE.read_text(encoding='utf-8')
    t = replace_once(t, r'<head>\n', '<head>\n<!-- Built by scripts/build_lectio_pages.py from data/lectio-data.json and seasons-incipit.html; edit those, not this. -->\n<base href="/">\n')
    t = replace_once(t, r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{description}">')
    t = replace_once(t, r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="The Essays — The Earthly Book of Hours">')
    t = replace_once(t, r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{description}">')
    t = replace_once(t, r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">')
    t = replace_once(t, r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">')
    t = replace_once(t, r'<title>[^<]*</title>', '<title>The Essays — The Earthly Book of Hours</title>')
    t = replace_once(t, r'<p class="page-kicker">[^<]*</p>', '<p class="page-kicker">The Seasons</p>')
    t = replace_once(t, r'<h1 class="page-title">[^<]*</h1>', '<h1 class="page-title">The Essays</h1>')
    t = replace_once(t, r'<p class="page-subtitle">[^<]*</p>', '<p class="page-subtitle">Lectio Terra, a weekly essay through the year</p>')
    t = replace_once(t, r'<article class="content-block">.*?</article>',
                     '<article class="content-block lectio-contents">\n' + '\n\n'.join(sections) + '\n  </article>', re.S)
    t = replace_once(t, r'<div class="turn-the-page visible incipit-onward">.*?</div>',
                     '<div class="turn-the-page visible incipit-onward"><span class="ttp-bracket">[</span>'
                     '<a class="page-action" href="seasons-incipit.html">the incipit</a>'
                     '<span class="ttp-sep" aria-hidden="true">|</span>'
                     '<a class="page-action" href="/">today</a>'
                     '<span class="ttp-bracket">]</span></div>', re.S)
    # The menu's Incipit item is the Incipit's own; nothing in it is this page.
    t = replace_once(t, r'<a class="active" href="seasons-incipit.html">', '<a href="seasons-incipit.html">')
    t = t.replace('</body>', CURRENT_FIRST + '</body>', 1)
    return rootify(t)


def rfc822(iso):
    """A post's date for RSS: noon UTC, so no reader's time zone moves it a day."""
    return format_datetime(datetime.fromisoformat(iso).replace(hour=12, tzinfo=timezone.utc))


def essay_item(entry, by_subject, alts=None):
    """A post's title and body (HTML) as a feed item: its first figure,
    its readers, the opening of its headnote and a link to its page.
    Shared by feed.xml and the year's feed (build_year_feed.py)."""
    subject = by_subject.get(entry.get('subject'))
    url = f'{SITE}/{entry["page"]}'
    title = f'Lectio Terra: {subject_name(entry, subject)}'
    first = (entry.get('images') or [{}])[0].get('src', '')
    image = web_version(first, 1600) if first.startswith('images/') else ''
    credits = ', '.join(readers(entry))
    body = ''
    if image and (ROOT / image).exists():
        alt = (alts or {}).get(first) or (entry.get('images') or [{}])[0].get('alt') or ''
        body += f'<p><img src="{SITE}/{image}" alt="{escape(alt)}"></p>'
    if credits:
        body += f'<p><em>{escape(credits)}</em></p>'
    body += f'<p>{escape(summary(entry, 400))}</p><p><a href="{url}">Read the post</a></p>'
    return title, body


def feed(data, by_subject, alts=None):
    """feed.xml: every post with a page, newest first, dated as first
    published (so a batch added together keeps each post's own date). Each
    item is known by its page's address, which is fixed, so correcting a
    post doesn't show it to readers as new."""
    entries = sorted((e for _, e in posts(data) if e.get('page') and e.get('published')),
                     key=lambda e: e['published'], reverse=True)
    items = []
    for entry in entries:
        url = f'{SITE}/{entry["page"]}'
        title, body = essay_item(entry, by_subject, alts)
        items.append(
            '  <item>\n'
            f'    <title>{escape(title)}</title>\n'
            f'    <link>{url}</link>\n'
            f'    <guid isPermaLink="true">{url}</guid>\n'
            f'    <pubDate>{rfc822(entry["published"])}</pubDate>\n'
            f'    <dc:creator>{escape(AUTHOR)}</dc:creator>\n'
            f'    <description>{escape(body)}</description>\n'
            '  </item>\n')
    # The newest post's date, not the time of the build, so an unchanged
    # feed is written the same each time.
    updated = f'  <lastBuildDate>{rfc822(entries[0]["published"])}</lastBuildDate>\n' if entries else ''
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!-- Built by scripts/build_lectio_pages.py from data/lectio-data.json; edit that, not this. -->\n'
            '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
            '<channel>\n'
            '  <title>Lectio Terra — The Earthly Book of Hours</title>\n'
            f'  <link>{SITE}/lectio-terra/</link>\n'
            f'  <atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>\n'
            '  <description>Weekly species studies, with readings and images, from The Earthly Book of Hours.</description>\n'
            '  <language>en</language>\n'
            f'  <copyright>{escape(FEED_CREDIT)}</copyright>\n'
            + updated + ''.join(items) +
            '</channel>\n</rss>\n')


def first_change(entry):
    """For a post the ledger doesn't hold yet: the last change to its
    Substack copy (where its text is corrected), else its publication."""
    copy = ROOT / 'data' / 'substack' / f'{entry["id"]}.html'
    try:
        when = subprocess.run(['git', 'log', '-1', '--format=%cs', '--', str(copy)], cwd=ROOT,
                              capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        when = ''
    return max(when, entry.get('published') or '') or None


def modified_dates(data, by_subject, post_pages, alts):
    """{post id: {digest, date}}: a post's date moves on only when what it
    says changes (its body, title, description or readers), not the frame."""
    ledger = json.loads(MODIFIED.read_text(encoding='utf-8')) if MODIFIED.exists() else {}
    today = datetime.now(HOME).date().isoformat()
    out = {}
    for _, entry in posts(data):
        if not entry.get('page'):
            continue
        subject = by_subject.get(entry.get('subject'))
        said = '\n'.join([subject_name(entry, subject), describe(entry, subject), ', '.join(readers(entry)),
                          entry.get('published') or '', body_html(entry, entry['page'], post_pages, alts)])
        digest = hashlib.sha256(said.encode('utf-8')).hexdigest()[:16]
        held = ledger.get(entry['id'])
        if held and held.get('digest') == digest:
            out[entry['id']] = held
        else:
            out[entry['id']] = {'digest': digest, 'date': today if held else first_change(entry)}
    return out


def pages(ledger=None):
    """{path: html} for every post with a page, the contents page and the feed."""
    data = load('lectio-data')
    template = TEMPLATE.read_text(encoding='utf-8')
    by_subject = subjects()
    alts = {image['file']: image['alt'] for image in load('images') if image.get('alt')}
    # Each post's page by its ID and old IDs, for links between posts.
    post_pages = {key: entry['page'] for _, entry in posts(data) if entry.get('page')
                  for key in [entry['id'], *(entry.get('aliases') or [])]}
    dates = modified_dates(data, by_subject, post_pages, alts)
    if ledger is not None:
        ledger.update(dates)
    built = {ROOT / entry['page'] / 'index.html':
             render(template, season, entry, by_subject.get(entry.get('subject')),
                    len(data['seasons'][season]) < 2, post_pages, alts,
                    (dates.get(entry['id']) or {}).get('date'))
             for season, entry in posts(data) if entry.get('page')}
    if built:
        built[ROOT / 'lectio-terra' / 'index.html'] = contents(data, by_subject)
        built[ROOT / 'feed.xml'] = feed(data, by_subject, alts)
    return built


def stale_pages():
    """Post pages that no longer match their post or the template."""
    ledger = {}
    stale = [path.relative_to(ROOT).as_posix() for path, html in pages(ledger).items()
             if not path.exists() or path.read_text(encoding='utf-8') != html]
    if ledger and (not MODIFIED.exists() or ledger_text(ledger) != MODIFIED.read_text(encoding='utf-8')):
        stale.append(MODIFIED.relative_to(ROOT).as_posix())
    return stale


def ledger_text(ledger):
    return json.dumps(dict(sorted(ledger.items())), ensure_ascii=False, indent=1) + '\n'


def main(args):
    everything = '--all' in args
    wanted = {a for a in args if not a.startswith('--')}
    data = load('lectio-data')
    known = {e['id'] for _, e in posts(data)}
    unknown = wanted - known
    if unknown:
        print(f'No such post: {", ".join(sorted(unknown))}', file=sys.stderr)
        return 1
    if assign_pages(data, wanted, everything):
        # Written as import_substack.py writes it.
        save('lectio-data', data)
    ledger = {}
    built = pages(ledger)
    if ledger:
        built[MODIFIED] = ledger_text(ledger)
    for path, html in built.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_text(encoding='utf-8') != html:
            path.write_text(html, encoding='utf-8')
            print(f'wrote {path.relative_to(ROOT).as_posix()}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
