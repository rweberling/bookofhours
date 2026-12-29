#!/usr/bin/env python3
"""The Current Season: a page for each season, seasons/<season>/, and
seasons/ itself, which goes on to the season it is now.

Usage:
  python3 scripts/build_seasons.py

Each season's page is set out as a calendar page in a book of hours
(Ryan, 22 December 2026, from the site audit): the season's name, its
turning points, then its thirteen weeks, each opening with its essay in
red, published or coming, and then a line for every day: the date and the
day's subject with its second name (a link to the day's page). An essay
kept on the eve of its week (a Sunday; scripts/weeks.py) stands at the head
of the week it opens, not the foot of the one before, and the week's dates
here run from it; one that came out later in its week, as most of the first
cycle's did, still stands first, its date in words (Ryan, 29 December
2026). The months are named in red where
they turn; days not yet written left as an empty line, so the page shows
how far the year is written. Today is marked in the browser (a gold star
and a faint band), since the page itself doesn't change from day to day.

It is not Wander the Seasons (the dial and all four seasons' essays as
cards, for browsing): it is where the year stands, one season, every day.

Built from seasons-incipit.html (its frame, menu and type), with
<base href="/"> and root-absolute links, as the day pages are. The
weeks and their seasons are scripts/weeks.py's; the days, essays and
coming essays are build_days.py's. scripts/build.py runs this.
"""

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from build_days import context, esc, range_words  # noqa: E402
from build_lectio_pages import replace_once, rootify, subject_name  # noqa: E402
from weeks import MONTHS, before_week, coming_week, essay_day, essay_week, season_of_week, week_days  # noqa: E402

SITE = 'https://earthlyhours.com'
TEMPLATE = ROOT / 'seasons-incipit.html'
OUT = ROOT / 'seasons'
ORDER = ['winter', 'spring', 'summer', 'autumn']
LABEL = {k: k.capitalize() for k in ORDER}

# The turning points, by their usual dates in Boston (the sun moves them a
# day either way over the years; the winter solstice keeps December 21
# through at least 2035). Each season names its own and the next; each is
# noted on its day, on whichever season's page that falls (the spring
# equinox closes winter's last week, two days before Week 14).
TURNINGS = {
    'winter': [('12-21', 'Solstice', 'The winter solstice'), ('02-03', 'Cross-quarter', 'Cross-quarter day, midway to the equinox'),
               ('03-20', 'Equinox', None)],
    'spring': [('03-20', 'Equinox', 'The spring equinox'), ('05-05', 'Cross-quarter', 'Cross-quarter day, midway to the solstice'),
               ('06-21', 'Solstice', None)],
    'summer': [('06-21', 'Solstice', 'The summer solstice'), ('08-07', 'Cross-quarter', 'Cross-quarter day, midway to the equinox'),
               ('09-22', 'Equinox', None)],
    'autumn': [('09-22', 'Equinox', 'The autumn equinox'), ('11-07', 'Cross-quarter', 'Cross-quarter day, midway to the solstice'),
               ('12-21', 'Solstice', None)],
}


def weeks_of(season):
    """The season's thirteen weeks."""
    return [n for n in range(1, 53) if season_of_week(n) == season]


def key(m, d):
    return f'{m:02d}-{d:02d}'


def words(k):
    m, d = (int(x) for x in k.split('-'))
    return f'{MONTHS[m - 1]} {d}'


def essay_weeks(ctx):
    """The week each essay heads, by its day, published or coming."""
    weeks = {k: coming_week(k) for k in (ctx['ahead'] or {}) if k not in ctx['by_date']}
    for e in ctx['essays']:
        if essay_day(e) not in ctx['by_date']:
            weeks[essay_day(e)] = essay_week(e)
    return weeks


def lines_of(week, heads):
    """A week's lines: its essays' days, its other days, and the dates it
    is headed with, which open on its essay's day when that is the eve."""
    own = [key(m, d) for m, d in week_days(week)]
    first = [k for k, w in heads.items() if w == week]
    days = [k for k in own if k not in heads]
    eve = [k for k in first if k not in own and before_week(k, week)]
    given = [k for k in own if heads.get(k, week) != week and before_week(k, heads[k])]
    return first, days, eve + [k for k in own if k not in given]


