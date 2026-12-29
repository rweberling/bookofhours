#!/usr/bin/env python3
"""The calendar: the book's year as a subscribable .ics, served by Pages.

Usage:
  python3 scripts/build_calendar.py                write the site's copy (its path: syndication.json, calendar.file)
  python3 scripts/build_calendar.py --path         print that path
  python3 scripts/build_calendar.py --out FILE     write the calendar to FILE instead
  python3 scripts/build_calendar.py --show         print the events as plain text
  python3 scripts/build_calendar.py --date YYYY-MM-DD   as it would be built on that date (with --show or --out)

Every day of the book's year is an all-day event that repeats each year:

  a card     (data/days.json) on its date: the subject; in the notes its
             second name (scientific or Latin), the reading's opening
             (open rights only, about 200 characters), who and when for
             the words and the image, and the day's page,
             days/MM-DD/ (Ryan, 28 November 2026: a pointer to
             the page, not the whole card).
  an essay   a Lectio Terra post on the day it was first published, then
             every year on the same day; or, where another day was pinned
             (weeks.essay_day; the Seasons page keeps the same rule), on
             that day every year from its first (Ryan, 22 December 2026):
             its subject's second name, the opening of its headnote, its
             readers, and its page.
  the year's eve, 20 December, outside the weeks, unless a card stands
             on that day (the Solstice Eve card, from 2026).
  an essay ahead  a placeholder on each coming essay's Sunday, from the
             list the weekly run copies off the review desk
             (syndication.json, calendar.essaysAhead: date and subject):
             "Lectio Terra: <subject>", or "this week's essay" with no
             subject yet, not repeating (Ryan, 1 December 2026: so a
             subscriber's week has no hole on its Sunday). It drops out by
             itself once a post is published for that week, and the real
             essay takes its place.

A card starts on its first date on or after the calendar's "start"
(data/syndication.json, "calendar"), so the first cards are in late
November 2026. Calendars are for looking ahead, so each released card is
shown from "daysAhead" days before its first date, in Boston (14; Ryan, 27
December 2026: a steady two weeks, however early the cards are built).
A card already in the file stays in it, so nothing vanishes from a
subscriber's calendar. It has no images (calendar apps don't show them).

The file is part of the site, at an unlisted address (data/syndication.json,
"calendar"/"file"; Ryan, 28 November 2026): only buyers get the link, with
their DFOS purchase, and no page, feed or sitemap names it. It isn't secret
(the repository is public), an honor system: the cards and essays are free
on the site anyway. .github/workflows/calendar.yml rebuilds and commits it
when the data changes, and each morning, to let in the next day; GitHub
Pages serves it. The output is the same for the same data, date and file,
so an unchanged calendar makes no commit. Don't move it:
every subscriber's link would break.
"""

import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from datafile import creator_names, load  # noqa: E402
from syndicate import OPEN_RIGHTS, plain  # noqa: E402
from build_lectio_pages import posts, readers, subject_name, subjects, summary  # noqa: E402
from weeks import coming_week, essay_day, essay_week  # noqa: E402

SITE = 'https://earthlyhours.com'
NAME = 'The Earthly Book of Hours'
HOME = ZoneInfo('America/New_York')
STAMP = '20261112T000000Z'     # DTSTAMP: fixed, so the same data gives the same file
YEARS_EVE = (
    "The year's eve: the eighth and last day of Week 52 in "
    "The Earthly Book of Hours, before the year turns at the winter solstice."
)


def ics_text(s):
    return (s.replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,')
            .replace('\r\n', '\n').replace('\n', '\\n'))


def fold(line):
    """Lines of at most 75 octets, continued with a space (RFC 5545)."""
    out, cur = [], b''
    for ch in line:
        b = ch.encode('utf-8')
        if len(cur) + len(b) > (75 if not out else 74):
            out.append(cur)
            cur = b''
        cur += b
    out.append(cur)
    return '\r\n '.join(part.decode('utf-8') for part in out)


# Every link back to the site carries ?utm_source=calendar, so analytics
# can count, as one total, the visits that come from a subscriber tapping
# a day in their calendar (Ryan, 22 December 2026: the trend, never who).
CALENDAR_TAG = 'utm_source=calendar'


def tagged(text):
    return re.sub(re.escape(SITE) + r'/[^\s]*',
                  lambda m: m.group(0) + ('&' if '?' in m.group(0) else '?') + CALENDAR_TAG, text)


