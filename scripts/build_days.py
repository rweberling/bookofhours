#!/usr/bin/env python3
"""Write a page of its own for each released day: days/MM-DD/, with its
share card, days/MM-DD/card.jpg.

Usage:
  python3 scripts/build_days.py            write the pages, and draw the cards that are due
  python3 scripts/build_days.py --pages    the pages only (no browser needed)

A day's page is the Seasons page (seasons.html, read fresh each time)
with the day already written into it, as a post page is (build_lectio_
pages.py): the card (its image and caption, its reading, citation and
notes), the week around it (its number and dates, its essay, its seven
days) and its own title, description, canonical address and link-preview
tags ("November 26: Wild Turkey"). seasons.js then only enhances it: the
lightbox, turning the page round the week, ?preview, Wander and keep this
page. The address has no year: a card returns on its date every year.

The card is the markup dayCardHTML() in seasons.js writes for a draft
shown with ?preview; scripts/check_pages.js checks the two agree. The
week strip is renderWeek()'s, which redraws it on the page.

Drafts get no page: seasons.html?day=MM-DD&preview shows them, as before.
seasons.html?day=MM-DD (and "Today", seasons.html) goes on to a day's
page in the browser. An essay's own day (weeks.essay_day) has no day
page: its essay's page (lectio-terra/<name>/) is that day's page, and
shows the same week above it.

The share card (og:image) is the day's keep card, wide (1200×630), drawn
by keep.js from the built page (scripts/day_card.js, in Chromium, at noon
Boston time on the day's own date, so its colours are that day's and the
same at every build). Its address carries a digest of what it is drawn
from (?v=…), so link previews fetch it afresh when it changes, and the
build redraws only cards whose digest moved.

scripts/build.py runs this; scripts/check_data.py and build.py --check
say when a page no longer matches.
"""

import hashlib
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from datafile import creator_names, load  # noqa: E402
from build_lectio_pages import (latin_name, posts, replace_once, rootify, subject_name,  # noqa: E402
                                web_version, WEB_WIDTHS)
from image_ld import image_ld  # noqa: E402
from weeks import (_offset, before_week, coming_week, essay_day, essay_week, parse,  # noqa: E402
                   season_name, season_of_week, week_days, week_of)

SITE = 'https://earthlyhours.com'
TEMPLATE = ROOT / 'seasons.html'
OUT = ROOT / 'days'
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
          'September', 'October', 'November', 'December']
BOOK = 'The Earthly Book of Hours'
SIZES = '(max-width: 680px) 92vw, 640px'
# What the share card is drawn with, besides the day's own records.
CARD_CODE = [ROOT / 'keep.js', ROOT / 'seasons.js', ROOT / 'css' / 'styles.css', HERE / 'day_card.js']


def esc(text):
    """As escapeHTML() in shared.js, so the page and the script agree."""
    return (str(text or '').replace('&', '&amp;').replace('<', '&lt;')
            .replace('>', '&gt;').replace('"', '&quot;'))


def date_words(key):
    m, d = (int(x) for x in key.split('-'))
    return f'{MONTHS[m - 1]} {d}'


# ── The card, as dayCardHTML() in seasons.js writes it ──────────────────

def record_mark(rid):
    return (f'<a class="record-mark" href="/id/{esc(rid)}/" title="The record: {esc(rid)}" '
            f'aria-label="The record, {esc(rid)}">¶</a>') if rid else ''


def web_image_attrs(src):
    """setWebImage() in shared.js, as attributes."""
    if not src.startswith('images/'):
        return f' data-master="{esc(src)}" src="{esc(src)}"'
    srcset = ', '.join(f'{web_version(src, w)} {w}w' for w in WEB_WIDTHS)
    return f' data-master="{esc(src)}" sizes="{SIZES}" srcset="{srcset}" src="{web_version(src, 1600)}"'


