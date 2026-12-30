# The Earthly Book of Hours

A static site (GitHub Pages, earthlyhours.com) built from a hand-kept data
collection, heading toward the 2027 print and digital editions. There is no
build step for the pages themselves: the HTML and JS read `data/` directly.

## How Ryan works

- Push straight to `main`. Ryan tests on the live site, not on branches or
  PRs, unless he asks for one.
- Plain explanations, a recommendation rather than a survey of options.
- Ask before choices that change what readers see (which image, which
  reading); just do mechanical fixes.

## The collection (`data/`)

Read `data/README.md` first: it explains every file and field. The essentials:

- IDs are neutral and permanent (`r-` readings, `i-` images, `w-` writing,
  `lt-` posts, `sp-` species, `ph-` phenomena, `pc-` postcards). An ID is
  fixed once published or referred to; before that it can be tidied. Old IDs
  live on in `aliases`. Never reuse an ID for a different work: to replace an
  image with another work, add a new record and set the old one
  `"draft": true`.
- `shownIn` (hours / weather / seasons) controls where a piece appears;
  `tags` only describe it (and lean the weighting).
- Readers see each Lectio Terra post rebuilt from its records (the
  readings, images and writing it lists in its `body`), so a correction
  goes on the record. Each post's Substack original is kept in
  `data/substack/<post id>.html` (not downloaded by the pages), and
  `scripts/copy_lectio.py` reports where it and the records disagree:
  correct a post's text in both. Read and save the posts through
  `datafile.py` (`load('lectio-data')`), which joins the two.
- Write each fact once, on its own record; other records name it by ID.
  Editions too (Ryan, 11 December 2026): each is written once in
  `data/editions.json`, and readings and images name theirs by ID;
  `datafile.py` (and `loadCollection()` in `shared.js`) joins them on
  load and writes back only what a load changed, so always read and save
  readings and images through `datafile.py`.

## Commands

