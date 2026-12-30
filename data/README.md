# The Earthly Book of Hours: the collection

This folder holds the collection behind [earthlyhours.com](https://earthlyhours.com):
every reading, image and piece of writing the site shows, what each is
about, and where it comes from. The site reads these files directly; there
is no database and nothing generated in between.

## The files

| File | What it holds |
| --- | --- |
| `readings.json` | Readings: passages quoted from other writers, one record each (`r-`) |
| `images.json` | Images: plates, photographs, scans and the figures in the Lectio Terra posts (`i-`) |
| `editions.json` | Editions (`e-`): the books, articles and manuscripts the readings quote and the images come from, each written once and named by ID from the records that use it |
| `writing.json` | Writing: the site's own words, such as versicles, phenomenon lines, and the posts' headnotes, supplementa and notes (`w-`) |
| `lectio-data.json` | The Lectio Terra posts' records (`lt-`): title, season, subject, page, and `body`, the list of their pieces |
| `substack/` | Each post's text as it came from Substack, `<post id>.html`: the original, kept for reference and checks |
| `days.json` | The days (`dy-`): one card a date, each a subject with one reading and one image, shown on the Seasons page on its day |
| `species.json` | The species and other organisms the posts are about (`sp-`) |
| `phenomena.json` | The posts' subjects that aren't organisms, such as clouds or the Perseids (`ph-`) |
| `vocab.json` | The terms everything is tagged with: the eight hours, the four seasons, the twenty weather conditions, and the signs in the margin |
| `postcards.csv` | The postcards, one row each (`pc-`) |
| `syndication.json` | What `scripts/syndicate.py` posts to Bluesky: the account, the standard.site publication, the standing hashtags, the streams, and what was posted: each essay's records (`essays`) and the `log` of every post made (both written by the script); and `arena`, the Are.na channels and the block made for each figure (`scripts/arena.py`) |
| `site.json` | Site settings: `suggestedEditionUrl`, the pattern for suggested-edition links (`{isbn}` where the ISBN goes); and `place`, where the Seasons' year is kept (the Boston Basin, near the Charles River: its rounded coordinates, Wikidata IDs and EPA ecoregion levels), named in each post page's structured data |
| `retired-ids.json` | IDs that were published and then retired, so they're never issued again |
| `image-files.json` | Written by `scripts/build_images.py`: the web copies made of each image. Don't edit it |

## How a record is put together

Every record has an `id`, and most share a few fields:

- **`id`**: permanent and neutral, such as `r-0001`. An ID is fixed once it
  has been published or referred to. It never changes and is never reused,
  even if the record is corrected or retired. Older IDs it replaced are kept
  in `aliases`, so old links still work. The same ID is meant to resolve at
  `https://earthlyhours.com/id/<id>`, and as data at `id/<id>.json`: the
  record as stored, plus a `related` block that `build_records.py` derives
  (never stored) to spell out its links, each with its `@id` and name: a
  reading's or image's subjects (`about`, with the scientific name and
  Wikidata), its `edition`, its `post` or `day` (with the page's URL) and
  the pieces shown `alongside` it there; an edition's `citedBy`; a
  subject's `seasons`, `posts`, `days` and `records`. Each term in `vocab.json` has
  its page there too (`id/hush/`, `id/autumn/`): a watch or weather
  condition lists the records tagged with it; a season lists its species
  and phenomena (its essays' and day cards' subjects, in the order of its
  weeks).
- **`shownIn`**: where the site shows it, one place only: `hours`, `weather`,
  `seasons` (inside its Lectio Terra post) or `days` (on a day's card,
  named by a record in `days.json`).
- **`tags`**: what it's about. They only describe a piece; they never move it.
  `hours`, `seasons` and `weather` take terms from `vocab.json` (`void`,
  `autumn`, `fog`); `species` and `phenomena` take IDs from `species.json`
  and `phenomena.json`. A tag is a plain ID, or an object carrying one with
  a `basis` and a `note`: `{"id": "sp-0001", "basis": "thematic", "note":
  "…"}`. The `basis` says how the piece bears on the tag: `grounded` (it
  is about the thing itself), `thematic` (it is paired for its ideas) or
  `both`. A tag with no basis is unclassified, not assumed grounded. The
  notes are working notes for now; the pages don't show them, and read
  either form of tag alike.
- **Season tags** on Hours and Weather pieces lean the picks toward the
  season it is now (×3; `shared.js`), and only ever add weight. So a piece
  is tagged only when it shows or names something that belongs to one
  season: snow, frost, autumn leaves, a harvest, a named month, a seasonal
  custom or effect (Hiroshige's summer river platforms, Hokusai's red
  Fuji). Green trees under a clear sky, especially in a Mediterranean
  landscape, could be most of the year: leave those untagged, which keeps
  them at their ordinary weight all year. When unsure, leave it untagged.
  The seasons are the northern hemisphere's, by the solar weeks
  (`vocab.json`); in a season's last three weeks ("Late Autumn") the picks
  lean toward the next season's pieces too.
- **`lectio`**: for a piece copied from a Lectio Terra post, the post's ID
  and its place there (`{"post": "lt-0004", "place": 2}`: the post's second
  passage, or second figure).
- **`draft`**: `true` keeps a record in the file but off the site. `r-0035`
  is a draft kept as a template for new readings.

Then each kind has its own:

- **Readings**: `text` (lines joined by `<br>`, stanzas or paragraphs by
  `<br><br>`; a Lectio Terra passage of prose keeps the post's own paragraphs), `citation` (`display`, the line shown with the reading; and,
  where researched, a `bibliography` line and the `edition` it comes from),
  `title` (the work quoted: a poem, essay or chapter), `written` (when),
  `locator` (where in the edition, below),
  `suggestedEdition` (an edition to buy, recommended: its `isbn`, and a
  `note` where it differs from the one quoted, as a translation or an
  annotated edition does; the Sources page links it at Bookshop.org through
  `site.json`, and a display line that links the book there uses the same
  ISBN), `footnotes`, and
  `display` (`verse`, below; `weatherUnset` for the Weather page's reading
  when no weather is set; one also tagged with conditions is drawn for
  those as well).
- **Editions**: each edition is written once, in `editions.json` (a list
  in ID order), and a reading names the one it quotes by ID in
  `citation.edition` (`"edition": "e-0045"`), as an image from a printed
  volume does in its `edition` (since 11 December 2026, when 31 editions
  were copied onto two to four records each). Scripts never see the ID
  alone: `datafile.py`'s `load()` puts the whole edition in its place,
  one shared object for every record in that load that names it, and
  `save()` writes it back to `editions.json`, only where that load
  changed it, merged onto the file as it stands (so a script that ran
  for a while can't put back an edition someone else changed meanwhile;
  two different changes to one field stop the save). The pages join them
  the same way (`loadCollection()` in `shared.js`). An edition no record
  names is an error in `check_data.py`.
  The record always follows the edition actually quoted (Ryan, 16
  November 2026): its publisher, year and identifiers are that
  edition's, the one the passage was read in. A later or alternate
  edition is the reading's `suggestedEdition` (the edition to buy) or a
  `copy` link to explore, never the edition record; and where the scan a
  reading cites is a different book or printing from the one its record
  names, the record changes to the scan's (it is what was quoted), with
  a new `e-` ID if it is a different book.
  Each has a neutral, permanent ID, `e-0001`, like every other record. A
  new reading takes the next free number (`copy_lectio.py` gives one to
  each passage it copies). Two readings quoting the same edition (as the
  Hours and Dog Days quote Patrick's 1889 Heraclitus, `e-0017`) name the
  same edition. An
  edition one reading quotes inside another (`citation.quotes`) has its
  own. An image from a printed volume has an `edition` too, from the same
  series, shared with a reading quoting the same book (the Sugar Maple
  reading and figure share Crockett's pamphlet, `e-0042`); two volumes of
  one set are two editions.
- **What an edition holds**: what the site shows of it, and
  `identifiers` pointing to the authority records that hold the rest.
  What it shows: `type` (`book`, `article` or `manuscript`), `title`,
  `contributors`, `publisher`, `issued` (the edition's date) and
  `original-date` (when the work first appeared, if earlier); for an
  article, `container` (the journal), `volume` and `pages`; for a
  manuscript, `archive` (where it's held); `rights` and `rightsNote`, as
  for images. The `identifiers`, pointing to the
  records rather than copying them: `doi`; for a book `hathitrust` (its catalogue record), `oclc`
  (WorldCat), `lccn`, `openlibrary`, `isbn` (none before about 1970),
  `internetArchive`; and `wikidata` for the work. `python3
  scripts/link_editions.py [--write]` reads the identifiers off the cited
  copies (HathiTrust, Internet Archive, DOIs), and for an older book with
  no DOI the Biodiversity Heritage Library's (`10.5962/bhl.title.N`, found
  through Crossref when title and year agree), only ever adding, and lists
  records whose copies share a catalogue record, for a person to decide
  whether they're one edition. `python3 scripts/link_works.py [--write]`
  links an edition to its work on Wikidata: the one work by its linked
  author with the same main title (or, for an article, the item with its
  DOI), never an item for a single edition, copy or poem. `check_data.py` checks each identifier's
  form. Citations stay hand-written in the house style.
- **Links: the book, and the page.** Each link has one job. An edition
  says where to find the book as a whole: its `identifiers` lead to its
  catalogue records, so an edition stores a link of its own (in `links`)
  only where no catalogue has it, such as a text on Wikisource or a personal site, and then it is
  the text's front page. An edition never holds a link to one page, so
  every copy of it is the same. The reading or image says where in the
  book to look, as directly as a click can take a reader there:
  - A reading's `citation.locator`: `{"page": "230", "url": "…", "label":
    "HathiTrust"}`, the `label` naming the site, as the Sources page shows
    it. The `page` is the number printed in the book (a range, or ranges, as
    `"105–106, 107–108"`), and the `url` the most direct link to the
    passage: the scan opened at that page (the scan's own page number may
    differ, as scans count the cover and front matter). Where nothing
    links to the page (a Google Books result, a scan that can't open at a
    page), the `url` is the closest link there is and the `page` says
    where to turn; a print-only reading has a `page` and no `url`. The
    link in the reading's `display` line is its `locator.url`, or, where
    the reading recommends an edition, its Bookshop link (Auden's
    "Winds"); the locator is then still the reading's Source on the
    Sources page. A reading
    left without a link on purpose says why in `citation.unlinked` (Firbank's
    *Sorrow in Sunlight*: the only scans online are of the American
    edition, under a title that carries a slur), and no link is to be
    added. A reading
    cut from two places has a list, one locator for each (Frazer's
    *Golden Bough*, pp. 110–111 and 159), and a text it quotes
    (`citation.quotes`) has its own.
  - An image from a book (a plate or figure, with an `edition`) has a
    `locator` the same way: `{"page": "Plate XIX", "url": "…"}`, the
    plate or page as the book numbers it, and the scan opened there.
  - Any other image (a museum object, a photograph) keeps its cited link
    in `links`, marked `cited`: the object's own page at the institution.
    A caption may link elsewhere when that serves readers better (the
    cyanometer links to Wikipedia's article), but the cited link stays.
  A first appearance elsewhere is an edition's `original` link (Frost's
  "Birches" in the *Atlantic*, before *Mountain Interval*), and another
  copy of the whole book or article its `copy`.
- **People**: an edition's `contributors` (each `name`, `role`: author,
  translator, editor) and an image's `creator`. The collection gives
  people no IDs of its own beyond informal keys (`a-robert-ridgway`, the
  same on every copy of a person); its link out is `wikidata` (a QID),
  the hub of linked open data for people, leading on to VIAF, the Library
  of Congress and the rest. `python3 scripts/link_people.py [--write]`
  adds confident matches only (the name agreeing, initials included; a
  person born before the work and not dead a century before it; the only
  one who fits), and lists the rest with their candidates.
- **Verse**: a poem is marked `"display": {"verse": true}`, and the pages
  set it out a line at a time: a line too long for the page carries on
  under a hanging indent rather than passing for a new line. Its `text` is
  always in one form, whatever the source: lines joined by `<br>`, one
  `<br><br>` between stanzas, the poem's own indents as leading `&nbsp;`s
  (one per space), and no `<p>` tags or raw line breaks. A prose poem
  (Stein's *Tender Buttons*) is left as prose. To add a poem, paste it in
  any of these shapes and run `python3 scripts/verse.py <id> --write`
  (`--lines` when each paragraph is a line rather than a stanza): it sets
  the text out and the flag, and never changes the words, so a Lectio Terra
  copy still matches its post. `check_data.py` reports a poem not in the form.
- **Images**: `file`, `caption`, `alt` (what the image shows, for screen
  readers and as its alt text; the caption says what it is, and is the
  fallback where there's no `alt`), `display` (for a Lectio Terra figure:
  its `size` in the post, and `noCaption` or `unlabelled` where it has no
  caption or no "Fig." number; for a Weather image, `cardPosition`, the
  corner the reading's card sits in, clear of what matters in the
  picture: `top-left`, `top-right`, `bottom-left`, `bottom-right` or
  `bottom-center`; `weatherUnset`, as for readings), `link` (where a figure links, if not to
  itself), `bibliography`, `creator` (the maker, only where a source
  names one: on the work itself, in its caption or bibliography, or on
  the cited page; a list where there are several; never a guess),
  `credit` (where there's no `creator`: a short display credit set by
  hand, "The Tacoma Times", "Nasca artist(s)", "C. Mir et al."; not a
  claim of who made it), `title`, `date` (when the image
  was made, which for a plate may be before the edition it's cited from),
  `institution` (who holds it), `shelfmark` (its call number there, for
  a manuscript), `edition` and `locator` (for a plate or
  figure from a book, above: the book's title and publisher are the
  edition's), `partOf` (the larger work an image belongs to when that
  isn't a printed book: a manuscript, a print series), `links` (where the work was cited from: `cited`, and any
  `copy`), `furtherReading` (pages worth reading next, below),
  `source` (the exact file downloaded and when: `url`, `retrieved`),
  `pin` (for an open-rights image the Pinterest feed carries:
  `title`, what the picture is in the words people search for, under
  100 characters, "Bayberry: antique botanical engraving, 1820"; and
  `about`, one plain line on what it shows; `build_images_feed.py` adds
  where it links and the caption), `rights` (a
  [RightsStatements.org](https://rightsstatements.org) or Creative Commons
  URI) and `rightsNote` (a word on it, where the status needs one; with
  `"rightsNotePrivate": true` it's a working note, kept here but not
  shown on the site or in the record's JSON copy). A
  video figure has `"media": "video"`, its `file` an MP4, with a WebM
  `fallback` and a still `poster` shown before it plays; its `alt`
  describes the video. A YouTube figure (its `file` the YouTube address)
  shows no picture, only a play button named from its caption, so it
  takes no `alt`.
- **An image's credit as shown** (`imageCredit()` in `shared.js`, for the
  keep cards and the Seasons panes): its `creator`; else its `credit`;
  else the authors (else editors) of the book or article it comes from;
  else that journal or paper (`container`); else the holding
  `institution`. Three or more names show as "First et al." The data
  stays strict; only the display falls back.
- **Further reading** (`furtherReading`, a list): pages for a reader who
  wants more, each with its `kind` (`about`: on this work itself;
  `related`: on its subject, its maker or its context), `source` (who
  published it: "Royal Institution", "Wikipedia"), `title` (the piece's
  own title, where it has one), `note` (why it's worth reading, where the
  title doesn't say: "its catalogue entry, with the date and the series of
  four sky studies") and `url`. The three are kept apart so any page can
  set them out its own way; the Sources page writes them as one link:
  Royal Institution, "John Tyndall's blue sky apparatus".
- **Writing**: `kind` (`versicle`, `phenomenon`, `note`, `headnote` or
  `supplementum`), `text` (HTML), `place` (a phenomenon line's order within
  its hour), and `footnotes`.
- **Footnotes** belong to the piece their references are in: a list of
  `{"marker": 1, "text": "…"}`, each referred to in the piece's text.
- **Species**: `name`, `scientific` (name), `rank`, and their IDs in
  Wikidata (`wikidata`), GBIF (`gbif`) and iNaturalist (`inaturalist`). **Phenomena**: `name`, `latin`, and a Wikidata ID.
  Both carry `signs`, the marks shown in the margin of their pages: one to
  four IDs from the `signs` in `vocab.json`, at most one of them a place.

The vocabularies in `vocab.json`: each watch of the Hours with its
`label`, `startHour` and `endHour` (on the clock) and `subtitle`; each
season with its `weeks` (first and last); each weather condition with the `group` it sits
in on the Weather page (The Sky, What Falls, The Air, The Ground);
each sign in the margin with its `kind` (`place`, where a subject is found, or
`thread`, what runs through it) and `strokes`, the SVG path it is drawn with on
a 24-unit square. `days/signs.json` (built) lists the pages the signs lead to.

Dates follow [EDTF](https://www.loc.gov/standards/datetime/) (`1872~/1878~`
means "about 1872 to about 1878").

## The Lectio Terra posts

Readers see each post rebuilt from its records. On import, each post's
text as it came from Substack is kept in `substack/<post id>.html`, and
`scripts/copy_lectio.py` copies its passages, figures and writing into
records of their own in `readings.json`, `images.json` and `writing.json`.
It only ever adds new pieces, never changes one already copied, and reports
when an original and its records no longer match. A correction goes on the
record; correct the original too, so the two still match. Scripts read the
posts through `scripts/datafile.py` (`load('lectio-data')`), which puts
each original back on its post as `bodyHtml`.

A post's record holds its `id` (`lt-`), Substack's `postId`, `season`,
`title`, `subtitle`, `published` (first publication; its day in the book
is not stored: it is the first day of the week its title names),
`canonicalUrl` (on
Substack), `subject` (its `sp-` or `ph-` record), `readings` (the names
of the writers it pairs, in order) and, where the post itself labels them
differently, `readingLabels` (each `author` and `work` as shown), and
`images` (each figure's `src`, its `alt`, and `remoteSrc`, where Substack
served it). Posts not yet set in a season (Works in Progress) are listed
under `unassigned`; `generatedBy` and `generatedAt` say what last wrote
the file.

When a post has gone out on Bluesky, `scripts/syndicate.py` records it in
`syndication.json`, under `essays` and the post's ID: the `card` post
(`uri`, `cid`), its `reply` with more figures, and the post's
standard.site `document` record, whose address the post's page names in
its head. The `streams` say what goes out and when: `essay` (`since`),
`records`, `day` (the day's card each morning: `hour`, the hour of the
day it goes out from), `season` (Back in season: `days`, `minWeeks`;
off), `hour` (the hour's keep card: `readings`, `"open"` for open rights
only or `"all"`, `minDays`, and `hour` and `until`, the hours it goes
out between; without them, during its watch) and `weather` (the Weather page's card
for Boston's weather that day: `hour`, `until`, `readings`, `minDays`); the hour
and the weather take turns, day by day; `dryRun` on a stream keeps its posts to the run
summary. The `log` lists every post made (`date`, `stream`, `post`,
`uri`; Back in season's also its `excerpt`, an index into the post's
list, and the `figure` ID used as the card's picture; the hour's its
`watch`, `reading` and `image` in place of `post`; the day's the card's
`dy-` ID as `post`; the weather's its `conditions`, `reading` and
`image`), which is how the
streams avoid repeats. A post may also carry `syndication`: `hashtags`
for that essay and `excerpts` (each `from`, a record ID, and `text`, word
for word from it) for its Bluesky posts (`check_data.py` checks each is still word for word in its record). A species or phenomenon record's
`hashtags` are used for every post about it.

A species or phenomenon record may also carry a `gloss`: what its second
name (its `scientific` or `latin`, the line under the title on the
Seasons page) means and where it comes from, as `text` (a sentence or
two, which may use `<em>`) and an optional `source` (`label`, `url`).
The line under the title links to the subject's record page, which shows
the gloss under "About the name"; the gloss is also the link's tooltip.
A phenomenon's second name need not be Latin: it is the name from the
subject's own tradition where there is one (*Dioʹhe″ko*, *Shab-e Yaldā*),
else a real scientific or Latin term (*Nilas*, *Aequatio temporis*), else
a plain Latin coinage, which its gloss calls one (Ryan, 22–23 November 2026).

The figures on Are.na (`scripts/arena.py`) are kept under `arena`: `on`,
`user` (the account), `maxBlocks` (the most blocks the script will make;
the free plan allows 200 in all), `channels` and `blocks`. Each channel
has a key of the site's own (`umbrella`, `seasons` and the four seasons,
`hours` and the eight watches, `weather`), its Are.na `id`, `title` and
`slug`, its `description` (markdown, set on Are.na when it changes;
`descriptionSent` is the script's digest of the last one sent), and `in`,
the key of the channel it sits in. `blocks` holds, per
image ID, the block's `id`, its `channel` key and a `digest` of the title,
description and alt text sent, so a block is updated when its record
changes. Every image the site shows with open rights (NoC-US or a
public-domain mark) goes in one channel only, where the site shows it: an
essay's figure in its post's season, an Hours image in its watch, a
Weather image in The Weather.

The calendar (`scripts/build_calendar.py`) is set under `calendar`:
`start` (the first day a card can fall on), `description` (the
calendar's own line), `daysAhead` (how many days before its first date a
released card comes into the calendar; one already in it stays), `host`, and the Cloudflare `account`, KV
`namespace` and `key` it is uploaded to. Its private address is not kept
here.

Each post also has a `body`: its pieces in order (headings, figures,
passages, runs of its writing), which the Seasons page rebuilds the post
from. `scripts/build_post_manifests.py` makes these lists after an import,
and its opening describes each kind of piece (`heading`, `hr`, `image`,
`reading`, `writing`, with `blocks` and `figures`).

A post with a `page` (`"lectio-terra/sugar-maple/"`) has a page of its own at
that address, built by `scripts/build_lectio_pages.py`: the Seasons page
with the post written into the HTML, for readers and search engines that
don't run JavaScript. Like an ID, the address is fixed once published.

## Editing by hand

1. Find the record by its ID, or add a new one with the next free ID of its
   kind.
2. Write each fact once, on its own record. Other records name it by ID.
3. Run `python3 scripts/check_data.py`. It reports broken links, duplicate
   IDs, unknown tags and missing details, and says which pages need
   rebuilding (`--gaps` lists what each record still lacks).

## Rights

The collection's metadata (each record's citations, identifiers, people,
dates, tags, links and rights statements, and the selection and
arrangement of the records) is licensed under Creative Commons
Attribution-NonCommercial 4.0 (CC BY-NC 4.0): free to reuse for research,
teaching and other non-commercial work, with credit. Commercial use,
including training commercial AI systems, needs a licence, available on
request (hello@earthlyhours.com). [LICENSE.md](LICENSE.md) says exactly
what's covered and how to credit it.

Not covered, and © Ryan Weberling, all rights reserved, with the
permissions in the repository's [LICENSE](../LICENSE) (quoting short
passages with credit, linking, sharing screenshots, printing for personal,
devotional or classroom use): the writing in `writing.json` and the
Lectio Terra posts as written (`substack/`).

Works in the public domain that the collection quotes or reproduces stay in
the public domain; each image's `rights` field says which. Texts and images
credited to another person or institution keep their own terms; the
licence above doesn't extend to the quoted passages or the image files, so
a published dataset carries the metadata and only public-domain texts.

## The days

`days.json` holds the daily cards of the Seasons, a list of records like:

```json
{"id": "dy-0001", "date": "11-26", "subject": "sp-0029", "reading": "r-0128", "image": "i-0161"}
```

- **`date`**: the month and day, `"MM-DD"`, with no year: a card returns on
  the same date every year. One card a date.
- **`subject`**: the species or phenomenon of the day (`sp-` or `ph-`).
- **`reading`** and **`image`**: one each, ordinary records in
  `readings.json` and `images.json` with `"shownIn": "days"`, tagged with
  the subject like any other piece.
- Each released card has its own page, `days/MM-DD/`
  (`scripts/build_days.py`), the page readers see, with a share card
  (`days/MM-DD/card.jpg`), and a record page, `id/dy-0001/` (and
  `id/dy-0001.json`), written by `build_records.py`: its date and week,
  its subject, and its reading and image as their own record pages show
  them, naming the day's page as canonical. A draft has neither.
- **`draft`**: `true` keeps the card off the site, the year's feed and
  the calendar; `seasons.html?day=MM-DD&preview` shows it for review.

The weeks are fixed by date and counted from the winter solstice: Week 1
begins on 21 December and they run by sevens (Week 2 on 28 December, Week 3
on 4 January), 20 December is Week 52's eighth day, 29 February
joins Week 10, and each season is 13 weeks: Winter 1–13, Spring 14–26,
Summer 27–39, Autumn 40–52, the last three of each named "Late Winter"
and so on
(`scripts/weeks.py`, and the same rule in `shared.js`). On a day with a
card, the Seasons page opens on it, with the week around it: the week's
Lectio Terra essay and its days. An essay's week is the one its title names
("Week 2: …"; `essay_week()`, `essayWeek()`): a week is its essay, on its
first day, and the six days after it (Ryan, 29 December 2026).
The same days make the year's feed, `year.xml` (`scripts/build_year_feed.py`):
each day's card, and each essay on its own day, the last 14 days at a
time. An essay's day is the first of its week, whatever day it came out
on, the same every year (`essay_day()` in
`scripts/weeks.py`; the Seasons page and the calendar keep the same
rule): the book's year is fixed by date, though the weekday under it
drifts a day a year.

The images feed, `images.xml` (`scripts/build_images_feed.py`), carries
the open-rights pictures for Pinterest: each released day's image on its
date, and the essays' figures one a day from `imagesFeed.since` in
`syndication.json`, each linked to its page.