def reading_html(reading):
    """readingHTML() in shared.js: verse a block to a line."""
    if not (reading.get('display') or {}).get('verse'):
        return reading.get('text') or ''
    out = []
    for line in re.split(r'<br\s*/?>', reading['text'], flags=re.I):
        lead = re.match(r'^(?:&nbsp;)*', line).group(0)
        if not line[len(lead):].strip():
            out.append('<span class="verse-gap"></span>')
            continue
        indent = len(lead) / 6
        indent = int(indent) if indent == int(indent) else indent
        out.append(f'<span class="verse-line" style="--indent: {indent}">{line[len(lead):]}</span>')
    return ''.join(out)


def note_refs(html):
    return re.sub(r'<a href="#footnote-(\d+)"[^>]*>\1</a>',
                  lambda m: (f'<a class="footnote-ref" id="footnote-anchor-{m.group(1)}" '
                             f'href="#footnote-{m.group(1)}" aria-label="Note {m.group(1)}">{m.group(1)}</a>'), html)


def notes(footnotes):
    if not footnotes:
        return ''
    out = []
    for note in footnotes:
        n = note['marker']
        number = (f'<a class="footnote-number" href="#footnote-anchor-{n}" '
                  f'aria-label="Back to the text, note {n}">{n}</a>')
        html = note['text'] if re.match(r'^\s*<p>', note['text']) else f'<p>{note["text"]}</p>'
        out.append(re.sub(r'^\s*<p>', lambda _: f'<p class="footnote" id="footnote-{n}">{number}', html, count=1))
    return '<aside class="footnotes" aria-label="Notes">' + ''.join(out) + '</aside>'


def card_html(reading, image):
    html = ''
    if image:
        html += (f'<figure class="day-figure"><a target="_blank" href="{esc(image["file"])}">'
                 f'<img alt="{esc(image.get("alt"))}"{web_image_attrs(image["file"])}></a>'
                 f'<figcaption id="day-caption">{image.get("caption") or ""}{record_mark(image["id"])}</figcaption></figure>')
    if reading:
        verse = ' class="reading-verse"' if (reading.get('display') or {}).get('verse') else ''
        citation = (reading.get('citation') or {}).get('display') or ''
        html += f'<ol class="day-reading"><li{verse} id="day-quote">{note_refs(reading_html(reading))}</li></ol>'
        if citation:
            html += f'<div class="reading-citation" id="day-attr">{citation}{record_mark(reading["id"])}</div>'
        html += notes(reading.get('footnotes'))
    return html


# ── The week, as renderWeek() in seasons.js writes it ───────────────────

# A week's eighth day, noted on that day (Ryan, 20 December 2026);
# WEEK_NOTES in seasons.js keeps the same.
WEEK_NOTES = {
    '12-20': 'The year’s eve: Week 52’s eighth day. Fifty-two weeks of seven leave one day over, and it falls here, before the year turns at the solstice.',
    '02-29': 'Leap day: Week 10’s eighth day, kept once every four years.',
}


def week_keys(key):
    """The week's days ("MM-DD"), its number (None on 20 December) and season."""
    m, d = (int(x) for x in key.split('-'))
    number = week_of(m, d)
    if number is None:
        return [key], None, 'autumn'
    return [f'{mm:02d}-{dd:02d}' for mm, dd in week_days(number)], number, season_of_week(number)


def range_words(keys):
    """weekRangeWords(): "November 29 – December 5", "February 22–28"."""
    (m1, d1), (m2, d2) = [(int(x) for x in k.split('-')) for k in (keys[0], keys[-1])]
    return (f'{MONTHS[m1 - 1]} {d1}–{d2}' if m1 == m2
            else f'{MONTHS[m1 - 1]} {d1} – {MONTHS[m2 - 1]} {d2}')


def essays_of_week(number, essays):
    """essaysOfWeek(): every post of the week (weeks.essay_week: the week
    its title names, though it may be kept on the day before the week
    begins), in the order of the book's year."""
    return sorted((e for e in essays if essay_week(e) == number), key=lambda e: _offset(*parse(essay_day(e))))


def coming():
    """The coming essays (calendar.essaysAhead): [(date, subject)]."""
    return sorted((date.fromisoformat(a['date']), a.get('subject') or '')
                  for a in (load('syndication').get('calendar') or {}).get('essaysAhead', []))