def day_line(k, ctx, essays, notes, late=False):
    """One line; `late`, an essay standing before earlier days of its week,
    so its date is given in words and not in the column of dates."""
    card = ctx['by_date'].get(k)
    essay = essays.get(k)
    ahead = (ctx['ahead'] or {})
    note = f'<span class="kal-turn">{esc(notes[k])}</span>' if k in notes else ''
    when = f', {words(k)}'.replace(f' {int(k[3:])}', f'&nbsp;{int(k[3:])}') if late else ''
    if card:
        s = ctx['subjects'].get(card['subject']) or {}
        second = s.get('scientific') or s.get('latin') or ''
        what = (f'<a href="/days/{k}/">{esc(s.get("name", ""))}</a>'
                + (f'<em class="kal-latin">{esc(second)}</em>' if second else ''))
        cls = 'kal-day'
    elif essay:
        name = subject_name(essay, ctx['subjects'].get(essay.get('subject')))
        what = f'<a href="/{essay["page"]}">{esc(name)}</a><span class="kal-kind">the week’s essay{when}</span>'
        cls = 'kal-day red-letter'
    elif k in ahead:
        what = (f'<a href="/days/{k}/">{esc(ahead[k] or "The week’s essay")}</a>'
                f'<span class="kal-kind">{"the week’s essay, " if ahead[k] else ""}coming{when}</span>')
        cls = 'kal-day red-letter'
    else:
        what = '<span class="kal-blank"></span><span class="visually-hidden">not yet written</span>'
        cls = 'kal-day kal-empty'
    d = '' if late else int(k[3:])
    return f'<li class="{cls}" id="d-{k}" data-day="{k}"><span class="kal-date">{d}</span><span class="kal-what">{what}{note}</span></li>'


def body(season, ctx):
    essays = {}
    for e in ctx['essays']:
        essays.setdefault(essay_day(e), e)
    notes = {k: text for k, _, text in sum(TURNINGS.values(), []) if text}
    heads = essay_weeks(ctx)
    weeks, month, first, last = [], None, None, None
    for n in weeks_of(season):
        opening, days, keys = lines_of(n, heads)
        first, last = first or keys[0], keys[-1]
        # An essay with days of its week before it leads them all the same.
        late = [k for k in opening if k != keys[0]]
        rows = []
        for k in [k for k in opening if k == keys[0]] + days:
            m = int(k[:2])
            if m != month:
                rows.append(f'<li class="kal-month">{MONTHS[m - 1]}</li>')
                month = m
            rows += [day_line(e, ctx, essays, notes, late=True) for e in late]
            late = []
            rows.append(day_line(k, ctx, essays, notes))
        weeks.append(f'<section class="kal-week" data-week="{n}"><h2 class="kal-week-head">Week {n}'
                     f'<span class="kal-range">{range_words(keys)}</span></h2>'
                     f'<ul class="kal-days">{"".join(rows)}</ul></section>')
    turnings = '<span class="sep" aria-hidden="true">·</span>'.join(
        f'<span class="turn">{label} <em>{words(k)}</em></span>' for k, label, _ in TURNINGS[season])
    span = f'{words(first)} – {words(last)}'
    return span, (f'<article class="content-block kalendar">\n'
                  f'  <div class="kal-head">\n'
                  f'    <svg class="kal-emblem" id="kal-emblem" viewBox="0 0 24 24" fill="none" aria-hidden="true"></svg>\n'
                  f'    <p class="kal-turnings">{turnings}</p>\n'
                  f'    <p class="kal-intro">Thirteen weeks, from {words(first)} to {words(last)}: a species or phenomenon '
                  f'for each day, and at the head of each week, in red, its essay. Days not yet written stand empty until they are.</p>\n'
                  f'  </div>\n  {"".join(weeks)}\n</article>')


# Marks today in the browser: the page is the same every day of its season.
TODAY = """<script>
(function () {
  var d = new Date();
  var k = String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  var li = document.querySelector('.kalendar li[data-day="' + k + '"]');
  if (li) li.setAttribute('aria-current', 'date');
  var emblem = document.getElementById('kal-emblem');
  if (emblem && typeof SEASON_EMBLEMS !== 'undefined') emblem.innerHTML = SEASON_EMBLEMS['%s'] || '';
})();
</script>
"""


