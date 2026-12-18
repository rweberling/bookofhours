#!/usr/bin/env python3
"""images.xml: the book's open-rights pictures, one at a time, as an RSS
feed for Pinterest (and any feed reader that likes pictures).

Usage:
  python3 scripts/build_images_feed.py               build it for today (Boston's date)
  python3 scripts/build_images_feed.py --as-of 2026-12-10
  python3 scripts/build_images_feed.py --check       exit 1 if images.xml no longer matches
                                                     the data, for the day it was built for

Pinterest's "auto-publish from RSS" (a business account's settings, under
bulk-creating Pins) pins each new item to a chosen board: the item's
picture, its title and description, and its link back to the site
(Ryan, 4 December 2026). What it holds, all with open rights only (NoC-US
or a public-domain mark, as on Bluesky and Are.na):

  the days     each released card's image on its date (the day's date
               this year, or last year's if it hasn't come yet), from 14
               days before the feed's start; linked to /days/MM-DD/.
  the essays   the Lectio Terra figures, one a day from the start
               (data/syndication.json, "imagesFeed": "since"), oldest
               essay first, so the back catalogue arrives over a few
               months rather than all at once; linked to the essay's page.

Each pin's text (Ryan, 18 December 2026: Pinterest is searched, so the
title says what the picture is in the words people search for): the
image's `pin` record, `title` ("Bayberry: antique botanical engraving,
1820") and `about` (one line on what it shows), then a line on what waits
at the link, then the caption as its source. An image with no `pin` falls
back to its work and maker as the title and its caption alone. Pinterest
takes each item once, by its guid, so new text reaches only the pins still
to come; a day's image returns as a new pin each year.

The newest 60 items, newest first. The picture is the master file where
it is a JPEG or PNG (Pinterest is surest of those), else the largest web
copy. Like year.xml it depends on the date: the Syndicate workflow
rebuilds it each day, and --check (and scripts/build.py) compare it with
the data for the day written in it.
"""

import argparse
import sys
from datetime import date, datetime, time, timedelta
from email.utils import format_datetime
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from datafile import FEED_CREDIT, load  # noqa: E402
from syndicate import OPEN_RIGHTS, plain  # noqa: E402
from arena import block_title  # noqa: E402
from build_lectio_pages import posts  # noqa: E402

SITE = 'https://earthlyhours.com'
HOME = ZoneInfo('America/New_York')
OUT = ROOT / 'images.xml'
MARK = '<!-- Built by scripts/build_images_feed.py for '
KEEP = 60
DAYS_BEFORE = 14
TYPES = {'.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp'}


def today():
    return datetime.now(HOME).date()


def picture(image, files):
    """(path, type, bytes) of the file Pinterest should take."""
    master = image['file']
    ext = Path(master).suffix.lower()
    if ext in ('.jpg', '.jpeg', '.png') and (ROOT / master).exists():
        return master, TYPES[ext], (ROOT / master).stat().st_size
    copies = (files.get(master) or {}).get('copies', [])
    if copies:
        best = max(copies, key=lambda c: c['width'])
        return best['file'], TYPES[Path(best['file']).suffix.lower()], best['bytes']
    return None


def last_on_or_before(mmdd, day):
    m, d = map(int, mmdd.split('-'))
    if (m, d) == (2, 29):
        m, d = 2, 28
    this = date(day.year, m, d)
    return this if this <= day else date(day.year - 1, m, d)


