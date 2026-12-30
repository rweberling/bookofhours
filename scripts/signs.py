#!/usr/bin/env python3
"""The signs in the margin: the marks on each day's and essay's page that
lead on to its relations (Ryan, 30 December 2026), after the signs Robert
Grosseteste drew beside his readings in the 13th century.

The signs (data/vocab.json, "signs": each an id, a label, a kind and the
strokes it is drawn with, on a 24-unit square) are places, where a subject
is found (a page has one at most), and threads, what runs through it. The
fourteen are provisional (Ryan, 30 December 2026). A subject's record
(species.json, phenomena.json) names the ones it carries, in "signs",
four at most; its day's and its essay's pages show them. Pressing one
opens a card with a related page, one at a time (signs.js, signs.css).

Here for the build scripts: aside() writes a page's signs
(build_days.py, build_lectio_pages.py), and pages_json() the list the
cards are drawn from, days/signs.json (build_days.py writes it).

Usage:
  python3 scripts/signs.py        # every sign and the pages that carry it
"""

import json
import sys
from functools import lru_cache
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from datafile import load  # noqa: E402
from weeks import essay_day, essay_week  # noqa: E402

PLACE = '<aside class="margin-signs" id="margin-signs" aria-label="Signs in the margin" hidden></aside>'
# Each stroke is laid down five times along a slant, as a broad pen would.
NIB = (-0.6, -0.3, 0, 0.3, 0.6)


@lru_cache(maxsize=None)
def vocabulary():
    return {s['id']: s for s in load('vocab')['signs']}


def drawing(sign):
    d = vocabulary()[sign]['strokes']
    return ('<svg viewBox="0 0 24 24" aria-hidden="true">'
            + ''.join(f'<path transform="translate({n} {round(-n * 0.7, 2)})" d="{d}"/>' for n in NIB) + '</svg>')


def aside(subject, address):
    """A page's signs, in place of PLACE in seasons.html; `address` is the
    page's own ("/days/12-30/"), as days/signs.json has it."""
    signs = [s for s in (subject or {}).get('signs') or [] if s in vocabulary()]
    if not signs:
        return PLACE
    buttons = ''.join(
        f'<button class="margin-sign" type="button" data-sign="{s}" aria-expanded="false" '
        f'title="{escape(vocabulary()[s]["label"])}" aria-label="{escape(vocabulary()[s]["label"])}: a related page">'
        f'{drawing(s)}</button>' for s in signs)
    return (f'<aside class="margin-signs" id="margin-signs" aria-label="Signs in the margin" data-page="{escape(address)}">'
            f'<div class="margin-signs-row">{buttons}</div></aside>')


def year_order(key):
    """The book's year begins on 21 December."""
    return (key < '12-21', key)


def related_pages(ctx):
    """Every page with signs, in the order of the book's year, from
    build_days.context()."""
    from build_days import date_words, latin_name
    found = []

    def add(key, address, subject, image, when, essay):
        if not subject or not subject.get('signs'):
            return
        page = {'url': address, 'name': subject.get('name') or '', 'latin': latin_name(subject) or '',
                'when': when, 'signs': subject['signs']}
        if page['latin'] == page['name']:
            page['latin'] = ''
        if essay:
            page['essay'] = True
        if image:
            page['image'] = image
        found.append((year_order(key), page))

    for d in ctx['days']:
        image = (ctx['images'].get(d['image']) or {}).get('file') or ''
        add(d['date'], f'/days/{d["date"]}/', ctx['subjects'].get(d['subject']),
            image if image.startswith('images/') else '', date_words(d['date']), False)
    for e in ctx['essays']:
        if e.get('page'):
            image = next((i['src'] for i in e.get('images') or []
                          if (i.get('src') or '').startswith('images/')), '')
            add(essay_day(e), f'/{e["page"]}', ctx['subjects'].get(e.get('subject')), image,
                f'Week {essay_week(e)}', True)
    return [page for _, page in sorted(found, key=lambda f: f[0])]


def pages_json(ctx):
    return ('[\n' + ',\n'.join(json.dumps(p, ensure_ascii=False) for p in related_pages(ctx)) + '\n]\n')


def main():
    from build_days import context
    ctx = context()
    pages = related_pages(ctx)
    for s in vocabulary().values():
        print(f'{s["label"]}: ' + ', '.join(p['name'] for p in pages if s['id'] in p['signs']))
    shown = {d['subject'] for d in ctx['days']} | {e.get('subject') for e in ctx['essays']}
    bare = [ctx['names'].get(s, s) for s in sorted(x for x in shown if x) if not ctx['subjects'][s].get('signs')]
    if bare:
        print('\nNo sign yet: ' + ', '.join(bare))


if __name__ == '__main__':
    main()