def event(uid, start, summary_text, description, url, repeat=True):
    description, url = tagged(description), tagged(url)
    lines = [
        'BEGIN:VEVENT',
        f'UID:{uid}@earthlyhours.com',
        f'DTSTAMP:{STAMP}',
        f'DTSTART;VALUE=DATE:{start:%Y%m%d}',
        *(['RRULE:FREQ=YEARLY'] if repeat else []),
        f'SUMMARY:{ics_text(summary_text)}',
        f'DESCRIPTION:{ics_text(description)}',
        f'URL:{url}',
        'TRANSP:TRANSPARENT',
        'END:VEVENT',
    ]
    return lines


def month_day(mmdd):
    return tuple(map(int, mmdd.split('-')))


def first_on_or_after(mmdd, start):
    m, d = map(int, mmdd.split('-'))
    candidate = date(start.year, m, d)
    return candidate if candidate >= start else date(start.year + 1, m, d)


def snippet(text, limit=200):
    """A reading's opening, cut on a word: the event is a pointer to the
    day's page, not the day itself (Ryan, 28 November 2026)."""
    words = ' '.join(plain(text).split())
    if len(words) <= limit:
        return words
    return words[:limit].rsplit(' ', 1)[0].rstrip(',;:—.') + '…'


def year_of(value):
    """The year as a reader writes it: 1700, but 170 for 0170 and c. 55 BCE
    for -0054~ (EDTF counts 1 BCE as year 0)."""
    m = re.match(r'(-?)(\d{4})', value or '')
    if not m:
        m = re.search(r'\d{4}', value or '')
        return m.group(0) if m else ''
    year = int(m.group(2))
    if not m.group(1) and year >= 1000:
        return m.group(2)
    text = f'{year + 1} BCE' if m.group(1) else str(year)
    return ('c. ' if (value or '').rstrip().endswith(('~', '%')) else '') + text


def second_name(subject):
    return subject.get('scientific') or subject.get('latin') or ''


def card_notes(card, reading, image, subject):
    """The subject's second name; the reading's opening (open rights
    only); who and when, words and image; the link."""
    parts = []
    latin = second_name(subject)
    if latin:
        parts.append(latin)
    citation = reading.get('citation') or {}
    edition = citation.get('edition') or {}
    if (edition.get('rights') or '').startswith(OPEN_RIGHTS) and reading.get('text'):
        parts.append(f'“{snippet(reading["text"])}”')
    author = ' and '.join(c['name'] for c in edition.get('contributors', []) if c.get('role') == 'author')
    if not author:  # no contributors recorded yet: the citation opens on the author
        author = plain(citation.get('display')).split(',')[0].strip()
    words = ', '.join(x for x in (author, year_of(citation.get('written') or edition.get('issued'))) if x)
    maker = ', '.join(x for x in (creator_names(image), year_of(image.get('date'))) if x)
    credits = ' · '.join(x for x in (f'Words: {words}' if words else '', f'Image: {maker}' if maker else '') if x)
    if credits:
        parts.append(credits)
    parts.append(f'Read the day: {SITE}/days/{card["date"]}/')
    return '\n\n'.join(parts)


def essay_notes(entry, subject=None):
    url = f'{SITE}/{entry["page"]}'
    parts = []
    latin = second_name(subject or {})
    if latin:
        parts.append(latin)
    parts.append(summary(entry, 200))
    who = ', '.join(readers(entry))
    if who:
        parts.append(f'With {who}.')
    parts.append(f'Read the essay: {url}')
    return '\n\n'.join(parts)


def already_shown(config):
    """The cards in the served file, which subscribers can already see."""
    served = HERE.parent / config['file']
    if not served.exists():
        return set()
    return set(re.findall(r'^UID:(dy-\d+)@', served.read_text(encoding='utf-8'), re.M))