- **Build:** `python3 scripts/build.py` brings every built file up to date
  with the data, running only the steps that are due, in order (image web
  copies, shared parts, postcard pages, post pages and feed, day pages,
  the year's feed, record pages, sitemap, Sources page). `--check` only says what's due.
- **Check, before every push:** `scripts/check.sh` (about two minutes): the
  built files are current, the data is whole (`check_data.py`), and the
  pages work in a browser (`check_pages.js`: verse, footnotes, citations,
  the Latin line, spacing, script errors). `scripts/check.sh first-frost`
  limits the browser part to the posts named. The same checks run on
  GitHub after every push to `main` and email Ryan if one fails.
- `python3 scripts/check_data.py --gaps` lists missing details (rights,
  bibliography lines) by record: a to-do list, not a failure.
- Save JSON with `scripts/datafile.py` (`load('images')`, `save('images', d)`)
  so the house formatting is kept. A plain `json.dump` rewrites the whole
  file and makes an unreadable diff.
- The build's parts, if one is wanted alone: `build_images.py` (web
  copies), `build_shared.py` (menu, head and frame, from `partials/`),
  `build_postcards.py`, `build_days.py` (a page for each released day,
  `days/MM-DD/`: seasons.html with the card and its week written in, its
  own title, description, canonical and link-preview tags, and its share
  card `days/MM-DD/card.jpg`, the day's wide keep card drawn by
  `scripts/day_card.js` in Chromium at noon Boston time on the day's date;
  a card is redrawn only when what it's drawn from changes, its digest in
  the og:image's `?v=` and in `days/cards.json`; `--pages` skips the
  cards), `build_records.py` (a page and JSON copy for every
  record at `id/<id>/`, and for each vocabulary term, `id/hush/`; open to
  search and in the sitemap since 16 November 2026, a day's pieces only
  once the day is released; each released day has its own page too,
  `id/dy-NNNN/`: its date and week, subject, reading and image, the one
  plain page that names the day's own page, `days/MM-DD/`, as canonical), `build_lectio_pages.py [lt-NNNN | --all]` (post
  pages, one per post, and the RSS feed `feed.xml`, the essays alone,
  dated by each post's first publication), `build_year_feed.py`
  (`year.xml`, "The Year": the last 14 days, each day's card and each
  essay on its own day, returning every year as a new item; open-rights
  images and reading texts only, otherwise the citation; the Syndicate
  workflow moves it on to each new day), `build_images_feed.py`
  (`images.xml`, the open-rights pictures for Pinterest's auto-publish
  from RSS, Ryan, 4 December 2026: each released day's image on its date,
  and the essays' figures one a day from `imagesFeed.since` in
  `data/syndication.json`, each linked to its page; moved on daily with
  `year.xml`; connected 4 December 2026 to Ryan's Pinterest business
  account, which claims earthlyhours.com by a TXT record in Cloudflare
  DNS, so never move or rename `images.xml`), `build_today.py`
  (`today/`, the book's day at a fixed address for widgets and other
  machines: `today/today.json`, what the day holds (its `kind`: a card,
  an essay, an essay ahead or none; title, subject and second name, who
  made the words and image, its page, and `picture`, the day's own image
  or essay figure as its 800 px web copy, for widgets) and `today/card.jpg`, the day's
  share card or its essay's first figure, else the latest day's within a
  fortnight (`card.for` says which); built for Boston's date and moved on
  daily with `year.xml`; never move or rename them; it also builds the
  home page, `index.html`, for the same day: see "The pages"), `build_sitemap.py`
  (each page with its open-rights pictures, read from the image metadata
  that `scripts/image_ld.py` writes on record, day and essay pages for
  Google Images; essays' dateModified is kept in
  `lectio-terra/modified.json`),
  `build_sources.py` (needs Chrome; see below).
- Fonts: the site serves Latin subsets of Cormorant Garamond and IM Fell
  (and GL-Morris as WOFF2), made from the full fonts in `fonts/*/source/` by
  `python3 scripts/build_fonts.py` (needs fontTools and brotli); `--check`
  names any character the site's text uses that a served font lacks.
  Run it when a reading brings a new alphabet. The print editions use the
  full fonts (the performance review, 25 December 2026).
- Wayback (`scripts/wayback.py`, run weekly on Wednesdays by
  `.github/workflows/wayback.yml`; Ryan, 25 December 2026): asks the
  Internet Archive to keep a copy of each fragile cited page that has none
  (a minute apart, at most 20 a run, stopping when the archive refuses;
  the cloud container can't reach archive.org). It
  changes nothing in the repository; the run's summary says what it saved,
  and the Thursday steward run reads it. `--list`, `--check`.
- Species registry IDs: `python3 scripts/link_species.py [--write]`.
  Edition identifiers (DOI, HathiTrust, OCLC and the like, read off the
  cited scans, and BHL's DOIs for older books): `python3
  scripts/link_editions.py [--write]`. Editions to their works on Wikidata:
  `python3 scripts/link_works.py [--write]`. People to
  Wikidata (confident matches only; the query service may allow only one
  request a minute): `python3 scripts/link_people.py [--write]`.
- Bluesky (`scripts/syndicate.py`, run by `.github/workflows/syndicate.yml`
  daily and after posts change): posts each new essay as earthlyhours.com
  and makes its standard.site record; each morning "the day", a link card
  to the day's page with its share card; and a second post that takes
  turns day by day (Ryan, 4 December 2026), in the afternoon (from 3 pm
  Boston, until 9 pm, since GitHub drops most scheduled runs; the
  three-hourly run at about 4:20 when it runs), apart from the morning's
  card: "the hour", one watch's keep card (the watch rotating day by
  day, whatever the time it goes out), and "the weather", the Weather
  page's card for the weather outside in Boston then (Open-Meteo, by the
  Weather page's own rules; `scripts/hour_card.js` draws both cards with keep.js;
  the workflow also runs every three hours for the daily streams). "Back
  in season" (an earlier essay, Tuesdays and Saturdays) is off. At most
  two posts a day; `"dryRun": true` on a stream in `data/syndication.json` keeps it
  to the run summary.
  `--dry-run` says what it would post; `--preview lt-NNNN` shows any
  essay's post. The plan is the
  "Syndication Plan" doc (https://claude.ai/artifact/89YN6Mjfc3v31muCrCDNQC).
- Are.na (`scripts/arena.py`, run with the daily Syndicate workflow,
  token in the `ARENA_TOKEN` secret): every open-rights image the site
  shows goes up once as an image block (its 1600 px web copy), in the one
  channel where the site shows it, under "The Earthly Book of Hours"
  (are.na/ryan-weberling): the essays' figures in The Seasons' Winter,
  Spring, Summer or Autumn, the Hours images in their watch's channel
  inside The Hours, the Weather images in The Weather. Free plan: 200
  blocks in all, so never put a block in two channels (`maxBlocks` caps
  it). Blocks follow their records' changes, and move to another
  channel when an essay's season changes; a figure that stops being
  shareable is only reported. `--dry-run`, `--show i-NNNN`, `--limit N`;
  `data/syndication.json` ("arena") keeps the channel and block IDs. No
  shop or support links there (Are.na's terms are non-commercial).
- The calendar (`scripts/build_calendar.py`, sold on DFOS as a
  subscription to the year, $5 (Ryan, 29 November 2026); the plan's
  "The days, everywhere"): every card and essay as an all-day event
  repeating yearly, each released card shown from 14 days ahead
  (`calendar.daysAhead`; Ryan, 27 December 2026), one already in the file
  staying in it; each event a
  pointer to its page (Ryan, 28 November 2026): the second name, the
  reading's opening (open rights only), who and when, the link (tagged
  `?utm_source=calendar`, so analytics counts the visits that come from
  the calendar, as one total, never who; Ryan, 22 December 2026); no
  images. Each coming essay's day (`coming_day()`) holds a placeholder ("Lectio Terra:
  Orion", or "this week's essay" with no subject yet) until its post is
  published, when the essay's own event takes its place (Ryan, 1 December
  2026), from `calendar.essaysAhead` in `data/syndication.json`. Served like
  `year.xml`, but unlisted (Ryan, 28 November 2026): a file at the path
  in `data/syndication.json` ("calendar"/"file"), served by Pages; only
  buyers get its link, with their DFOS purchase. Never name or link that
  path on a page, feed, sitemap, llms.txt or the editions page, and never
  move it (subscribers' links would break). Not secret (the repo is
  public): an honor system, the cards and essays being free on the site.
  `.github/workflows/calendar.yml` rebuilds and commits it when the data
  changes and each morning (no secret, the workflow's own token). `python3
  scripts/build_calendar.py` writes it; `--path`, `--out FILE`, `--show`. The old private Worker (`workers/calendar.js`,
  calendar.earthlyhours.com) is retired. When the year is complete, the
  finished file replaces the subscription on DFOS.
- DFOS (Ryan, 22 December 2026): Ryan's subscribers read the essays as
  newsletters from his DFOS space. After each import, `python3
  scripts/dfos_draft.py lt-NNNN --out <scratch>` writes the DFOS copy
  from the built page (and, from the Substack post, the moon line and
  the closing "From The Earthly Book of Hours" section); the session
  uploads its images with the DFOS connector and posts it into the
  private Drafts topic (`dfos.draftsTopic` in `data/syndication.json`,
  never straight into Lectio Terra, whose posts notify the members),
  records the post in `dfos.posts`, and gives Ryan its link. He moves it
  into Lectio Terra and sends the newsletter himself (the connector
  can't send one, or set a cover). The script's docstring has the steps.
- Substack import: `python3 scripts/import_substack.py --fetch --write`
  takes every new post from Substack (no export needed), gives each
  "Week NN:" post its season by week, runs the rest in turn, and ends
  with what needs a person (a subject record, possible poems). The site
  links into itself, never back out to Ryan's Substack (Ryan, 28 November
  2026: a one-way journey toward the site): no subscribe or comment
  links to laurentia.substack.com on its pages, feeds or llms.txt; an
  imported post's line asking for Substack comments becomes an email
  link, in both the record and its Substack copy. Before
  pushing an import, give every new figure its `alt` (look at the image),
  its `pin` where its rights are open (the Pinterest feed's title and
  line, `data/README.md`; Ryan, 18 December 2026, and the same for each
  new day's image when it is built) and its `rights` (clear cases applied and logged in the Rights review
  sheet, the rest "needs Ryan"; Ryan, 15 November 2026): the push posts
  the essay to Bluesky at once with its shareable figures, and a posted
  image's alt text can't be changed. Also before pushing, draft the
  post's Bluesky lines yourself (Ryan, 16 November 2026: drafted
  automatically, not held for him): on the post, `syndication.excerpts`,
  three lines of 220 characters or fewer, each word for word from one
  record (`from`: his headnote, supplementum or note, `w-`, or a passage
  of a paired reading, `r-`, which goes out signed with its author), the
  first the one that best opens the essay, the most striking sentence of
  his own; and `syndication.hashtags`, one or two for the essay's own
  angle (a writer, an idea). A subject new to the collection also gets
  `hashtags` on its `sp-`/`ph-` record, three for the thing itself (its
  common name, a group it belongs to), used for every later post about
  it. Tags are lower case, one word, no `#`; `check_data.py` checks both
  tags and excerpts. `syndicate.py --preview lt-NNNN` shows the post as
  it will go out; the import's email gives it, so Ryan can correct the
  records for the later Back in season posts.

## The pages

- The home page, `index.html`, is Today (Ryan, 21 December 2026: the
  way in, in place of the Hours): today's day page as readers see it (its
  card and week, the essay on its day, a coming essay's placeholder, or
  the latest day), under the project's sentence, with the site's own head
  (`partials/home-head.html`: description, link-preview card, citation
  tags, site verification). `build_today.py` builds it for Boston's date
  and the Syndicate workflow moves it on each day; never edit it by hand.
  Its first script forwards the Hours' old addresses (`/?r=…&i=…`,
  `/?block=…`, `/#wander`) to `/hours/`, and a reader on another date to
  their own day. The project's sentence: "The Earthly Book of Hours is a
  year of nature, art, and literature, one day at a time: a new species
  or natural phenomenon for each day, accompanied by a historical image
  and a literary or scientific reading, and a weekly in-depth essay."
  It is set flush left, with an x in the margin at its
  first line that closes it for a week
  (`eh-sentence` in localStorage; Ryan, 30 December 2026).
- The Hours page is `hours/index.html` + `hours.js` (since 21 December
  2026; `<base href="/">`, links root-absolute). `?block=hush` (etc.)
  forces an hour.
- The menu (`partials/nav.html`): Today (a plain link to `/`) · The Hours
  · The Weather · The Seasons (Incipit · The Current Season · Wander the
  Seasons; Wander lists every essay) · About · Sources · Keep the Book
  (a plain link to `editions.html`; The Scriptorium dropdown went on 22
  December 2026, its letters link and Add to Home Screen moving onto
  that page).
- The Current Season (Ryan, 22 December 2026): a page for each season,
  `seasons/<season>/`, built by `build_seasons.py` (in `build.py`'s
  sequence) from the days and essays, set out as a calendar page in a
  book of hours: the season's turning points (their usual dates in
  Boston), then its 13 weeks, a line a day (date, subject and second
  name, linked to its page; the essays, published or coming, in red; the
  months in red blackletter where they turn; days not yet written left
  empty), today marked in the browser with a gold star and band. Each
  week opens with its essay, on its first day (Ryan, 29 December 2026).
  The four seasons' names stand under the title, this one marked, and
  again at the foot (Ryan, 29 December 2026).
  "The Current Season" shows under the title only on the season it is, by
  the reader's date; the others give their dates alone.
  `seasons/` goes on to the season it is now (by the reader's date), and
  is the menu's link; each day's line is `#d-MM-DD`, where
  `seasons.html?day=` sends a day with no card. Not Wander: Wander
  browses all four seasons' essays; this is where the year stands, every
  day of one season. Wander is open to
  everyone: the DFOS gate is off (`DFOS_GATE = false` in `nav.js`, Ryan,
  21 December 2026); the sign-in, key-holder code, `dfos-siwd.js` and the
  Worker are kept as they were, so turning it back on is that one word
  (`?gate=preview` shows it in one browser). The plan this follows is
  "Front door and offer (plan)" in Site Project Notes.
- Names readers see (the naming pass, 21 December 2026, from that plan):
  The Earthly Book of Hours is the one name for the whole (page kickers,
  the 404 page; "Horae Terrenae" only in the About page's history). The
  weekly posts are "the essays" in plain use ("This week's essay", the
  contents page `lectio-terra/` titled The Essays), with Lectio Terra
  kept as their series title (essay titles, the essays' footer "A weekly
  essay from Lectio Terra"). A day's footer reads "A day in the Seasons".
  Otherwise is the publisher (Otherwise Editions, the shop pages); the
  letters are "The Letters". DFOS, Substack, Are.na and Pinterest are
  plumbing: not in the menu or explained on the pages; DFOS stays on the
  Catalogue, Editions and Calendar pages as a way to pay until the offer
  page replaces them (and The Scriptorium with it). The footer's
  "A project of Otherwise" links to the editions page.
- Names as doors (the site audit, 22 December 2026; "Site audit:
  connections, clutter and feel" in Site Project Notes): one rule in all
  three rooms. A season's name opens Wander the Seasons (on the Seasons
  pages the subtitle and title; on the Weather card its own link,
  `#weather-season`, to `seasons.html#wander`); a watch's name opens
  Wander the Hours; a weather word opens Wander the Weather; a date opens
  that day's page (the Hours' date line links to `/`); a Latin name opens
  its record. The Hours and Weather panes name today at their head
  (`addTodayToPanes()` in `shared.js`, from `today/today.json`). Each
  Incipit ends with the three rooms side by side (`.incipit-rooms`). An
  essay's subtitle gives its own day ("Winter ✦ December 6"), as a day's
  does. The menu never breaks an item across lines (`white-space:
  nowrap`; it tightens below 1360 px).
- The days' manuscript touches and one ask (Ryan, 22 December 2026, from
  the audit's sections 3 and 4): in the week strip the essay days are
  red-letter days, in rubric red (`li.red-letter`, in `build_days.py`
  and `renderWeek()` alike), in place of a separate line naming the
  week's essays; the day showing is in ink with a gold ✦. A day's
  reading opens with the Hours' red versal initial (`#day-quote::first-letter`).
  Each page asks for one thing: a day (and the home page on a day) the
  calendar's line, under the turn/keep row, and no letters card; an
  essay the letters card, and no calendar line (`showCalendarRubric()`,
  `showSubscribe()` in `shared.js`). The Hours and Weather are as they
  were. No catchword under "turn the page" (Ryan: not sure about it).
- The signs in the margin (Ryan, 30 December 2026; after Grosseteste's
  marginal signs): each day's and essay's page carries one to four small
  marks, in the right margin, or in a row under the title on narrow
  screens. Pressing one opens a card with one related page, and "turn the
  page" brings the next (one at a time, not a list; a "toggle to list"
  could come later). Fourteen, provisional until more is written: five
  places, at most one to a page (the canopy, the forest floor, field and
  garden, shore and wetland, the sky), and nine threads (creatures, the
  elements, time, forage and use, culture and custom, in bloom, evergreen,
  passage, guests and hosts). They are in `data/vocab.json` (`signs`; edit
  that file by hand, as `save('vocab')` reformats it) and on each subject's
  record (`signs`): **give every new subject its signs** when a day is
  built or an essay imported (`check_data.py --gaps` lists any without).
  `python3 scripts/signs.py` lists every sign's pages. The card is
  `signs.js` and `css/signs.css`, apart from `seasons.js` and `styles.css`
  so that a change doesn't redraw the share cards. Placeholders and drafts
  show none.
- The head of every page (Ryan, 29 December 2026): the book's name links
  to `/` (plain text on the home page itself), and under it a quiet
  "Contents" (`.contents-link`) scrolls to the menu at the foot (`nav.js`).
  Not on the Weather, whose menu is already in view, nor on the single
  record pages, which keep "← Today". The markup is written in each
  hand-kept page and in `build_postcards.py` and `build_records.py`.
- The Essays (`lectio-terra/`, `contents()` in `build_lectio_pages.py`)
  opens with the season it is by the reader's date, then goes round the
  year, and gives each essay's week and its dates, not the day it was
  published (Ryan, 29 December 2026).
- Weighting lives in `shared.js` (`pickAtmosphereAware`, one lean for
  both pages): weather matches and the current season lean the picks
  (season tags only add weight, ×3). On the Hours page only the first
  page of a visit is weighted; turning the page then shows the rest of
  the hour evenly, without repeats. On the Weather page the set weather
  first decides which pieces can appear; the lean then applies on every
  turn, and the reading also leans toward the image's tags.
- The Hours frame crops every image to 4:3; the lightbox shows it whole.
- `editions.html`, "Keep the Book" (Ryan, 22 December 2026; the address
  printed in the editions), is the one page for every way to take the
  book away or support it, arranged by the year since 27 December 2026:
  Every day (the $5 calendar, `#calendar`, paid once, so never "a year"
  or "renews"; Ryan: the calendar is the paid tier for now), then the
  turnings, each offering at its own (the winter solstice postcards,
  `#postcards`; a turning with nothing yet stands in one row by name,
  date and line alone, with nothing promised), the editions
  (`#editions`), and Always free (the letters, the feeds,
  `#letters-and-feeds`, and Add to Home Screen, `#install-btn`, which
  nav.js words for the device). A later year's postcard set takes its
  turning's card, the earlier ones a line each under it.
  `catalogue.html` forwards there. The DFOS supporter line stays at the
  foot (`#support`) until the annual bundle Ryan is moving toward takes
  its place. New offerings go there, not in new menu items.
  `calendar.html` is the calendar's own page (earthlyhours.com/calendar,
  with a link card), sold there through the Stripe payment link; DFOS
  stays offered too.