def fulfilled(essays):
    """{MM-DD of a coming essay: the published post that came out for it}.
    A post fulfils a coming essay when it is kept on that day, or else
    when it is the same week's and came out within six days of it."""
    used, out = set(), {}
    aheads = [(day, f'{day:%m-%d}') for day, _ in coming()]
    for exact in (True, False):
        for day, key in aheads:
            if key in out:
                continue
            match = next((e for e in essays if e['id'] not in used and (
                essay_day(e) == key if exact else
                essay_week(e) == coming_week(key)
                and abs((date.fromisoformat(e['published']) - day).days) <= 6)), None)
            if match:
                used.add(match['id'])
                out[key] = match
    return out


def post_address(season, entry):
    return f'/{entry["page"]}' if entry.get('page') else f'seasons.html?season={season}&entry={entry["id"]}'


def week_html(key, by_date, essays, names, by_subject, ahead=None, week=None):
    """The week above a day: the day's own, or (week) the one an essay
    kept on that day belongs to."""
    number = week or week_of(*parse(key))
    keys = [f'{m:02d}-{d:02d}' for m, d in week_days(number)]
    # The essays, {MM-DD: (name, address, week)}: each published post on its
    # day, and each coming essay on its day's placeholder page, days/MM-DD/;
    # not a day with a card.
    found = {}
    for essay in essays_of_week(number, essays) + [e for e in essays if essay_day(e) in keys]:
        found.setdefault(essay_day(essay), (
            subject_name(essay, by_subject.get(essay.get('subject'))),
            post_address(essay['season'], essay), essay_week(essay)))
    for k, name in (ahead or {}).items():
        if k in keys or coming_week(k) == number:
            found.setdefault(k, (name or 'This week’s essay', f'/days/{k}/', coming_week(k)))
    found = {k: v for k, v in found.items() if k not in by_date}
    # The week's own essay may be kept outside its seven days: on the eve
    # of the week it opens (Ryan, 29 December 2026), or, out late, after
    # it. It stands at that end of the strip. An essay kept on one of these
    # days that belongs to another week is named as that week's.
    own = {k for k, v in found.items() if v[2] == number}
    outside = sorted(own - set(keys))
    shown = ([k for k in outside if before_week(k, number)] + keys
             + [k for k in outside if not before_week(k, number)])
    # Red-letter days (Ryan, 22 December 2026): the essay days are set in
    # rubric red in the strip itself, as feasts were in a calendar, in place
    # of a separate line naming them (renderWeek() in seasons.js the same).
    red = ' class="red-letter" title="The week’s essay"'
    items = []
    for k in shown:
        card = by_date.get(k)
        name = (names.get(card['subject'], '') if card else found[k][0] if k in own
                else f'Week {found[k][2]}’s essay' if k in found else '')
        day = int(k.split('-')[1])
        label = f'<span class="season-week-date">{day}</span>' + (
            f' <span class="season-week-subject">{esc(name)}</span>' if name else '')
        if k == key:
            items.append(f'<li{red if k in own else ""} aria-current="date">{label}</li>')
        elif card:
            items.append(f'<li><a href="/days/{k}/">{label}</a></li>')
        elif k in found:
            items.append(f'<li{red if k in own else ""}><a href="{esc(found[k][1])}">{label}</a></li>')
        else:
            items.append(f'<li class="season-week-empty">{label}</li>')
    note = WEEK_NOTES.get(key)
    note_line = f'<p class="season-week-note">{esc(note)}</p>' if note else ''
    pages = sum(1 for k in shown if k in by_date or k in own)
    return (f'<p class="season-week-head">Week {number} · {range_words(keys)}</p>{note_line}'
            f'<ol class="season-week-days">{"".join(items)}</ol>'), pages


# ── The page ────────────────────────────────────────────────────────────

def words_list(names):
    names = [n for n in names if n]
    return ', '.join(names[:-1]) + ' and ' + names[-1] if len(names) > 1 else ''.join(names)


def reading_author(reading):
    edition = (reading.get('citation') or {}).get('edition') or {}
    return ' and '.join(c['name'] for c in edition.get('contributors', []) if c.get('role') == 'author')