def render(template, season, ctx):
    url = f'{SITE}/seasons/{season}/'
    span, article = body(season, ctx)
    title = f'{LABEL[season]}: The Current Season'
    description = (f'{LABEL[season]} in The Earthly Book of Hours, {span}: a species or phenomenon for '
                   'each day, with a historical image and a reading, and each week’s essay.')
    t = template
    t = replace_once(t, r'<head>\n', '<head>\n<!-- Built by scripts/build_seasons.py from data/ and seasons-incipit.html; edit those, not this. -->\n<base href="/">\n')
    t = replace_once(t, r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{esc(description)}">')
    t = replace_once(t, r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{esc(title)} — The Earthly Book of Hours">')
    t = replace_once(t, r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{esc(description)}">')
    t = replace_once(t, r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">')
    t = replace_once(t, r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">')
    t = replace_once(t, r'<title>[^<]*</title>', f'<title>{esc(title)} — The Earthly Book of Hours</title>')
    t = replace_once(t, r'<p class="page-kicker">[^<]*</p>', '<p class="page-kicker">The Seasons</p>')
    t = replace_once(t, r'<h1 class="page-title">[^<]*</h1>', f'<h1 class="page-title">{LABEL[season]}</h1>')
    t = replace_once(t, r'<p class="page-subtitle">[^<]*</p>', f'<p class="page-subtitle">The Current Season ✦ {span}</p>')
    t = replace_once(t, r'<article class="content-block">.*?</article>', article, re.S)
    t = replace_once(t, r'<div class="turn-the-page visible incipit-onward">.*?</div>',
                     '<div class="turn-the-page visible incipit-onward"><span class="ttp-bracket">[</span>'
                     '<a class="page-action" href="/">today</a><span class="ttp-sep" aria-hidden="true">|</span>'
                     '<a class="page-action" href="/seasons.html#wander">wander the seasons</a>'
                     '<span class="ttp-bracket">]</span></div>', re.S)
    # The four seasons side by side at the foot, this one marked.
    rooms = '<span class="sep" aria-hidden="true">✦</span>'.join(
        f'<span aria-current="page">{LABEL[k]}</span>' if k == season else f'<a href="/seasons/{k}/">{LABEL[k]}</a>'
        for k in ORDER)
    t = replace_once(t, r'<p class="incipit-rooms">.*?</p>', f'<p class="incipit-rooms">{rooms}</p>', re.S)
    # The menu: this page is The Current Season, not the Incipit.
    t = replace_once(t, r'<a class="active" href="seasons-incipit.html">', '<a href="seasons-incipit.html">')
    t = replace_once(t, r'<a href="seasons/">The Current Season</a>', '<a class="active" href="seasons/">The Current Season</a>')
    t = t.replace('</body>', (TODAY % season) + '</body>', 1)
    return rootify(t)


FORWARD = """<!DOCTYPE html>
<html lang="en">
<head>
<!-- Built by scripts/build_seasons.py; edit that, not this. -->
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="robots" content="noindex">
<title>The Current Season — The Earthly Book of Hours</title>
<script>
/* The season it is now, by the reader's own date: thirteen weeks each from
   the winter solstice (scripts/weeks.py), so they open on December 21,
   March 22, June 21 and September 20. */
(function () {
  var n = new Date(), k = (n.getMonth() + 1) * 100 + n.getDate();
  var s = k >= 1221 || k < 322 ? 'winter' : k < 621 ? 'spring' : k < 920 ? 'summer' : 'autumn';
  location.replace('/seasons/' + s + '/' + location.hash);
})();
</script>
</head>
<body>
<p>The Current Season: <a href="/seasons/winter/">Winter</a> · <a href="/seasons/spring/">Spring</a> ·
<a href="/seasons/summer/">Summer</a> · <a href="/seasons/autumn/">Autumn</a></p>
</body>
</html>
"""


def pages():
    template = TEMPLATE.read_text(encoding='utf-8')
    ctx = context()
    built = {OUT / season / 'index.html': render(template, season, ctx) for season in ORDER}
    built[OUT / 'index.html'] = FORWARD
    return built


def stale_pages():
    return [p.relative_to(ROOT).as_posix() for p, html in pages().items()
            if not p.exists() or p.read_text(encoding='utf-8') != html]


def main():
    for path, html in pages().items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_text(encoding='utf-8') != html:
            path.write_text(html, encoding='utf-8')
            print(f'wrote {path.relative_to(ROOT).as_posix()}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