def entries(as_of):
    config = load('syndication').get('imagesFeed') or {}
    since = date.fromisoformat(config.get('since', as_of.isoformat()))
    images = {i['id']: i for i in load('images')}
    subjects = {r['id']: r.get('name') for r in load('species') + load('phenomena')}

    def shareable(image):
        return (image and not image.get('draft') and image.get('media') != 'video'
                and (image.get('rights') or '').startswith(OPEN_RIGHTS))
    out = []
    for card in load('days'):
        image = images.get(card.get('image'))
        if card.get('draft') or not shareable(image) or not (ROOT / 'days' / card['date'] / 'index.html').exists():
            continue
        when = last_on_or_before(card['date'], as_of)
        if when < since - timedelta(days=DAYS_BEFORE):
            continue
        name = subjects.get(card['subject']) or card['subject']
        out.append((when, image, f'{SITE}/days/{card["date"]}/',
                    f'{when:%B} {when.day} in The Earthly Book of Hours: {name}.',
                    f'{when:%B} {when.day} in The Earthly Book of Hours, a day-by-day year of nature, '
                    'art and words: see the full image and the reading that goes with it.'))
    figures = []
    for _, post in posts(load('lectio-data')):
        if not (post.get('page') and post.get('published')):
            continue
        mine = sorted((i for i in images.values() if (i.get('lectio') or {}).get('post') == post['id']
                       and i.get('shownIn') == 'seasons' and shareable(i)),
                      key=lambda i: i['lectio'].get('place', 0))
        figures += [(post['published'], n, i, post) for n, i in enumerate(mine)]
    figures.sort(key=lambda f: (f[0], f[1]))
    for k, (_, _, image, post) in enumerate(figures):
        when = since + timedelta(days=k)
        if when > as_of:
            break
        name = subjects.get(post.get('subject')) or ''
        out.append((when, image, f'{SITE}/{post["page"]}',
                    f'From Lectio Terra, “{post["title"]}”, in The Earthly Book of Hours.',
                    (f'From “Lectio Terra: {name}”' if name else 'From a Lectio Terra essay')
                    + ' in The Earthly Book of Hours: see it with the essay’s readings and notes.'))
    out.sort(key=lambda e: (e[0], e[1]['id']), reverse=True)
    return out[:KEEP]


def build(as_of):
    files = load('image-files')['files']
    items = []
    for when, image, link, where, invite in entries(as_of):
        pic = picture(image, files)
        if not pic:
            continue
        path, mime, size = pic
        url = f'{SITE}/{path}'
        caption = plain(image.get('caption'))
        pin = image.get('pin') or {}
        if pin.get('about'):
            description = '\n\n'.join(x for x in (pin['about'], invite, caption) if x)
        else:
            description = (caption + '\n\n' + where) if caption else where
        if len(description) > 500:
            description = description[:497].rsplit(' ', 1)[0] + '…'
        title = pin.get('title') or block_title(image)
        if len(title) > 100:
            title = title[:99].rsplit(' ', 1)[0] + '…'
        items.append(
            '  <item>\n'
            f'    <title>{escape(title)}</title>\n'
            f'    <link>{escape(link)}</link>\n'
            f'    <guid isPermaLink="false">{SITE}/id/{image["id"]}/#{when.year}</guid>\n'
            f'    <pubDate>{format_datetime(datetime.combine(when, time(9), HOME))}</pubDate>\n'
            f'    <description>{escape(description)}</description>\n'
            f'    <enclosure url="{escape(url)}" length="{size}" type="{mime}"/>\n'
            f'    <media:content url="{escape(url)}" medium="image" type="{mime}"/>\n'
            '  </item>\n')
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            f'{MARK}{as_of.isoformat()} from data/; edit that, not this. -->\n'
            '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" '
            'xmlns:media="http://search.yahoo.com/mrss/">\n'
            '<channel>\n'
            '  <title>Images — The Earthly Book of Hours</title>\n'
            f'  <link>{SITE}/</link>\n'
            f'  <atom:link href="{SITE}/images.xml" rel="self" type="application/rss+xml"/>\n'
            '  <description>Public-domain pictures from The Earthly Book of Hours, a day-by-day year of '
            'art, literature and ecology: the image of each day, and the figures of the Lectio Terra '
            'essays, each linked to its page.</description>\n'
            '  <language>en</language>\n'
            f'  <copyright>{escape(FEED_CREDIT)}</copyright>\n'
            f'  <lastBuildDate>{format_datetime(datetime.combine(as_of, time(0), HOME))}</lastBuildDate>\n'
            + ''.join(items) +
            '</channel>\n</rss>\n')


def built_for():
    if not OUT.exists():
        return None
    head = OUT.read_text(encoding='utf-8')[:400]
    i = head.find(MARK)
    return date.fromisoformat(head[i + len(MARK):i + len(MARK) + 10]) if i >= 0 else None


def stale():
    day = built_for()
    if day is None or OUT.read_text(encoding='utf-8') != build(day):
        return ['images.xml']
    return []


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--as-of', type=date.fromisoformat)
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    if args.check:
        due = stale()
        print('images.xml is out of date' if due else 'images.xml is up to date')
        return 1 if due else 0
    text = build(args.as_of or today())
    if not OUT.exists() or OUT.read_text(encoding='utf-8') != text:
        OUT.write_text(text, encoding='utf-8')
        print('images.xml written')
    return 0


if __name__ == '__main__':
    sys.exit(main())