def keep_names(reading, image):
    """The names a day's saved keep card is named by: the reading's first
    author, then the image's makers, as readingAuthor() and imageCredit()
    in shared.js give them (check_pages.js holds the two together). Written
    into the page, so the browser needn't load the whole collection for
    them (the performance review, 25 December 2026)."""
    names = []
    edition = ((reading or {}).get('citation') or {}).get('edition') or {}
    author = next((c.get('name') for c in edition.get('contributors', []) if c.get('role') == 'author'), None)
    if author:
        names.append(author)
    if not image:
        return names

    def people(group):
        found = [p.get('name') for p in group if p and p.get('name')]
        return found[:1 if len(found) > 2 else 2] if found else None

    creator = image.get('creator')
    made = people(creator if isinstance(creator, list) else [creator])
    if made:
        return names + made
    if image.get('credit'):
        return names + [{'name': image['credit'], 'whole': True}]
    ed = image.get('edition') or {}
    book = (people([c for c in ed.get('contributors', []) if c.get('role') == 'author'])
            or people([c for c in ed.get('contributors', []) if c.get('role') == 'editor']))
    if book:
        return names + book
    for whole in (ed.get('container'), image.get('institution')):
        if whole:
            return names + [{'name': whole, 'whole': True}]
    return names


def describe(day, subject, reading, image):
    """As the day's record page says it (build_records.day_page)."""
    name = subject.get('name') or ''
    latin = latin_name(subject)
    writer = reading_author(reading or {})
    maker = creator_names(image) if image else ''
    credits = words_list([f'words by {writer}' if writer else '', f'an image by {maker}' if maker else ''])
    return (f'{date_words(day["date"])} in {BOOK}, a day-by-day year of art, literature and ecology: {name}'
            + (f' ({latin})' if latin else '') + ', in season in New England'
            + (f', with {credits}.' if credits else '.'))


def card_digest(day, subject, reading, image):
    """What the share card is drawn from."""
    digest = hashlib.sha256()
    # The image's pin (its Pinterest text) isn't drawn on the card.
    image = {k: v for k, v in image.items() if k != 'pin'}
    digest.update(json.dumps([day, subject, reading, image], sort_keys=True, ensure_ascii=False).encode())
    for path in CARD_CODE:
        digest.update(path.read_bytes())
    master = ROOT / web_version(image['file'], 1600) if image and image.get('file', '').startswith('images/') else None
    if master and master.exists():
        digest.update(master.read_bytes())
    return digest.hexdigest()[:10]


def json_ld(day, subject, url, card, title, description, image=None):
    name = subject.get('name') or ''
    page = {
        '@context': 'https://schema.org',
        '@type': 'WebPage',
        'name': title,
        'description': description,
        'url': url,
        'image': card,
        'mainEntity': {'@id': f'{SITE}/id/{day["id"]}/'},
        'isPartOf': {'@type': 'WebSite', 'name': BOOK, 'url': f'{SITE}/'},
    }
    # The day's picture, for Google Images, where its rights are open.
    shown = image_ld(image, f'{SITE}/{web_version(image["file"], 1600)}') \
        if image and (image.get('file') or '').startswith('images/') else None
    if shown:
        page['primaryImageOfPage'] = shown
    if subject:
        about = {'@type': 'Thing', '@id': f'{SITE}/id/{subject["id"]}/', 'name': name}
        if latin_name(subject):
            about['alternateName'] = latin_name(subject)
        if subject.get('wikidata'):
            about['sameAs'] = f'https://www.wikidata.org/wiki/{subject["wikidata"]}'
        page['about'] = about
    trail = {
        '@context': 'https://schema.org',
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': n, 'name': label, 'item': link}
            for n, (label, link) in enumerate([
                (BOOK, f'{SITE}/'), ('The Seasons', f'{SITE}/seasons.html'), (title, url)], start=1)
        ],
    }
    return ''.join('<script type="application/ld+json">\n'
                   + json.dumps(block, ensure_ascii=False, indent=2).replace('</', '<\\/')
                   + '\n</script>\n' for block in (page, trail))


