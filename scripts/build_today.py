#!/usr/bin/env python3
"""today/: the book's day at a fixed address, for widgets and other machines.

Usage:
  python3 scripts/build_today.py                    build it for today (Boston's date)
  python3 scripts/build_today.py --as-of 2026-12-17 build it for another day
  python3 scripts/build_today.py --check            exit 1 if today/ no longer matches
                                                    the data, for the day it was built for

Two files, whose addresses never change:

  today/today.json  what the day holds, as the Seasons page shows it:
                    "kind" is "card" (a released daily card), "essay" (an
                    essay's own day), "ahead" (a coming essay's day, not
                    yet published) or "none" (no card yet); then the
                    date, week, title, description, the subject with its
                    second name, the words and the image (who made them),
                    the page's address ("url"), "picture" (the day's own
                    image, or the essay's first figure, as its 800 px web
                    copy, with its alt text and size: for a widget, which
                    can't read the card's small print) and "card", the
                    day's share card.
  today/card.jpg    the day's picture: a card day's own share card (a copy
                    of days/MM-DD/card.jpg), or an essay's first figure.
                    On a day with no picture of its own it stays the
                    latest day's that has one, within the last fortnight,
                    and today.json's "card.for" names that day, so the
                    address always loads.

And the home page, index.html (since 21 December 2026, Ryan: Today is the
way in; the Hours moved to hours/): the day's own page as readers see it
(its card and week, or its essay, or a coming essay's placeholder; with
none, the latest day's), with the site's own head (partials/home-head.html:
its description, the emblem's link-preview card, the citation tags) and
the project's sentence above it. A small script at the top forwards the
Hours' old addresses (/?r=…&i=…, /?block=…, /#wander) to /hours/, and a
reader whose own date differs from Boston's to their day
(seasons.html?day=MM-DD, which goes on to its page).

The title, description and alt text are the ones the day's own page (or
the essay's) gives its link preview, read from that page, so this runs
after build_days.py and build_lectio_pages.py. Like year.xml, it is built
for a date, written in today.json ("builtFor"), so --check (and
scripts/build.py) compare it with the data for that date, and the
Syndicate workflow moves it on each day.
"""

import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta
from html import unescape
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from datafile import CREDIT, SUPPORT_URL, creator_names, load  # noqa: E402
from build_days import range_words, reading_author, week_keys  # noqa: E402
from build_lectio_pages import posts  # noqa: E402
from build_year_feed import first_showing  # noqa: E402
from weeks import coming_week, essay_day, essay_week, season_of_week, week_days  # noqa: E402

SITE = 'https://earthlyhours.com'
HOME = ZoneInfo('America/New_York')
OUT = ROOT / 'today'
JSON = OUT / 'today.json'
CARD = OUT / 'card.jpg'
LOOK_BACK = 14          # days a picture may stand in for a day without one


def today():
    return datetime.now(HOME).date()


def meta(page, prop):
    """A link-preview tag's content from a built page (og:title and the like)."""
    m = re.search(rf'<meta (?:property|name)="{re.escape(prop)}" content="([^"]*)"', page)
    return unescape(m.group(1)) if m else ''


def web_picture(book, file, alt):
    """{url, alt, width, height} of an image's 800 px web copy, or None."""
    info = book.files.get(file) or {}
    copy = next((c for c in info.get('copies', []) if c['file'].endswith('-800.webp')), None)
    if not copy:
        return None
    return {'url': f'{SITE}/{copy["file"]}', 'alt': alt or None,
            'width': copy['width'], 'height': copy['height']}


def second_name(subject):
    return subject.get('scientific') or subject.get('latin') or ''


class Book:
    def __init__(self):
        self.days = {d['date']: d for d in load('days') if not d.get('draft')}
        self.essays = [e for _, e in posts(load('lectio-data')) if e.get('page') and e.get('published')]
        self.subjects = {s['id']: s for s in load('species') + load('phenomena')}
        self.readings = {r['id']: r for r in load('readings')}
        self.images = {i['id']: i for i in load('images')}
        self.files = load('image-files')['files']
        self.ahead = {e['date'][5:]: e.get('subject') or ''
                      for e in json.loads((ROOT / 'data' / 'syndication.json').read_text())
                      .get('calendar', {}).get('essaysAhead', [])}

    def essay_on(self, day):
        key = day.strftime('%m-%d')
        found = [e for e in self.essays if essay_day(e) == key and day >= first_showing(e)]
        return max(found, key=lambda e: e['published']) if found else None

    def picture(self, day):
        """(source file, alt text, page) for the day's own picture, or None."""
        key = day.strftime('%m-%d')
        if key in self.days and (ROOT / 'days' / key / 'card.jpg').exists():
            page = (ROOT / 'days' / key / 'index.html').read_text(encoding='utf-8')
            return ROOT / 'days' / key / 'card.jpg', meta(page, 'og:image:alt'), f'{SITE}/days/{key}/'
        essay = self.essay_on(day)
        if essay:
            page = (ROOT / essay['page'] / 'index.html').read_text(encoding='utf-8')
            src = meta(page, 'og:image').split('?')[0]
            if src.startswith(SITE + '/') and (ROOT / src[len(SITE) + 1:]).exists():
                return ROOT / src[len(SITE) + 1:], meta(page, 'og:image:alt'), f'{SITE}/{essay["page"]}'
        return None