- "keep this page" (`keep.js`) is on the Hours, Weather and Seasons
  pages (and the post pages). It opens a pane, made by `keep.js`, with
  the page drawn as a card on a canvas (wide 1200×630 or tall
  1080×1350, saved at 2×), the page's link with copy, and save image ·
  print (share on phones). Each page's script defines `keepPageData()`
  (the contract is at the top of `keep.js`), which says which card to
  draw: Hours (image 4:3, reading), Weather (the picture filling the
  card, the reading on its card) or Seasons (species, first figure
  whole, the headnote's opening, the readers). Under the name, a watch's
  card gives its time ("Pre-dawn · 3 am to 6 am") and a day's its date
  and week ("December 23 · Week 1"); the Weather's line gives the season,
  conditions and temperature, the season alone when none is set, and
  never the reader's place (Ryan, 23 December 2026). Links: Hours
  `/hours/?r=<reading>&i=<image>` (reopened in its watch, held as if
  wandered to; the old `/?r=…` still forwards there), Weather `weather.html?r=…&i=…`, Seasons the post's own page, or
  the day's (`/days/MM-DD/`; a day keeps as the Hours do, image and
  reading, and the same card is the day page's link preview).
  Print is the page's own printout. The iPhone home-screen app can't
  print: there Hours and Weather share a PDF drawn by `keep.js` (its
  share sheet has Print) and Seasons offers no print. Safari opens the
  share sheet only straight from a tap, so the files are made when the
  pane opens. Saved cards are named "The Earthly Book of Hours — Hush —
  Lispector, Lockyer.png" (Weather: "— The Weather — …"; Seasons: the
  species), from the records' own names (reading author, image creator).