def render(template, day, ctx):
    subject = ctx['subjects'].get(day['subject']) or {}
    reading = ctx['readings'].get(day['reading'])
    image = ctx['images'].get(day['image'])
    key = day['date']
    url = f'{SITE}/days/{key}/'
    name = subject.get('name') or ''
    when = date_words(key)
    title = f'{when}: {name}' if name else when
    description = describe(day, subject, reading, image)
    card = f'{url}card.jpg?v={card_digest(day, subject, reading, image)}'
    card_alt = f'{title}, the day’s card' + (f'. {image["alt"]}' if image and image.get('alt') else '')
    week, pages = week_html(key, ctx['by_date'], ctx['essays'], ctx['names'], ctx['subjects'], ctx['ahead'])
    _, number, season = week_keys(key)
    turnable = pages > 1 or len(ctx['lectio']['seasons'].get(season) or []) > 1

    t = template
    t = replace_once(t, r'<p class="colophon"><span>A weekly essay from <a href="seasons-incipit.html">Lectio Terra</a></span></p>',
                     '<p class="colophon"><span>A day in <a href="seasons-incipit.html">the Seasons</a></span></p>')
    t = replace_once(t, r'<head>\n', '<head>\n<!-- Built by scripts/build_days.py from data/days.json and seasons.html; edit those, not this. -->\n<base href="/">\n')
    t = replace_once(t, r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{esc(description)}">')
    t = replace_once(t, r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{esc(title)}">')
    t = replace_once(t, r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{esc(description)}">')
    t = replace_once(t, r'<meta property="og:type" content="[^"]*">', '<meta property="og:type" content="article">')
    t = replace_once(t, r'<meta property="og:image" content="[^"]*">\n(<meta property="og:image:[^\n]*\n)*',
                     f'<meta property="og:image" content="{esc(card)}">\n'
                     '<meta property="og:image:width" content="1200">\n'
                     '<meta property="og:image:height" content="630">\n'
                     f'<meta property="og:image:alt" content="{esc(card_alt)}">\n')
    t = replace_once(t, r'<meta name="twitter:card" content="[^"]*">',
                     '<meta name="twitter:card" content="summary_large_image">\n'
                     f'<meta name="twitter:title" content="{esc(title)}">\n'
                     f'<meta name="twitter:description" content="{esc(description)}">\n'
                     f'<meta name="twitter:image" content="{esc(card)}">\n'
                     f'<meta name="twitter:image:alt" content="{esc(card_alt)}">')
    t = replace_once(t, r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">')
    t = replace_once(t, r'<!-- No fixed canonical link here:[^\n]*\n', f'<link rel="canonical" href="{url}">\n')
    t = replace_once(t, r'<title>[^<]*</title>', f'<title>{esc(title)} — {BOOK}</title>')
    t = replace_once(t, r'</head>', json_ld(day, subject, url, card, title, description, image) + '</head>')

    t = replace_once(t, r'<body class="season-reading-page">', f'<body class="season-reading-page" data-day="{key}">')
    t = replace_once(t, r'\s*<!-- For readers and crawlers without JavaScript[^\n]*\n\s*<noscript>.*?</noscript>', '', re.S)
    t = replace_once(t, r'(?<=aria-describedby="season-reading-subtitle-hint">)(?=</button>)',
                     f'{season_name(number)} ✦ {when}')
    t = replace_once(t, r'(?<=<button class="pane-link" id="season-reading-title" type="button" aria-describedby="season-reading-subtitle-hint">)[^<]*', esc(name))
    if latin_name(subject):
        t = replace_once(t, r'(?<=<em id="season-reading-latin">)',
                         f'<a class="latin-link" href="/id/{subject["id"]}/" title="{esc(gloss(subject))}">{esc(latin_name(subject))}</a>')
    t = replace_once(t, r'<nav class="season-week" id="season-week" aria-label="This week" hidden></nav>',
                     f'<nav class="season-week" id="season-week" aria-label="This week">{week}</nav>')
    t = replace_once(t, r'<div id="season-reading-body"></div>',
                     f'<div id="season-reading-body" data-keep-names="{esc(json.dumps(keep_names(reading, image), ensure_ascii=False))}">{card_html(reading, image)}</div>')
    if not turnable:
        t = replace_once(t, r'<span class="season-turn-part" id="season-turn-part">', '<span class="season-turn-part" id="season-turn-part" hidden>')
    return rootify(t)


def render_ahead(template, key, name, ctx):
    """A coming essay's day, until the essay is in (Ryan, 6 December
    2026: the essays are often ready only part way through their day):
    the week above, and a note that the essay comes out on this day and
    will be here, with the letters. Kept out of search (noindex)."""
    url = f'{SITE}/days/{key}/'
    when = date_words(key)
    named = name or 'This week’s essay'
    title = f'{when}: {name}, this week’s essay' if name else f'{when}: this week’s essay'
    subject = next((s for s in ctx['subjects'].values() if name and s.get('name') == name), {})
    description = (f'{when} in The Earthly Book of Hours: this week’s essay'
                   + (f', on {name},' if name else '') + ' comes out today and will be here once it is published.')
    week, _ = week_html(key, ctx['by_date'], ctx['essays'], ctx['names'], ctx['subjects'], ctx['ahead'], coming_week(key))
    number = coming_week(key)
    note = re.sub(r'<(?!/?(em|i)\b)[^>]+>', '', ((subject.get('gloss') or {}).get('text')) or '')
    body = (f'<p>This week’s essay{", on " + esc(name) + "," if name else ""} '
            f'comes out on {when}, and will be here once it is published.</p>'
            + (f'<p>{note}</p>' if note else '')
            + '<p>To have it by email, subscribe to <a href="#letters">the letters</a>. '
              'The week’s other days are above.</p>')
    t = template
    t = replace_once(t, r'<p class="colophon"><span>A weekly essay from <a href="seasons-incipit.html">Lectio Terra</a></span></p>',
                     '<p class="colophon"><span>A day in <a href="seasons-incipit.html">the Seasons</a></span></p>')
    t = replace_once(t, r'<head>\n', '<head>\n<!-- Built by scripts/build_days.py from data/syndication.json (calendar.essaysAhead) and seasons.html; edit those, not this. -->\n<base href="/">\n<meta name="robots" content="noindex">\n')
    t = replace_once(t, r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{esc(description)}">')
    t = replace_once(t, r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{esc(title)}">')
    t = replace_once(t, r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{esc(description)}">')
    t = replace_once(t, r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">')
    t = replace_once(t, r'<!-- No fixed canonical link here:[^\n]*\n', f'<link rel="canonical" href="{url}">\n')
    t = replace_once(t, r'<title>[^<]*</title>', f'<title>{esc(title)} — {BOOK}</title>')
    t = replace_once(t, r'<body class="season-reading-page">', f'<body class="season-reading-page" data-day="{key}">')
    t = replace_once(t, r'\s*<!-- For readers and crawlers without JavaScript[^\n]*\n\s*<noscript>.*?</noscript>', '', re.S)
    t = replace_once(t, r'(?<=aria-describedby="season-reading-subtitle-hint">)(?=</button>)',
                     f'{season_name(number)} ✦ {when}')
    t = replace_once(t, r'(?<=<button class="pane-link" id="season-reading-title" type="button" aria-describedby="season-reading-subtitle-hint">)[^<]*', esc(named))
    if latin_name(subject):
        t = replace_once(t, r'(?<=<em id="season-reading-latin">)',
                         f'<a class="latin-link" href="/id/{subject["id"]}/" title="{esc(gloss(subject))}">{esc(latin_name(subject))}</a>')
    t = replace_once(t, r'<nav class="season-week" id="season-week" aria-label="This week" hidden></nav>',
                     f'<nav class="season-week" id="season-week" aria-label="This week">{week}</nav>')
    t = replace_once(t, r'<div id="season-reading-body"></div>', f'<div id="season-reading-body">{body}</div>')
    # Nothing to keep yet, but the page turns round the week as a day's
    # does (Ryan, 26 December 2026): "turn the page" alone. Keep is
    # hidden, not removed: seasons.js wires the buttons as the page opens.
    t = replace_once(t, r'<span class="ttp-sep" aria-hidden="true">\|</span>', '<span class="ttp-sep" aria-hidden="true" style="display: none">|</span>')
    t = replace_once(t, r'<button class="page-action" id="keep-page"', '<button class="page-action" id="keep-page" style="display: none"')
    return rootify(t)


def render_onward(key, essay):
    """A published essay's day: a page that goes on to the essay, so a
    link to its day (shared while the essay was still to come) still
    leads to it."""
    to = '/' + essay['page']
    name = esc(essay.get('title') or 'the essay')
    return ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<!-- Built by scripts/build_days.py: this day is its essay\'s, which has a page of its own. -->\n'
            f'<title>{name} — {BOOK}</title>\n<meta name="robots" content="noindex">\n'
            f'<link rel="canonical" href="{SITE}{to}">\n<meta http-equiv="refresh" content="0; url={to}">\n'
            f'<script>location.replace({json.dumps(to)} + location.hash);</script>\n</head>\n<body>\n'
            f'<p><a href="{to}">{name}</a></p>\n</body>\n</html>\n')


def gloss(subject):
    """setLatinLine()'s tooltip: the name's gloss, plain, else "About …"."""
    text = re.sub(r'<[^>]+>', '', ((subject.get('gloss') or {}).get('text')) or '')
    return text or f'About {subject.get("name") or "the name"}'


def context():
    lectio = load('lectio-data')
    essays = []
    for season, entry in posts(lectio):
        if entry.get('published'):
            essays.append({**entry, 'season': season})
    subjects = {r['id']: r for r in load('species') + load('phenomena')}
    days = sorted((d for d in load('days') if not d.get('draft')), key=lambda d: d['date'])
    by_date = {d['date']: d for d in days}
    return {
        'ahead': essays_ahead(essays, by_date),
        'lectio': lectio, 'essays': essays, 'subjects': subjects,
        'names': {k: v.get('name') or '' for k, v in subjects.items()},
        'readings': {r['id']: r for r in load('readings') if not r.get('draft')},
        'images': {i['id']: i for i in load('images') if not i.get('draft')},
        'days': days, 'by_date': by_date,
    }


def essays_ahead(essays, by_date):
    """{MM-DD: subject} for each coming essay (data/syndication.json,
    calendar.essaysAhead, kept by the weekly run from the desk) not yet
    published (fulfilled()) whose day has no card."""
    done = fulfilled(essays)
    return {f'{day:%m-%d}': name for day, name in coming()
            if f'{day:%m-%d}' not in by_date and f'{day:%m-%d}' not in done}


def pages():
    """{path: html} for every released day."""
    template = TEMPLATE.read_text(encoding='utf-8')
    ctx = context()
    return {OUT / d['date'] / 'index.html': render(template, d, ctx) for d in ctx['days']}


def other_pages():
    """{path: text} for the days that aren't cards: each coming essay's
    placeholder, each published essay's forwarding page,
    days/ahead.json, the coming essays for seasons.js (its week strip and
    "Today"), and days/forward.json, where seasons.html sends each date."""
    template = TEMPLATE.read_text(encoding='utf-8')
    ctx = context()
    out = {OUT / k / 'index.html': render_ahead(template, k, name, ctx) for k, name in ctx['ahead'].items()}
    for essay in ctx['essays']:
        key = essay_day(essay)
        if essay.get('page') and key not in ctx['by_date'] and key not in ctx['ahead']:
            out[OUT / key / 'index.html'] = render_onward(key, essay)
    # A coming essay that came out on another day (a day late): the day it
    # was expected on goes on to it too, so a link to its placeholder
    # still leads somewhere.
    for key, essay in fulfilled(ctx['essays']).items():
        page = OUT / key / 'index.html'
        if essay.get('page') and key not in ctx['by_date'] and page not in out:
            out[page] = render_onward(key, essay)
    out[OUT / 'ahead.json'] = json.dumps(
        [{'date': k, 'subject': v, 'week': coming_week(k)} for k, v in ctx['ahead'].items()], ensure_ascii=False) + '\n'
    # days/forward.json, {"MM-DD": address}: where seasons.html sends each
    # date (a card's page, a coming essay's placeholder, a published
    # essay's own page), so it can go on before loading anything else
    # (the performance review, 25 December 2026: every Wander the
    # Seasons link passes through it). A date not listed takes the long
    # way, as before.
    forward = {d['date']: f'/days/{d["date"]}/' for d in ctx['days']}
    forward.update({k: f'/days/{k}/' for k in ctx['ahead']})
    for path, html in out.items():
        m = re.search(r'<link rel="canonical" href="' + re.escape(SITE) + r'(/[^"]*)">', html) if path.name == 'index.html' else None
        if m and path.parent.name not in forward and 'http-equiv="refresh"' in html:
            forward[path.parent.name] = m.group(1)
    out[OUT / 'forward.json'] = json.dumps(dict(sorted(forward.items())), ensure_ascii=False) + '\n'
    return out


CARD_MARK = re.compile(r'<meta property="og:image" content="[^"?]+\?v=([0-9a-f]+)">')


CARDS = OUT / 'cards.json'   # each card's digest as last drawn: {"MM-DD": "…"}


def drawn():
    return json.loads(CARDS.read_text()) if CARDS.exists() else {}


def card_due(path, html, done=None):
    """A page whose share card is missing or drawn from other data."""
    done = drawn() if done is None else done
    want = CARD_MARK.search(html).group(1)
    return not (path.parent / 'card.jpg').exists() or done.get(path.parent.name) != want


def stale_pages():
    """Day pages (or their cards) that no longer match the data, and pages
    of days no longer released."""
    built = pages()
    other = other_pages()
    done = drawn()
    out = [p.relative_to(ROOT).as_posix() for p, html in built.items()
           if not p.exists() or p.read_text(encoding='utf-8') != html or card_due(p, html, done)]
    out += [p.relative_to(ROOT).as_posix() for p, text in other.items()
            if not p.exists() or p.read_text(encoding='utf-8') != text]
    if OUT.exists():
        out += [p.relative_to(ROOT).as_posix() for p in sorted(OUT.glob('*/index.html'))
                if p not in built and p not in other]
    return out


def draw_cards(due):
    """Draw the share cards for these days (MM-DD) in one browser."""
    if not due:
        return 0
    result = subprocess.run(['node', str(HERE / 'day_card.js'), *due], cwd=ROOT, env={
        **__import__('os').environ, 'LANG': 'C.UTF-8'})
    return result.returncode


def main(args):
    built = pages()
    other = other_pages()
    for path, html in {**built, **other}.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_text(encoding='utf-8') != html:
            path.write_text(html, encoding='utf-8')
            print(f'wrote {path.relative_to(ROOT).as_posix()}')
    # A day no longer released (set back to draft), or a placeholder
    # whose essay has gone, loses its page.
    if OUT.exists():
        for path in sorted(OUT.glob('*/index.html')):
            if path not in built and path not in other:
                for f in path.parent.iterdir():
                    f.unlink()  # its page and its card
                path.parent.rmdir()
                print(f'removed {path.parent.relative_to(ROOT).as_posix()}/')
    if '--pages' in args:
        return 0
    done = drawn()
    due = [p.parent.name for p, html in built.items() if card_due(p, html, done)]
    if due:
        print(f'drawing {len(due)} share card(s): {", ".join(due)}')
        if draw_cards(due):
            print('day_card.js failed: the cards above are not drawn.', file=sys.stderr)
            return 1
    keys = {p.parent.name for p in built}
    now = {p.parent.name: CARD_MARK.search(html).group(1) for p, html in built.items()}
    record = {k: now[k] if k in due else v for k, v in done.items() if k in keys}
    record.update({k: now[k] for k in due})
    record = dict(sorted(record.items()))
    if record != done or not CARDS.exists():
        CARDS.write_text(json.dumps(record, indent=1) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
