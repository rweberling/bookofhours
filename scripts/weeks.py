#!/usr/bin/env python3
"""The Seasons' weeks, for the build scripts (shared.js has the same rule
for the pages; keep the two in step).

A week is its essay and the six days after it (Ryan, 29 December 2026).
An essay's day in the book is the first day of the week its title names,
whatever day it came out on (essay_day()): Ryan publishes around Sundays,
and the site goes by the book's day alone, so every week has one shape.

The year runs in 52 fixed weeks counted from the winter solstice
(decided 11 November 2026; Site Project Notes, "The weeks"). Week 1
begins on 21 December every year, so every date sits in the same week
each year. 52 weeks of seven make 364 days, so two weeks can have an
eighth: 20 December, the year's eve, closes Week 52 (13-20 December;
Ryan, 20 December 2026, in place of a day standing outside the weeks),
and 29 February, when there is one, joins Week 10. The seasons follow the
sun, 13 weeks each: Winter 1-13, Spring 14-26, Summer 27-39, Autumn
40-52, each opening on its solstice or within two days of its equinox.
The last three weeks of each are named "Late Winter", "Late Spring" and
so on.

Usage:
  python3 scripts/weeks.py              # every week, its dates and season
  python3 scripts/weeks.py 11-26        # the week a date (MM-DD) falls in
"""

import re
import sys
from datetime import date, timedelta

COMMON = 2025            # a common year, for counting
WEEK_ONE = (12, 21)
SEASONS = ['winter', 'spring', 'summer', 'autumn']     # 13 weeks each, from Week 1
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
          'September', 'October', 'November', 'December']


def _offset(month, day):
    start = date(COMMON, *WEEK_ONE)
    return (date(COMMON, month, day) - start).days % 365


def week_days(week):
    """The days of a week, as (month, day), in order: seven, or eight in
    Week 52, whose eighth is 20 December, the year's eve (29 February,
    when there is one, is Week 10's eighth)."""
    start = date(COMMON - 1, *WEEK_ONE) + timedelta(days=(week - 1) * 7)
    return [((start + timedelta(days=i)).month, (start + timedelta(days=i)).day)
            for i in range(8 if week == 52 else 7)]


def week_of(month, day):
    """The week number a date falls in (20 December: 52, its eighth day)."""
    if (month, day) == (2, 29):
        return 10
    return min(_offset(month, day) // 7 + 1, 52)


def named_week(entry):
    """The week a post's title names ("Week 2: Eastern White Pine"), or None."""
    named = re.match(r'Week (\d+):', entry.get('title') or '')
    return int(named.group(1)) if named else None


def essay_day(entry):
    """The day ("MM-DD") a Lectio Terra post has in the book, every year:
    the first day of the week its title names, whenever it came out (Ryan,
    29 December 2026); a post with no week in its title, its publication
    day. shared.js's essayDayKey() keeps the same rule."""
    week = named_week(entry)
    return '%02d-%02d' % week_days(week)[0] if week else entry['published'][5:]


def essay_week(entry):
    """The week an essay belongs to: the one its title names, else its
    day's. essayWeek() in shared.js is the same."""
    return named_week(entry) or week_of(*parse(essay_day(entry)))


def coming_day(due):
    """The day in the book (a date) of a coming essay due out on a date
    (calendar.essaysAhead): the first day of the week it opens. Due on a
    week's last day (a Sunday, through 2027), that is the next day; due on
    any other, its own week's first."""
    after = due + timedelta(days=1)
    if week_of(after.month, after.day) != week_of(due.month, due.day):
        return after
    first = week_days(week_of(due.month, due.day))[0]
    return next(d for d in (due - timedelta(days=n) for n in range(9)) if (d.month, d.day) == first)


def season_of_week(week):
    return SEASONS[(week - 1) // 13]


def season_name(week):
    """A week's season as readers see it named: "Winter", or "Late Winter"
    in its last three weeks (seasonName() in shared.js is the same)."""
    label = season_of_week(week).capitalize()
    return f'Late {label}' if (week - 1) % 13 >= 10 else label


def lean_seasons(key):
    """The seasons that lean the picks on a day ("MM-DD"): its own, and in
    a season's last three weeks the next one too (leanSeasons() in
    shared.js is the same)."""
    week = week_of(*parse(key))
    return list(dict.fromkeys([season_of_week(week), season_of_week((week + 2) % 52 + 1)]))


def season_of_day(key):
    """The season of a day ("MM-DD")."""
    return season_of_week(week_of(*parse(key)))


def parse(key):
    """(month, day) from "MM-DD", or ValueError."""
    month, day = (int(x) for x in key.split('-'))
    if (month, day) != (2, 29):
        date(COMMON, month, day)
    return month, day


def range_words(week):
    days = week_days(week)
    (m1, d1), (m2, d2) = days[0], days[-1]
    return f'{d1}–{d2} {MONTHS[m2 - 1]}' if m1 == m2 else f'{d1} {MONTHS[m1 - 1]} – {d2} {MONTHS[m2 - 1]}'


def main():
    if len(sys.argv) > 1:
        month, day = parse(sys.argv[1])
        week = week_of(month, day)
        print(f'Week {week} ({range_words(week)}), {season_of_week(week)}')
        return
    for week in range(1, 53):
        print(f'Week {week:2}  {range_words(week):28} {season_of_week(week)}')


if __name__ == '__main__':
    main()