## The days (begun Thanksgiving 2026)

- The Seasons' year runs in 52 fixed weeks counted from the winter
  solstice, by sevens: Week 1 is 21–27 December, Week 2 28 December –
  3 January, Week 3 4–10 January, Week 10 22–28 February. A week is its
  essay, on its first day, and the six days after it (Ryan, 29 December
  2026: every week the same shape). The publishing date and the book's
  date are separate: Ryan publishes around Sunday, and an essay's day in
  the book is the first of the week its title names, whenever it came out
  (`essay_day()`, `essayDayKey()`; no field stores it). No card goes on a
  week's first day; where there is no essay yet (Weeks 26, 37, 39, 43, 50)
  it stays open for one. 20 December, the year's eve, is
  Week 52's eighth day (13–20 December; Ryan, 20 December 2026, in place
  of a one-day "week" outside the weeks); 29 February joins Week 10; each season is 13 weeks
  following the sun: Winter 1–13, Spring 14–26, Summer 27–39, Autumn
  40–52, the last three of each shown as "Late Winter" and so on
  (`season_name()`); the Hours' and Weather's picks lean by the same
  weeks, toward both seasons in the late ones (`leanSeasons()` in
  `shared.js`; Ryan, 27 December 2026). `scripts/weeks.py [MM-DD]` says which week a date is
  in; `weekOf()` in `shared.js` keeps the same rule.
