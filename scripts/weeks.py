#!/usr/bin/env python3
"""The Seasons' weeks, for the build scripts (shared.js has the same rule
for the pages; keep the two in step).

A week is its essay and the days after it (Ryan, 29 December 2026). The
essays come out on Sundays, and in the first cycle's winter the Sundays
fall a day before the count of sevens, so Weeks 2-9 (EVE_WEEKS) open on
that Sunday: Week 2 is 27 December - 2 January, Week 4 is 10-16 January.
Week 1 is then six days (21-26 December) and Week 9 eight (14-21
February). The other weeks open on the count itself, as the essays they
hold already do. When a week still without a study (28, 37, 39, 43, 50)
gets one on the Sunday before it, add it to EVE_WEEKS here and in
shared.js; check_data.py says when.

The year runs in 52 fixed weeks counted from the winter solstice
(decided 11 November 2026; Site Project Notes, "The weeks"). Week 1
begins on 21 December every year, so every date sits in the same week
each year. 52 weeks of seven make 364 days, so two weeks can have an
eighth in the count: 20 December, the year's eve, closes Week 52 (13-20 December;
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
EVE_WEEKS = {2, 3, 4, 5, 6, 7, 8, 9}     # opening a day early, on their essay's Sunday
SEASONS = ['winter', 'spring', 'summer', 'autumn']     # 13 weeks each, from Week 1
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
          'September', 'October', 'November', 'December']


def _offset(month, day):
    start = date(COMMON, *WEEK_ONE)
    return (date(COMMON, month, day) - start).days % 365


def _opens(week):
    """A week's first day, counted from 21 December (Week 53: the year's end)."""
    return 365 if week == 53 else (week - 1) * 7 - (week in EVE_WEEKS)


def week_days(week):
    """The days of a week, as (month, day), in order: seven, but six in
    Week 1, and eight in Week 9 and in Week 52, whose eighth is 20
    December, the year's eve (29 February, when there is one, is Week
    10's eighth)."""
    start = date(COMMON - 1, *WEEK_ONE)
    days = [start + timedelta(days=n) for n in range(_opens(week), _opens(week + 1))]
    return [(d.month, d.day) for d in days]


def week_of(month, day):
    """The week number a date falls in (20 December: 52, its eighth day)."""
    if (month, day) == (2, 29):
        return 10
    offset = _offset(month, day)
    return max(w for w in range(1, 53) if _opens(w) <= offset)


def essay_day(entry):
    """The day ("MM-DD") a Lectio Terra post is kept on, every year: its
    fixed `day`, which is its first publication day unless Ryan pinned
    another (decided 15 November 2026: an essay stays on the day it came
    out, as a card stays on its date). shared.js's essayDayKey() keeps
    the same rule."""
    return entry.get('day') or entry['published'][5:]


def essay_week(entry):
    """The week an essay belongs to (Ryan, 29 December 2026): the one its
    title names ("Week 2: Eastern White Pine"). A Sunday essay opens its
    week (EVE_WEEKS); a few of the first cycle's came out late, just after
    theirs. A post with no number in its title is in its day's week. essayWeek() in shared.js is the same."""
    named = re.match(r'Week (\d+):', entry.get('title') or '')
    return int(named.group(1)) if named else week_of(*parse(essay_day(entry)))


def coming_week(key):
    """The week a coming essay, due on a day ("MM-DD"), will belong to: its
    day's own; but a week's last day is the eve of the next, which it
    opens (that week then wants adding to EVE_WEEKS)."""
    day = parse(key)
    week = week_of(*day)
    return week % 52 + 1 if day == week_days(week)[-1] else week


def before_week(key, week):
    """Whether a day outside a week comes before it (an essay on its eve)
    or after it (one that came out late)."""
    return (_offset(*parse(key)) - _offset(*week_days(week)[0])) % 365 > 182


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