def events(config, today):
    last = today + timedelta(days=config['daysAhead'])
    shown = already_shown(config)
    start = date.fromisoformat(config.get('start', '2026-11-26'))
    by_subject = subjects()
    names = {r['id']: r for r in load('species') + load('phenomena')}
    readings = {r['id']: r for r in load('readings')}
    images = {i['id']: i for i in load('images')}
    out = []
    for card in sorted(load('days'), key=lambda d: d['date']):
        if card.get('draft') or card['date'] == '02-29':
            continue
        first = first_on_or_after(card['date'], start)
        if first > last and card['id'] not in shown:
            continue  # released early: it comes in daysAhead days before
        subject = names.get(card['subject']) or {}
        out.append((card['date'], event(
            card['id'], first,
            subject.get('name') or card['subject'],
            card_notes(card, readings.get(card['reading']) or {}, images.get(card['image']) or {}, subject),
            f'{SITE}/days/{card["date"]}/')))
    for _, entry in posts(load('lectio-data')):
        if not (entry.get('page') and entry.get('published')):
            continue
        name = subject_name(entry, by_subject.get(entry.get('subject')))
        first = date.fromisoformat(entry['published'])
        title, notes, url = f'Lectio Terra: {name}', essay_notes(entry, names.get(entry.get('subject'))), f'{SITE}/{entry["page"]}'
        again = essay_day(entry)
        if again != entry['published'][5:]:
            # Pinned to another day (an essay out a day or two late, kept
            # on the day it was meant for): there from its first year on,
            # on the pinned date nearest its publication (Ryan, 22
            # December 2026: Snowy Owl on the 21st, not the 22nd).
            month, day = map(int, again.split('-'))
            pinned = min((date(first.year + d, month, day) for d in (-1, 0, 1)),
                         key=lambda x: abs((x - first).days))
            out.append((again, event(entry['id'], pinned, title, notes, url)))
            continue
        # Its first showing, on its publication day, then every year
        # from the next on the same day.
        out.append((entry['published'][5:], event(f'{entry["id"]}-first', first, title, notes, url,
                                                  repeat=False)))
        out.append((again, event(entry['id'], date(first.year + 1, month_day(again)[0], month_day(again)[1]),
                                 title, notes, url)))
    published = [(date.fromisoformat(e['published']), essay_week(e)) for _, e in posts(load('lectio-data'))
                 if e.get('page') and e.get('published')]
    for ahead in config.get('essaysAhead', []):
        day = date.fromisoformat(ahead['date'])
        week = coming_week(f'{day:%m-%d}')
        if any(abs((p - day).days) <= 6 and w == week for p, w in published):
            continue  # the essay is out: its own event stands for this one
        name = ahead.get('subject') or ''
        title = f'Lectio Terra: {name}' if name else "Lectio Terra: this week's essay"
        notes = (f"This week's Lectio Terra essay{': ' + name if name else ''}. It comes out on this day "
                 'and takes this place in the calendar once it is published.\n\n'
                 f'Its day: {SITE}/days/{day:%m-%d}/')
        out.append((f'{day:%m-%d}', event(f'essay-ahead-{day:%Y%m%d}', day, title, notes,
                                          f'{SITE}/days/{day:%m-%d}/', repeat=False)))
    if not any(d == '12-20' for d, _ in out):  # a card on the eve stands in for it
        out.append(('12-20', event('years-eve', first_on_or_after('12-20', start),
                                   "The Year's Eve", YEARS_EVE, f'{SITE}/seasons.html?day=12-20')))
    out.sort(key=lambda e: (e[0], e[1][1]))
    return [e for _, e in out]


def build(config, today):
    lines = [
        'BEGIN:VCALENDAR',
        'VERSION:2.0',
        'PRODID:-//Otherwise Editions//The Earthly Book of Hours//EN',
        'CALSCALE:GREGORIAN',
        'METHOD:PUBLISH',
        f'X-WR-CALNAME:{ics_text(NAME)}',
        'X-WR-CALDESC:' + ics_text(config.get('description', '')),
        'X-WR-TIMEZONE:America/New_York',
        'REFRESH-INTERVAL;VALUE=DURATION:P1D',
        'X-PUBLISHED-TTL:P1D',
    ]
    for e in events(config, today):
        lines += e
    lines.append('END:VCALENDAR')
    return '\r\n'.join(fold(line) for line in lines) + '\r\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out')
    ap.add_argument('--path', action='store_true')
    ap.add_argument('--show', action='store_true')
    ap.add_argument('--date', type=date.fromisoformat, default=datetime.now(HOME).date())
    args = ap.parse_args()
    config = load('syndication').get('calendar') or {}
    if args.path:
        print(config['file'])
        return
    text = build(config, args.date)
    if not args.show:
        out = Path(args.out) if args.out else HERE.parent / config['file']
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding='utf-8', newline='')
        args.out = out.relative_to(HERE.parent) if not args.out else args.out
        print(f'{args.out}: {text.count("BEGIN:VEVENT")} events')
    else:
        unfolded = text.replace('\r\n ', '')
        for block in re.findall(r'BEGIN:VEVENT\r\n(.*?)END:VEVENT', unfolded, re.S):
            f = dict(line.split(':', 1) for line in block.split('\r\n') if ':' in line)
            start = next(v for k, v in f.items() if k.startswith('DTSTART'))
            desc = f['DESCRIPTION'].replace('\\n', '\n').replace('\\,', ',').replace('\\;', ';')
            print(f'== {start}  {f["SUMMARY"]}\n{desc}\n')


if __name__ == '__main__':
    main()