- Lectio Terra post titles ("Week NN:") carry the week the study was meant
  for, not the publish date (Ryan, 3 December 2026): a post out early or
  late keeps its intended week. An essay due out on a Sunday opens the
  week that begins the next day (`coming_day()`): 3 January 2027 is Week 3
  (its day 4 January), 14 February Week 9, and 21 February would be Week
  10, which Witch Hazel already holds. The first cycle began at Week 10 (Witch Hazel) and works
  round the year, so every week eventually gets a study. A week with none
  yet has a numbered placeholder in `unassigned` (`study-week-NN`, "Study
  for Week NN, to be written"); fill it by importing the real post, then
  drop the stub. Non-study posts (Works in Progress) stay unnumbered.
  The title's number is the essay's week everywhere on the site
  (`essay_week()` in `scripts/weeks.py`, `essayWeek()` in `shared.js`), so
  check it when importing; a day's own week is always computed from its
  date, and so is a coming essay's (`coming_day()`).
  Weeks held so far: 1 Snowy Owl · 2 Eastern White Pine · 10 Witch Hazel · 11 American Robin · 12 Sugar Maple ·
  13 Paper Birch · 14 Nimbostratus · 15 Dutch Crocus · 16 Ostrich Fern ·
  17 Eastern Cottontail · 18 Great Mullein · 19 Sheet Moss · 20 Cambridge
  Argillite · 21 Common Lilac · 22 Mycobacterium vaccae · 23 Common Reed ·
  24 Wool Sower Wasp · 25 Pink Lady's Slipper · 26 (placeholder) ·
  27 Maculae Solares (opening summer on the solstice; Ryan, 29 December 2026) ·
  28 Serviceberry · 29 Redcurrants · 30 Corn · 31
  Blueberries · 32 Butterfly Weed · 33 Dog Days · 34 Perseids · 35
  Cucurbits · 36 Cucumis · 37 (placeholder) · 38 Watermelon · 39
  (placeholder) · 40 Northern Red Oak · 41 Shagbark Hickory · 42 Common
  Pawpaw · 43 (placeholder; Works in Progress went out instead) · 44 Staghorn Sumac · 45 Ghost
  Pipe · 46 First Frost · 47 Wintergreen · 48 Eastern Grey Squirrel · 49 Fen
  and Wetland · 50 (placeholder; Turkey Tail planned). Red Oak sits on its
  calendar week, 40; its phenology may suit 37 better. To check how the
  weekly choices line up with iNaturalist, run `scripts/inat_week.py` per
  study week.
- `data/days.json` holds the daily cards (`dy-`): a date (`MM-DD`, no
  year), a subject (`sp-`/`ph-`), one reading and one image, ordinary
  records shown in `"days"` and tagged with the subject. No headnote for
  now. `data/README.md` ("The days") has the fields.
- Each released day has its own page, `days/MM-DD/` (no year: the card
  returns every year; built by `build_days.py`, since 2 December 2026),
  the address the calendar, `year.xml`, the sitemap, Sources and the
  record pages give. `seasons.html` ("Today") and `seasons.html?day=MM-DD`
  (links already out, kept for good) go on to it in the browser; a day
  with no card shows the season's essays; a draft is shown only on
  `seasons.html?day=MM-DD&preview`, drawn by `seasons.js` with the same
  markup (`dayCardHTML()`; `check_pages.js` holds the two together). An
  essay's day (`essayDayKey()`) is the essay's own page, which shows the
  same week; its `days/MM-DD/` only forwards there. Before the essay is
  published (Ryan, 6 December 2026: essays are often ready late), each coming essay in `calendar.essaysAhead` has a
  placeholder at `days/MM-DD/` (noindex): the week above, "this week's
  essay, on Orion, opens the week, and will be here once it is
  published", the subject's gloss where it has a record, and the letters.
  "Today", the week strips and the calendar's placeholder events all lead
  there; once the essay is imported the page forwards to it. `days/ahead.json`
  (built) carries the coming essays to `seasons.js`. Each day page shows the card with
  the week above: its number and dates, its essay
  on its first day (`week_html()` in `build_days.py`, `weekEssays()` in
  `seasons.js`) and its days. On the
  essay's own day it opens the essay with the same header. With no card
  it shows the season's essays as before. On a day (or an essay's day),
  "turn the page" goes round the week's pages, its cards and its essay,
  back to the first (Ryan, 15 November 2026: no "day before" button, to
  match the other pages); dates read month first ("November 26"); on
  phones the week keeps to one line, only the day showing naming its
  subject. No weekday letters: the weekday drifts, and the page leans to
  the seasons, not the civil calendar. The Seasons page carries the
  calendar's line ("the year, a day at a time… Subscribe"), not the
  postcards' (`CALENDAR_RUBRIC` in `shared.js`, linking to the
  subscription's page, https://otherwise.dfos.com/p/daily-calendar-feed;
  live since 28 November 2026, when the subscription went on sale). Wander the Seasons, public since 23
  November 2026 (`buildPaneDays()` in `seasons.js`): the subheading "One
  species or phenomenon for each day of the year, and an essay for each
  week." (no dots on the dial for the days: Ryan, 23 November 2026), then
  the calendar's line (shown only once it is live), This Week (its seven days, one
  line each: the card's subject, or the essay; Ryan, 23 November 2026), and The
  Essays (each card's writers and figure makers, "words" and "images";
  no images line where no maker is named), with "Sign in to wander"
  under that heading until 21 December 2026, when the gate went off. The
  cards and essays also go out a day at a time in the year's feed,
  `year.xml`.
- Three clocks (the working plan, 13 November 2026; to revisit as the
  daily layer grows; the Syndication Plan's "The days, everywhere"): the
  book's year is fixed by date (the weeks, and where each card and essay
  sits); the civil week only says when a piece first comes out; the sun
  moves the sun-tied days. So an essay stays on its fixed day every year,
  the first of the week its title names, whatever day it came out on
  (Ryan, 29 December 2026, in place of the publication day kept since 15
  November; `essay_day()` in `scripts/weeks.py`, `essayDayKey()` in
  `shared.js`, used by the Seasons page, `year.xml` and the calendar).
  The weekday drifts a day a year and carries no meaning in the book.
  In the year from 21 December 2026 a week's first day is a Monday, so
  Ryan's Sunday post comes out the day before it.