def essay_picture(book, essay):
    """The essay's first figure (its record, by the post's body)."""
    for item in essay.get('body') or []:
        image = book.images.get(item.get('image')) if isinstance(item, dict) else None
        if image and not image.get('media'):
            return web_picture(book, image.get('file'), image.get('alt'))
    return None


def build(as_of, book=None):
    """(today.json's text, card.jpg's source file) for the day."""
    book = book or Book()
    key = as_of.strftime('%m-%d')
    keys, number, season = week_keys(key)
    out = {'builtFor': as_of.isoformat(), 'date': key,
           'week': number, 'weekDates': range_words(keys) if number else None, 'season': season}
    card, essay = book.days.get(key), book.essay_on(as_of)
    if not card and (essay or key in book.ahead):
        # An essay's day is given the week the essay opens, as its page is.
        number = essay_week(essay) if essay else coming_week(key)
        out.update(week=number, weekDates=range_words([f'{m:02d}-{d:02d}' for m, d in week_days(number)]),
                   season=season_of_week(number))
    if card:
        subject = book.subjects.get(card['subject'], {})
        reading = book.readings.get(card.get('reading'), {})
        image = book.images.get(card.get('image'))
        page = (ROOT / 'days' / key / 'index.html').read_text(encoding='utf-8')
        out.update(kind='card', title=meta(page, 'og:title'), description=meta(page, 'og:description'),
                   subject={'id': subject.get('id'), 'name': subject.get('name'),
                            'secondName': second_name(subject) or None},
                   words=reading_author(reading) or None,
                   image=(creator_names(image) or None) if image else None,
                   url=f'{SITE}/days/{key}/',
                   picture=web_picture(book, image.get('file'), image.get('alt')) if image else None)
    elif essay:
        subject = book.subjects.get(essay.get('subject'), {})
        page = (ROOT / essay['page'] / 'index.html').read_text(encoding='utf-8')
        out.update(kind='essay', title=meta(page, 'og:title'), description=meta(page, 'og:description'),
                   subject={'id': subject.get('id'), 'name': subject.get('name'),
                            'secondName': second_name(subject) or None} if subject else None,
                   words=', '.join(essay.get('readings') or []) or None, image=None,
                   url=f'{SITE}/{essay["page"]}',
                   picture=essay_picture(book, essay))
    elif key in book.ahead:
        name = book.ahead[key]
        out.update(kind='ahead', title=f'Lectio Terra: {name}' if name else 'This week’s essay',
                   description=('This week’s essay' + (f', on {name},' if name else '')
                                + ' comes out today, and will be on its page once it is published.'),
                   subject=None, words=None, image=None, url=f'{SITE}/days/{key}/', picture=None)
    else:
        out.update(kind='none', title=None, description=None, subject=None, words=None, image=None,
                   url=f'{SITE}/seasons.html', picture=None)
    source = None
    for back in range(LOOK_BACK + 1):
        found = book.picture(as_of - timedelta(days=back))
        if found:
            source, alt, page_url = found
            out['card'] = {'url': f'{SITE}/today/card.jpg',
                           'for': (as_of - timedelta(days=back)).strftime('%m-%d'),
                           'alt': alt, 'page': page_url}
            break
    else:
        out['card'] = None
    out['credit'] = {'text': CREDIT, 'support': SUPPORT_URL}
    return json.dumps(out, ensure_ascii=False, indent=2) + '\n', source


HOME_PAGE = ROOT / 'index.html'
HOME_HEAD = ROOT / 'partials' / 'home-head.html'
SENTENCE = ('The Earthly Book of Hours is a year of nature, art, and literature, one day at a time: '
            'a new species or natural phenomenon for each day, accompanied by a historical image and '
            'a literary or scientific reading, and a weekly in-depth essay.')
# What the day's own page says about itself in its head, which the home
# page says about the site instead.
OWN_HEAD = re.compile(
    r'<meta name="(?:description|robots|application-name|author|citation_[a-z_]+|DC\.type)" content="[^"]*">\n?'
    r'|<meta (?:property|name)="(?:og|twitter):[^"]+" content="[^"]*">\n?'
    r'|<link rel="(?:canonical|site\.standard\.document)" href="[^"]*">\n?'
    r'|<title>[^<]*</title>\n?'
    r'|<script type="application/ld\+json">.*?</script>\n?', re.S)