- Sun-tied cards (planned, to build when the first is approved, before
  the March 2027 equinox): a card marked `"sun": "summer-solstice"` (or
  `vernal-equinox`, `autumnal-equinox`) keeps its `date` as its home and
  each year moves to that year's actual date in Boston (summer solstice
  20 or 21 June, equinoxes 19/20 March and 22/23 September), swapping
  with the card there; the calendar lists it by each year's date. The
  winter solstice falls on 21 December in Boston every year through at
  least 2035 (the postcards' table), Week 1's first day, so a winter
  solstice card (Snowy Owl) needs no mark. In 2026 Snowy Owl is instead
  the essay on the solstice itself, Monday 21 December (Week 1's first
  day), and 20 December, Week 52's eighth day, gets an ordinary card as the
  solstice eve, with no essay that Sunday (Ryan, 15 November 2026).
- The first cards go live on Thanksgiving, 26 November 2026 (Week 49:
  Thursday to Saturday), then Week 50 in full; it's a trial of how well
  each week can be chosen, built and shown.

## The postcards (`c/`)

- Five winter-solstice cards (series `w26`), sold as a set through
  Metalabel. Each card's QR code points at `earthlyhours.com/c/w26/N`: a
  page, not a redirect, so the printed link never breaks.
- `data/postcards.csv` (`pc-` IDs) → `python3 scripts/build_postcards.py`
  → `c/w26/N/index.html`. The script's docstring explains every column.
  Pages stay `noindex` while a card's `status` is `draft` (or `unlisted`,
  for good: the pages are reached only by QR code, not linked from the
  site). The five are printed and in circulation (November 2026), all
  `unlisted`. Each card links to its Lectio Terra essay (`post`) once
  there is one: Paper Birch and Witch Hazel do; Orion and Snowy Owl are
  due before the solstice, Aurora about February. The Substack import
  links a waiting card to a new post on the same subject by itself and
  says so in its report.
- Each card's page ends with the letters form itself (the site's own,
  `subscribeForm()` in `shared.js`; no DFOS link) and a line on the days
  and the calendar (Ryan, 30 November 2026). Wherever the calendar is
  offered, its link goes to the site's own page, `calendar.html`, which
  offers both ways to pay (Stripe, and DFOS for those with a wallet;
  the site audit, 22 December 2026; before that, straight to DFOS).
- The cards carry no year, so the pages name the relevant December
  solstice: `postcards.js` updates it in the browser, and the build script
  writes the same line for readers without JavaScript. Both hold a table
  of published solstice times (2024–2035); keep them in step.
- Print files are made by Ryan in Affinity, not in this repo. What worked
  for the press PDF (Smartpress): PDF/X-4, CMYK U.S. Web Coated (SWOP) v2,
  0.125 in bleed, crop marks only, Rasterize: Nothing, 300 dpi images,
  text and QR codes in a K100 swatch (not rich black), QR codes opened and
  pasted as curves (in a picture frame Affinity rasterises them), at least
  3/16 in from the cut. The buyers' print-at-home PDF: RGB, sRGB, bleed
  and crop marks, JPEG 90%.
- Open: the back of the Orion card reads *Uranographia* "(1960)"; it
  should be 1690.

## Rights

- Ryan's standing decision (9 November 2026): Claude applies rights
  statements on its own judgment and brings him only questions and limit
  cases. Clear cases go straight in: the holding institution's own
  statement (its page as the basis), or the facts (published in the US
  before 1931, or abroad before 1931 by an author dead over 70 years →
  NoC-US; an explicit Creative Commons licence or public-domain mark →
  that URI). Each is still logged in the Rights review sheet as "applied
  by Claude <date>", so he can see it.
- Always Ryan's: permission from a living artist or rights holder, the
  excerpt-use rule for in-copyright texts (`rights.excerptUse`), whether
  a rights note stays public on the Sources page, and any case where the
  evidence conflicts. These go in the sheet as "needs Ryan: <question>",
  and he hears about them by email only when there are some.

## The review desk

- Each week's candidates (new readings and images, nominated by the
  weekly candidates task) are reviewed on the review desk, a private
  Claude artifact: https://claude.ai/artifact/JmjvhTBxkpjsudYL1mg1hw.
  Ryan reads one candidate at a time and chooses "add it", "not now" or
  "no", with a note. The page's database (collection `candidates`, one
  record per nomination, id `<proposed date>-NN`) holds them; sessions
  read and write it with the ArtifactData tool, and upload image
  previews with the Artifact tool (`asset: true`).
- The candidates Google Sheet stays the lasting copy. Each weekly run:
  1. Reads the desk's decisions (ArtifactData `list`) and copies each
     decided record into its Sheet row: "Ryan's decision" (`add`,
     `later` or `no`; `later` rows are nominated again in a later week)
     and Ryan's note after the Notes, marked "Ryan:". Only then acts on
     the approvals, as before, skipping any already added (an "Added
     as" in the Sheet, or `addedAs` on the desk record). Each piece it
     adds gets its new ID in both: the Sheet's "Added as" and
     `addedAs` on the desk record.
  1a. Brings back each "not now" (`later`) record whose `decidedAt` is
     three weeks old or more, or sooner when the week's nominations are
     for its condition (its `for`): the same record, not a new
     nomination, updated with `decision: null`, `returned: <today>` and
     `setAside: <its decidedAt>`, keeping Ryan's note. Its Sheet row's
     decision reads `later (back <today>)`. Counting what a condition
     still lacks, a returned piece counts as pending.
  2. Writes the new nominations to the Sheet, then puts them on the
     desk: save the new rows as JSON, run `python3 scripts/desk.py
     <rows.json> <scratch dir>` (records, previews, and the batch), upload
     the previews, set each one's id with `desk.py --preview`, and send
     the batch. Its docstring has the steps.
  2a. The days: first releases the built days Ryan has passed and fixes
     those he hasn't, then builds each approved day record not yet added,
     as "Day candidates" below says ("Building, review and release"), and
     reports the days built, fixed and released in the email, each built
     one with its preview link. Then puts day candidates on the desk. The first went on early,
     in a run of 13 November 2026 (days only): about five for Week 49's
     last three days (26–28 November, the Thanksgiving trial) and about
     ten for Week 50 (29 November – 5 December). From the 18 November run
     on, about ten for the next calendar week (`scripts/weeks.py`) that
     begins at least 10 days after the run and isn't yet full or on the
     desk. The pace (decided 13 November; brought forward 15 November, so
     the first weeks of the calendar are ready to share and sell in
     December): two such weeks a run from the 18 November run
     (Weeks 51 and 52 then, with 20 December, the solstice eve) through
     December, until the desk is about four weeks ahead (by the
     solstice, into mid-January), then one a week, keeping that lead; if
     two weeks' candidates are too many, alternate one and two. Day
     candidates never go in the Sheet. Essay candidates ride with them
     (Ryan, 16 November 2026): where a week's essay has no subject yet
     (its `essay-<date>` record on the desk), four or five of that week's
     day candidates are ones that could carry a whole essay, their
     nomination opening "Essay or day:", in the same form (one image and
     one reading to start him off), including sky and season subjects
     the iNaturalist list can't see (the Geminids peak about 13–14
     December, Week 52). Ryan takes one as the essay with "make this the
     week's essay instead"; the rest stay in the pool for the days. First
     for Weeks 51 and 52 in the 18 November run. The email says which weeks, how
     many candidates, and how many days each week still needs. (The
     trial's question of time is Ryan's: how long each week takes him
     to review and to see through the site, the calendar and the rest,
     not how fast a run finds candidates, so a run reports no timing of
     its own; Ryan, 13 November 2026.)
  3. If any desk read or write is refused or fails, carries on with the
     Sheet alone and says so in the email.
- Where a nominated piece comes from (Ryan's rule of thumb, 11 November
  2026): the Hours are global, the Seasons local and regional (New
  England, North America), the Weather a bit of both. A Weather
  nomination opens by saying which register it is. "Faithful:" is the
  weather as it falls in the Northeast, whoever made the piece
  (Twachtman's Connecticut brook for snowpack; Hiroshige's shower
  counts, since that rain falls here too). "Wry:" is the condition taken
  to its extreme as a knowing joke, like Muybridge for Transit
  (Bradford's Arctic sea ice for ice, O'Sullivan's Nevada dunes for
  parched; a tropical picture for humid would be one). Keep the two in
  balance for each condition: where it has one, nominate the other.
- Day candidates (`kind: "day"`, ids `<date>-dNN`) fill a coming week's
  days: each a subject in season that week in New England, with a line on
  why that week, not the season in general (Ryan, 22 November 2026): what
  peaks, arrives, ends or happens in those seven days (a sighting peak in
  `inat_week.py`, a meteor shower, a harvest or a count, the sun's
  turning), and a subject good all winter goes in only with a reason for
  its week, a proposed image and a proposed reading (the passage exactly as
  in its source), and the week's essay subject. Never copy them to the
  candidates Sheet or count them as nominations. Make them with
  `python3 scripts/desk.py --days <candidates.json> <scratch dir>` (its
  docstring has the fields), then previews and the batch as for
  nominations. Ryan chooses "Add to the week", "not now" or "no"; a week
  is done at six (Week 49, the trial, at three). Each approved day
  becomes a reading and an image (`shownIn: "days"`), a new `sp-`/`ph-`
  record if the subject has none (with its `gloss`, and for a phenomenon
  its second name, as `data/README.md` says), and a `days.json` record, on the day
  Ryan's note names (or the record's `proposedDay`, set at his word in a
  session), or else the first free day of the week after
  its first, which is the essay's; set `addedAs` to the `dy-` ID and `day` to its date
  (`MM-DD`). Where a day comes from
  follows the Seasons' rule: local and regional. Take the time to reach
  wide (Ryan, 13 November 2026): mix birds with plants, fungi, insects,
  mammals, weather, sky and the farm and kitchen; many voices, not one
  journal for the week; and some days eccentric, an odd object, a
  surprising text, a sideways way into the season. For now, no Thoreau
  (Ryan, 15 November 2026: constantly relevant and perfect, so give him
  a rest; the days already approved keep theirs). Images are cultural
  (Ryan, same day): historic, artistic, somehow strange or mediated
  (prints, plates, paintings, early photographs, specimens, objects),
  not straight contemporary field photographs, unless the photograph
  is itself strange or on an unusual medium. Lean away from birds,
  mammals and the beautiful naturalist page (Ryan, 21 November 2026):
  at most two birds and mammals together in a week's candidates, and
  at least three of each week's ten from other registers:
  contemporary art and art–science experiments, found text (labels,
  logs, almanacs, patents, instructions, records, the sea-ice bulletin),
  experimental poetry and nonfiction, philosophy. Tilt each week
  slightly more toward plants than animals (trees, shrubs, mosses,
  lichens, fungi, seeds and fruit; Ryan, 28 November 2026). Bring in more
  geology and landforms too (Ryan, 29 December 2026): bedrock, boulders,
  drumlins, bogs, barrier beaches, frost and ice at work on the ground; at
  least one in most weeks' ten. Each week's
  ten also includes at least one piece of philosophy in the public domain
  or under Creative Commons (older translations count), and at least one
  piece of contemporary science or art that can be used freely: US federal
  government work (NASA, NOAA, USGS, the Weather Service: public domain
  whatever its date) or a Creative Commons licence (Ryan, 29 November
  2026); the in-copyright contemporary pieces below are then the few
  worth asking for. Contemporary pieces
  are in copyright: nominate them anyway, a short passage or one image,
  with the rights marked "needs Ryan" (excerpt use, or the artist's
  permission), so he can choose which are worth asking for. The week's shortlist of
  what is in season can start from `python3 scripts/inat_week.py <week>`
  (iNaturalist sightings in New England, each species' share of the
  week against its share of the year).