FORWARD = """<script>
/* The home page (scripts/build_today.py). The Hours' old addresses go on
   to the Hours; a reader whose date isn't Boston's goes on to their own day. */
(function () {
  var q = new URLSearchParams(location.search), h = location.hash;
  if (q.has('r') || q.has('i') || q.has('block') || h === '#wander') {
    location.replace('/hours/' + location.search + h);
    return;
  }
  var d = new Date();
  var key = String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  if (key !== '%s') location.replace('/seasons.html?day=' + key + (q.has('preview') ? '&preview' : '') + h);
})();
</script>
"""


def home_source(as_of, book):
    """(the built page the home page is made from, its own path) for the day."""
    key = as_of.strftime('%m-%d')
    essay = book.essay_on(as_of)
    if key not in book.days and essay:
        return ROOT / essay['page'] / 'index.html', '/' + essay['page']
    for back in range(0, 60):
        k = (as_of - timedelta(days=back)).strftime('%m-%d')
        page = ROOT / 'days' / k / 'index.html'
        if page.exists() and 'http-equiv="refresh"' not in page.read_text(encoding='utf-8')[:3000]:
            return page, f'/days/{k}/'
    return ROOT / 'seasons.html', '/seasons.html'


def home(as_of, book=None):
    """index.html for the day."""
    book = book or Book()
    source, path = home_source(as_of, book)
    t = source.read_text(encoding='utf-8')
    t = re.sub(r'<!-- Built by [^>]*-->\n', '', t, count=1)
    t = t.replace('<head>\n', '<head>\n<!-- Built by scripts/build_today.py from today\'s page, '
                  + path + ', and partials/home-head.html; edit those, not this. -->\n', 1)
    if '<base href="/">' not in t:
        t = t.replace('<head>\n', '<head>\n<base href="/">\n', 1)
    t = OWN_HEAD.sub('', t)
    t = t.replace('</head>', HOME_HEAD.read_text(encoding='utf-8')
                  + FORWARD % as_of.strftime('%m-%d') + '</head>', 1)
    t = re.sub(r'<body([^>]*)>', lambda m: f'<body{m.group(1)} data-home="{path}">', t, count=1)
    t = t.replace('<p class="publication-name">The Earthly Book of Hours</p>',
                  '<p class="publication-name">The Earthly Book of Hours</p>\n'
                  f'  <p class="home-sentence">{SENTENCE}</p>', 1)
    return t


def card_bytes(source):
    """card.jpg from its source: a day's card as it is; an essay's figure
    (a web copy) as a JPEG, 1200 px wide at most."""
    if source.suffix.lower() in ('.jpg', '.jpeg'):
        return source.read_bytes()
    from PIL import Image
    with Image.open(source) as im:
        im = im.convert('RGB')
        if im.width > 1200:
            im = im.resize((1200, round(im.height * 1200 / im.width)), Image.LANCZOS)
        buf = BytesIO()
        im.save(buf, 'JPEG', quality=85, optimize=True)
        return buf.getvalue()


def built_for():
    try:
        return date.fromisoformat(json.loads(JSON.read_text())['builtFor'])
    except (OSError, ValueError, KeyError):
        return None


def stale():
    """The files of today/ that don't match the data for the day they were built for."""
    day = built_for()
    if day is None:
        return ['today/today.json', 'today/card.jpg']
    text, source = build(day)
    due = [] if JSON.read_text(encoding='utf-8') == text else ['today/today.json']
    want = card_bytes(source) if source else None
    have = CARD.read_bytes() if CARD.exists() else None
    if want is not None and want != have:
        due.append('today/card.jpg')
    if not HOME_PAGE.exists() or HOME_PAGE.read_text(encoding='utf-8') != home(day):
        due.append('index.html')
    return due


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--as-of', type=date.fromisoformat)
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    if args.check:
        due = stale()
        print('today/ is out of date: ' + ', '.join(due) if due else 'today/ and index.html are up to date')
        return 1 if due else 0
    text, source = build(args.as_of or today())
    OUT.mkdir(exist_ok=True)
    if not JSON.exists() or JSON.read_text(encoding='utf-8') != text:
        JSON.write_text(text, encoding='utf-8')
        print('today/today.json written')
    if source:
        data = card_bytes(source)
        if not CARD.exists() or CARD.read_bytes() != data:
            CARD.write_bytes(data)
            print('today/card.jpg written')
    page = home(args.as_of or today())
    if not HOME_PAGE.exists() or HOME_PAGE.read_text(encoding='utf-8') != page:
        HOME_PAGE.write_text(page, encoding='utf-8')
        print('index.html written')
    return 0


if __name__ == '__main__':
    sys.exit(main())