- Building, review and release of the days (decided 14 November 2026):
  a day is built as a draft (`"draft": true` on its `days.json` record
  only; its reading and image are ordinary records, `shownIn: "days"`),
  so it stays off the Seasons page, `year.xml` and the calendar, which
  all skip drafts. Ryan looks at it on the live site,
  `seasons.html?day=MM-DD&preview` (`?preview` shows drafts on the
  Seasons page alone, marked "A draft for review"; the week's links keep
  it), from the desk: a built day comes back to his queue with that link
  and "Release it" / "Needs a fix" (`review`: `ok` or `fix`, with
  `reviewNote`). A run, or any session he asks, then releases the `ok`
  ones (removes `draft`, sets `released: <date>` on the desk record) and
  fixes the `fix` ones on the records, per the note, then sets `fixed:
  <date>` and clears `review` so the day comes back to him. Releasing is
  the push: the Calendar workflow rebuilds and commits the calendar on it and the
  Syndicate run adds the day to `year.xml` on its date. Subscribers see a
  released card from 14 days before its date (at once, if it is nearer), so
  cards can be released as early as they are ready; release only what he
  has passed, a few days ahead at least.
- The essays ahead (`kind: "essay"`, ids `essay-<publication date>`,
  fields `week`, `published`, `subject`, `planned`, `note`, `chosenAt`,
  `from`, `leadsSent`): the subject of each coming Sunday's Lectio Terra
  post (one a week, on its Sunday unless Ryan sets another day), shown
  at the foot of the desk, where Ryan sets or changes it (or
  takes a day candidate as the essay with "make this the week's essay
  instead"). The Monday leads task (trig_01SjVsateoeRdEPG91uRzxej)
  reads the next one for its subject and sets `leadsSent`. Each weekly
  run keeps a record for each of the next five weeks (`week` is the week
  the essay opens, `coming_day()`; adding a
  missing week's, on the Sunday before it, with an empty subject; never moving or changing
  one Ryan set), shows the week's
  essay on its day candidates, and says in the email which coming essays
  have no subject. It also copies the coming essays (publication date and
  subject, as on the desk; drop the weeks already past) into
  `calendar.essaysAhead` in `data/syndication.json`, for the calendar's
  placeholders, and does the same in any session where Ryan changes one. Never copy them to the Sheet or count them as
  candidates.
- The days ahead (Ryan, 15 November 2026): from the Sunday after
  Thanksgiving (29 November) Ryan's essay email lists the six days that
  follow its own in the book. Each Wednesday run's email opens with that list for the
  coming Sunday, ready to paste: one line a day (weekday and date, month
  first; the subject; "words" and the reading's author; "image" and the
  image's maker; "(not yet released)" on a draft, "—" for a day with no
  card), headed "The days ahead" with those days' own week as the site
  gives it ("The days ahead — Week 3 · January 4–10"; Ryan
  uses "the days ahead" all year, not "this week's days"). The week is
  the one that Sunday's essay opens: the essay on its first day, then the
  six cards (for the post of January 3, "Week 3 · January 4–10", the cards
  of January 5–10).
- Records with `kind: "season"` (ids `<date>-sNN`) are season-tag
  proposals for pieces already on the site, not nominations: never copy
  them to the Sheet or count them as candidates. Each run applies the
  decided ones: "Tag it" (`add`) sets the piece's (`piece`) `tags.seasons`
  to `seasons`, or to what Ryan's note says instead; "Leave untagged"
  (`no`) changes nothing. Then set `addedAs` to the piece's ID on the
  desk record, and push with the week's other changes.
- The page's own source can be fetched with the Artifact tool (`read`);
  republish to the same URL. Its records are never edited by hand except
  to fix a nomination's text; decisions are Ryan's.

## Working in the cloud container

- A start-up script (`.claude/hooks/session-start.sh`) runs as each
  session opens: it fast-forwards `main` (several sessions push to it),
  makes the no-sandbox Chrome wrapper and sets `CHROME` for
  `build_sources.py`, and installs Pillow and fontTools if missing. Still
  pull before pushing if the session has been open a while.
- Testing pages: `python3 -m http.server 8765` from the repo root (run it in
  the background), then Playwright with
  `executablePath: '/opt/pw-browsers/chromium'`. Run node with
  `LANG=C.UTF-8`, or downloads with non-ASCII names come out as
  "download". The headless browser can't
  play H.264 video. The DFOS client is fetched from the CDN only when a
  sign-in returns (`?jws=…&did=…`), not on an ordinary visit.
  Analytics (Google and Cloudflare) load only on earthlyhours.com, so local
  tests count nothing; keep it that way.
- Wikimedia needs a `User-Agent` header and rate-limits this container
  (HTTP 429). The API is often blocked; `Special:FilePath/<name>` and
  `index.php?title=File:<name>&action=raw` usually work with pauses between
  requests.
- `pkill -f <pattern>` matches its own command line and kills the shell
  (exit 144); stop background servers by task instead.

## Elsewhere

- Notes (Claude Docs): "Site Project Notes"
  (https://claude.ai/artifact/SQLVXud94FQLubXUV18179) is the front page:
  goals, to-dos, progress log, plans, and links to the other notes.
  "Metadata Standards" (https://claude.ai/artifact/TTG2XaCWGUvvAScCvBKGM9)
  holds the data collection's map, ID rule and open items; a bibliography
  review doc tracks citation questions. Record decisions and open items
  there, not on side branches or in a session's local files.
- The pages in folders (the essays, `lectio-terra/`, and the days,
  `days/`) carry `<base href="/">` and also write every link and image
  root-absolute (`rootify()` in `build_lectio_pages.py`, used by
  `build_days.py` too; Ryan, 6 December 2026): some crawlers and proxies
  ignore the base and stacked relative links onto the folder
  (`/lectio-terra/lectio-terra/sheet-moss`). `404.html` sends any such
  doubled address on to the page it meant.
- Rebuilt posts (since 3 November 2026, after the October trial): each
  post in `lectio-data.json` has a `body` listing its pieces
  (`scripts/build_post_manifests.py` makes the lists). Its page is built
  from them by `scripts/post_render.py` (run by `build_lectio_pages.py`),
  the one renderer of a post: verse, citations, footnotes and figures are
  written there. The Seasons page shows a post by fetching its page, so a
  change to how posts look shows there once the pages are rebuilt. The
  browser adds only the margin labels and numerals, the drawn rules, the
  lightbox and the video players (seasons.js).
