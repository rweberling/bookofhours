/* ══════════════════════════════════════════════════════════════
   THE SEASONS — seasons.html
   Both of the section's ways in live here: The Current Season (one
   species reading at a time, turn the page for another) and Wander
   the Seasons (the dial + every season's species cards, in a pane).
   Picking a card swaps the reading in place and closes the pane.

   Expects shared.js (season data, pick helpers, dial geometry,
   loadLectioData) and nav.js (syncWanderLock, openOverlayPane).
══════════════════════════════════════════════════════════════ */

// SEASON_LABELS, SEASON_KEYS and SEASON_RANGES come from shared.js.

let lectioSeasons = null;   // data/lectio-data.json's { spring: [...], ... }, once loaded
let season = null;          // the season whose readings are showing
let currentEntryId = null;

// A post's own page (lectio-terra/<name>/, built by scripts/build_lectio_pages.py)
// is this page with one post already written into it: its <body> names
// the post, and the address doesn't. It loads the list of posts only
// when a reader turns the page or opens Wander (see showPostPage()).
const POST_PAGE = document.body.dataset.entry
  ? { key: document.body.dataset.season, entryId: document.body.dataset.entry }
  : null;

// A day's own page (days/MM-DD/, built by scripts/build_days.py) is this
// page with one day's card and week already written into it: its <body>
// names the day. Only released days have one; a draft is shown here, on
// seasons.html?day=MM-DD&preview.
const DAY_PAGE = document.body.dataset.day || null;

// Where a post is read: its own page if it has one, else here.
function postAddress(key, entry) {
  return entry.page
    ? `/${entry.page}`
    : `seasons.html?season=${key}&entry=${encodeURIComponent(entry.id)}`;
}

function seasonFromURL() {
  const params = new URLSearchParams(window.location.search);
  const key = params.get('season');
  return {
    key: SEASON_KEYS.includes(key) ? key : currentSeason(),
    entryId: params.get('entry')
  };
}

/* ── The reading ──────────────────────────────────────────────── */

// The page's canonical address, for search engines. Opened at a reading's
// own address (?season=…&entry=…), that reading is the page; opened
// plain, or turned to another reading by the page buttons (which don't
// change the address), the page is seasons.html itself. Set from here,
// not fixed in the HTML, since a fixed one would claim every reading is
// the same page.
//
// A post's ID is neutral (lt-0001…); its old, Substack-derived ID is kept
// in entry.aliases, so earlier links still open it. Opened by an alias,
// the address bar is quietly updated to the post's own ID.
function isEntry(entry, id) {
  return !!id && (entry.id === id || (entry.aliases || []).includes(id));
}

function setSeasonCanonical(entry) {
  if (POST_PAGE) return;   // a post page's canonical link is its own, in the HTML
  const params = new URLSearchParams(window.location.search);
  const own = isEntry(entry, params.get('entry')) && params.get('season');
  if (own && params.get('entry') !== entry.id) {
    params.set('entry', entry.id);
    history.replaceState(history.state, '', `${window.location.pathname}?${params}${window.location.hash}`);
  }
  let link = document.querySelector('link[rel="canonical"]');
  if (!link) {
    link = document.createElement('link');
    link.rel = 'canonical';
    document.head.appendChild(link);
  }
  // A post with a page of its own is canonical there, not here.
  link.href = own
    ? (entry.page
      ? `https://earthlyhours.com/${entry.page}`
      : `https://earthlyhours.com/seasons.html?season=${encodeURIComponent(params.get('season'))}&entry=${encodeURIComponent(entry.id)}`)
    : 'https://earthlyhours.com/seasons.html';
}

// The line under the title: the subject's Latin (or other) name, a quiet
// link to its record page, where the name's gloss explains it. The gloss
// is also the link's tooltip. Without a record, the name stands alone.
function setLatinLine(subject, subjectId, fallback) {
  const el = document.getElementById('season-reading-latin');
  const text = (subject && (subject.scientific || subject.latin)) || fallback || '';
  el.textContent = '';
  el.hidden = !text;
  if (!text) return;
  if (!subjectId) { el.textContent = text; return; }
  const a = document.createElement('a');
  a.className = 'latin-link';
  a.href = `/id/${subjectId}/`;
  a.textContent = text;
  const gloss = subject && subject.gloss && subject.gloss.text;
  const plain = gloss ? gloss.replace(/<[^>]+>/g, '') : '';
  a.title = plain || `About ${subject && subject.name ? subject.name : 'the name'}`;
  el.appendChild(a);
}

function renderSeasonReading(entry) {
  leaveDay();
  currentEntryId = entry.id;

  // resolveSpeciesFields() is in shared.js, shared with the species cards below.
  const { species, latin, readings } = resolveSpeciesFields(entry);
  const credits = creditLine(readings);

  document.title = `Lectio Terra: ${species} — The Earthly Book of Hours`;
  setSeasonCanonical(entry);
  document.getElementById('season-reading-subtitle').textContent = season.subtitle;
  document.getElementById('season-reading-title').textContent = species;

  setLatinLine(entry.subjectRecord, entry.subject, latin);

  // Credits live in exactly one place (the dek, right under the title) —
  // the observation line below the body is for the publish date only, so
  // the two don't repeat the same names.
  document.getElementById('season-reading-dek').textContent = credits || `A seasonal reading from ${season.label}.`;
  document.getElementById('season-reading-observation').textContent = entry.published
    ? `Published ${longDate(entry.published)}`
    : `A species reading for ${season.label}.`;

  // The post itself is its own page's (lectio-terra/<name>/, built from the
  // records by scripts/build_lectio_pages.py), fetched and shown here.
  const body = document.getElementById('season-reading-body');
  const shown = entry.id;
  body.innerHTML = '';
  postBody(entry).then(html => {
    if (currentEntryId !== shown) return;   // another post was opened meanwhile
    body.innerHTML = html;
    finishPost(body, entry);
  }).catch(error => {
    if (currentEntryId !== shown) return;
    console.error(error);
    body.innerHTML = `<p>This reading could not be opened here. <a href="${escapeHTML(entry.page || '')}">Read it on its own page</a>.</p>`;
  });
}

// A post's text, from its own page: kept once fetched. That page writes its
// in-page links (footnotes) with its own address in front, as its <base>
// needs; here they're in-page again.
const postBodies = new Map();
function postBody(entry) {
  if (!entry.page) return Promise.reject(new Error(`${entry.id} has no page of its own.`));
  if (!postBodies.has(entry.page)) {
    postBodies.set(entry.page, fetch(entry.page)
      .then(response => {
        if (!response.ok) throw new Error(`Unable to load ${entry.page} (${response.status}).`);
        return response.text();
      })
      .then(text => {
        const page = new DOMParser().parseFromString(text, 'text/html');
        const post = page.getElementById('season-reading-body');
        if (!post) throw new Error(`${entry.page} has no post in it.`);
        // Written either way: relative, or root-absolute (rootify() in
        // build_lectio_pages.py).
        return post.innerHTML.split(`href="/${entry.page}#`).join('href="#')
          .split(`href="${entry.page}#`).join('href="#');
      })
      .catch(error => { postBodies.delete(entry.page); throw error; }));
  }
  return postBodies.get(entry.page);
}

// What the page adds to a post once it's in place: play buttons for its
// videos and the margin labels for its parts and readings.
function finishPost(body, entry) {
  wireFigures(body);
  wireVideoEmbeds(body);
  markReadings(body, entry.readingLabels || []);
  ruleReadings(body);
  markParts(body);
  updateRunningHead();
}

// A post page: the post is already in the HTML, its images pointed at
// their web copies, and the few details the page still needs (its
// reading labels) are in #post-entry. The list of posts waits until
// it's wanted.
function showPostPage() {
  const entry = JSON.parse(document.getElementById('post-entry').textContent);
  currentEntryId = entry.id;
  setSeason(POST_PAGE.key);
  // The season and the essay's own day, as on a day's page.
  const [m, d] = (entry.day || '').split('-').map(Number);
  document.getElementById('season-reading-subtitle').textContent =
    m ? `${seasonName(entry.week || weekOf(m, d).week)} \u2726 ${dayWords(m, d)}` : season.subtitle;
  finishPost(document.getElementById('season-reading-body'), entry);
  showPostWeek(entry).catch(error => console.error(error));
}

// A post page whose week has released cards shows that week above it, as
// the Seasons page does on the essay's own day; turning the page then goes
// round the week. Weeks without cards (all before Thanksgiving 2026) are
// left as they were.
async function showPostWeek(entry) {
  const days = await loadDays();
  if (!days.length) return;
  await loadSeasons();
  const essay = Object.values(lectioSeasons).flat().find(e => e.id === entry.id);
  if (!essay || !essay.published) return;
  const key = essayDayKey(essay);
  const week = weekNumbered(essayWeek(essay), isLeapYear(new Date().getFullYear()));
  const dates = new Set(days.map(d => d.date));
  if (!week.days.some(d => dates.has(d.key))) return;
  await loadAhead();
  renderWeek(week, key, days, await loadSubjects());
}

/* ── The day ──────────────────────────────────────────────────────
   On a day with a card (data/days.json), the page opens on it: the
   day's subject, its image and its reading, with the week around it
   above: the week's Lectio Terra essay (essayWeek() in shared.js: often
   kept on the day before the week begins) and its seven days, each a
   link to its own card. Each released
   day has its own page, days/MM-DD/ (scripts/build_days.py), and an
   essay's day is its essay's page; seasons.html ("Today") and
   seasons.html?day=MM-DD go on to them (dayToShow()), and draw only a
   draft, with ?preview. A day without a card shows the season's essays
   as before. The weeks are counted from the winter solstice (weekOf()
   in shared.js).
────────────────────────────────────────────────────────────────── */
let currentDay = null;
// The week's pages while a day or an essay's day is showing: its days with
// a card, and its essay's day, in date order. Turning the page goes round
// them; null elsewhere.
let weekPages = null, weekPageKey = null, weekPageLinks = null;

function dayWords(month, day) {
  return `${MONTH_NAMES[month - 1]} ${day}`;
}

// Every post of the week (essayWeek()), in the order of the book's year;
// essays_of_week() in scripts/build_days.py keeps the same.
function essaysOfWeek(week) {
  return Object.values(lectioSeasons || {}).flat()
    .filter(e => e.published && essayWeek(e) === week.week)
    .sort((a, b) => yearPlace(essayDayKey(a)) - yearPlace(essayDayKey(b)));
}

// The essays in a week's strip: {MM-DD: {name, href, essay, week, own}},
// the week's own, and any other week's kept on one of its days (own:
// false): each published post on its day, and each coming essay
// (days/ahead.json, which leaves out the ones already published) on its
// placeholder page; not a day with a card. week_html() in
// scripts/build_days.py keeps the same.
function weekEssays(week, byDate) {
  const found = new Map();
  const keys = new Set(week.days.map(d => d.key));
  const kept = Object.values(lectioSeasons || {}).flat()
    .filter(e => e.published && keys.has(essayDayKey(e)));
  const add = (k, name, href, essay, n) => {
    if (!found.has(k) && !byDate.has(k)) found.set(k, { name, href, essay, week: n, own: n === week.week });
  };
  for (const essay of [...essaysOfWeek(week), ...kept]) {
    add(essayDayKey(essay), resolveSpeciesFields(essay).species,
      postAddress(essay.season || season.key, essay), essay, essayWeek(essay));
  }
  aheadDays.forEach((ahead, k) => {
    if (keys.has(k) || ahead.week === week.week) add(k, ahead.subject, `/days/${k}/`, null, ahead.week);
  });
  return found;
}

// The strip's days: the week's seven, with its own essay's day at the
// start where it is kept on the eve of the week it opens (Ryan, 29
// December 2026), or at the end where it came out late.
function weekStrip(week, essays) {
  const keys = new Set(week.days.map(d => d.key));
  const start = yearPlace(week.days[0].key);
  const before = [], after = [];
  [...essays].filter(([k, e]) => e.own && !keys.has(k)).sort((a, b) => a[0].localeCompare(b[0])).forEach(([k]) => {
    const [month, day] = k.split('-').map(Number);
    ((yearPlace(k) - start + 365) % 365 > 182 ? before : after).push({ month, day, key: k });
  });
  return [...before, ...week.days, ...after];
}

// Where a day is read: its own page once released, else (a draft) here
// with ?preview; an essay's day is its essay's page. ?preview is kept, so
// the week's drafts stay in view.
function dayHref(key, card, essay) {
  const preview = PREVIEW_DRAFTS ? '?preview' : '';
  if (card) return card.draft ? `/seasons.html?day=${key}&preview` : `/days/${key}/${preview}`;
  const post = postAddress(essay.season || (season && season.key) || currentSeason(), essay);
  return preview ? post + (post.includes('?') ? '&preview' : preview) : post;
}

// The card: the image, then the reading, set as a post sets them. The one
// markup for a day's card: scripts/build_days.py writes the same into each
// day's page (scripts/check_pages.js holds the two together).
function dayCardHTML(reading, image) {
  let html = '';
  if (image) {
    const src = image.file;
    const web = /^images\//.test(src)
      ? ` data-master="${escapeHTML(src)}" sizes="(max-width: 680px) 92vw, 640px" srcset="${WEB_WIDTHS.map(w => `${webVersion(src, w)} ${w}w`).join(', ')}" src="${webVersion(src, 1600)}"`
      : ` data-master="${escapeHTML(src)}" src="${escapeHTML(src)}"`;
    html += `<figure class="day-figure"><a target="_blank" href="${escapeHTML(src)}"><img alt="${escapeHTML(image.alt || '')}"${web}></a><figcaption id="day-caption">${image.caption || ''}${recordMark(image.id)}</figcaption></figure>`;
  }
  if (reading) {
    const verse = reading.display && reading.display.verse ? ' class="reading-verse"' : '';
    const citation = reading.citation ? reading.citation.display : '';
    html += `<ol class="day-reading"><li${verse} id="day-quote">${dayNoteRefs(readingHTML(reading))}</li></ol>`
      + (citation ? `<div class="reading-citation" id="day-attr">${citation}${recordMark(reading.id)}</div>` : '')
      + dayNotes(reading.footnotes);
  }
  return html;
}

// A day: on its own page, already written (the card, title and week), it
// is only made ready (the week redrawn, for ?preview's drafts, and the
// turning of its pages); a draft, shown here with ?preview, is drawn whole.
async function showDay(day, days) {
  // A day's own page names its keep card's makers itself (data-keep-names,
  // from build_days.py), so it needn't load the whole collection: that was
  // most of what Today and the day pages downloaded (the performance
  // review, 25 December 2026). A draft, drawn here, still loads it.
  const body = document.getElementById('season-reading-body');
  const written = DAY_PAGE && body.dataset.keepNames;
  const [collection, subjects] = await Promise.all([written ? null : loadCollection(), loadSubjects()]);
  const reading = collection && collection.readings.find(r => r.id === day.reading);
  const image = collection && collection.images.find(i => i.id === day.image);
  const subject = subjects.get(day.subject) || {};
  const [month, dayOfMonth] = day.date.split('-').map(Number);
  const week = weekOf(month, dayOfMonth, isLeapYear(new Date().getFullYear()));

  currentDay = Object.assign({}, day, {
    names: written ? JSON.parse(written) : [reading ? readingAuthor(reading) : '', ...imageCredit(image).keep]
  });
  currentEntryId = null;
  setSeason(week.season);
  renderWeek(week, day.date, days, subjects);
  if (!DAY_PAGE) {
    const when = dayWords(month, dayOfMonth);
    const name = subject.name || '';
    document.title = `${name ? `${when}: ${name}` : when} — The Earthly Book of Hours`;
    document.getElementById('season-reading-subtitle').textContent =
      `${seasonName(week.week)} ✦ ${when}`;
    document.getElementById('season-reading-title').textContent = name;
    setLatinLine(subject, day.subject);
    document.getElementById('season-reading-dek').textContent =
      day.draft ? 'A draft for review: not yet released' : '';
    document.getElementById('season-reading-observation').textContent = '';
    body.innerHTML = dayCardHTML(reading, image);
    wireFigures(body);
  }
  ruleReadings(body);
  ruleDay(body);
  updateRunningHead();
}

// Between a day's image and its reading, the short drawn rule a post sets
// between its readings (Ryan, 2 December 2026: the two ran together).
function ruleDay(body) {
  const figure = body.querySelector(':scope > figure.day-figure');
  const next = figure && figure.nextElementSibling;
  if (!next || !next.matches('ol.day-reading')) return;
  const rule = postRule(1201);
  rule.classList.add('day-rule');
  figure.after(rule);
}

// A day's own page: the lightbox at once, the rest once the days are in.
async function showDayPage() {
  wireFigures(document.getElementById('season-reading-body'));
  const [days] = await Promise.all([loadDays(), loadAhead()]);
  await loadSeasons();
  const day = days.find(d => d.date === DAY_PAGE);
  if (day) { await showDay(day, days); return; }
  // A coming essay's placeholder: its week, so "turn the page" goes
  // round the week's pages as on a day.
  if (aheadDays.has(DAY_PAGE)) {
    const [month, dayOfMonth] = DAY_PAGE.split('-').map(Number);
    const week = weekNumbered(aheadDays.get(DAY_PAGE).week || weekOf(month, dayOfMonth).week, isLeapYear(new Date().getFullYear()));
    renderWeek(week, DAY_PAGE, days, await loadSubjects());
  }
}

// A card's footnotes, set as a post's are (footnotes_html() in
// scripts/post_render.py): the reference a small raised number, the
// notes under a short rule after the citation, each linking back.
function dayNoteRefs(html) {
  return html.replace(/<a href="#footnote-(\d+)"[^>]*>\1<\/a>/g, (_, n) =>
    `<a class="footnote-ref" id="footnote-anchor-${n}" href="#footnote-${n}" aria-label="Note ${n}">${n}</a>`);
}
function dayNotes(notes) {
  if (!notes || !notes.length) return '';
  return '<aside class="footnotes" aria-label="Notes">' + notes.map(note => {
    const n = note.marker;
    const number = `<a class="footnote-number" href="#footnote-anchor-${n}" aria-label="Back to the text, note ${n}">${n}</a>`;
    const html = /^\s*<p>/.test(note.text) ? note.text : `<p>${note.text}</p>`;
    return html.replace(/^\s*<p>/, `<p class="footnote" id="footnote-${n}">${number}`);
  }).join('') + '</aside>';
}

// The week around a day, above it: its number and dates, its essay, and
// its days, each with its subject, the one showing marked. The essay's
// own day (its publication date) leads to the essay.
// A week's eighth day, noted on that day (Ryan, 20 December 2026);
// WEEK_NOTES in scripts/build_days.py keeps the same.
const WEEK_NOTES = {
  '12-20': 'The year\u2019s eve: Week 52\u2019s eighth day. Fifty-two weeks of seven leave one day over, and it falls here, before the year turns at the solstice.',
  '02-29': 'Leap day: Week 10\u2019s eighth day, kept once every four years.',
};

function renderWeek(week, currentKey, days, subjects) {
  const nav = document.getElementById('season-week');
  const byDate = new Map(days.map(d => [d.date, d]));
  // The week's essays (most weeks one): each published post on its day,
  // and each coming essay on its day's placeholder page (days/ahead.json).
  const essays = weekEssays(week, byDate);
  const essayName = e => e.name || 'This week\u2019s essay';
  // Red-letter days (Ryan, 22 December 2026): the essay days in rubric
  // red in the strip itself, as build_days.py writes them.
  const red = ' class="red-letter" title="The week\u2019s essay"';
  const strip = weekStrip(week, essays);
  const items = strip.map(d => {
    const card = byDate.get(d.key);
    const own = essays.get(d.key);
    const name = card ? (subjects.get(card.subject) || {}).name || ''
      : own ? (own.own ? essayName(own) : `Week ${own.week}\u2019s essay`) : '';
    const label = `<span class="season-week-date">${d.day}</span>${name ? ` <span class="season-week-subject">${escapeHTML(name)}</span>` : ''}`;
    if (d.key === currentKey) return `<li${own && own.own ? red : ''} aria-current="date">${label}</li>`;
    if (card) return `<li><a href="${escapeHTML(dayHref(d.key, card))}">${label}</a></li>`;
    if (own) return `<li${own.own ? red : ''}><a href="${escapeHTML(own.href)}">${label}</a></li>`;
    return `<li class="season-week-empty">${label}</li>`;
  }).join('');
  weekPages = strip.map(d => d.key).filter(k => byDate.has(k) || (essays.has(k) && essays.get(k).own));
  weekPageLinks = new Map(weekPages.map(k => [k, byDate.has(k) ? dayHref(k, byDate.get(k)) : essays.get(k).href]));
  weekPageKey = currentKey;
  if (weekPages.length > 1) document.getElementById('season-turn-part').hidden = false;
  nav.innerHTML = `<p class="season-week-head">${week.threshold ? 'The year\u2019s eve' : `Week ${week.week} · ${weekRangeWords(week)}`}</p>${WEEK_NOTES[currentKey] ? `<p class="season-week-note">${escapeHTML(WEEK_NOTES[currentKey])}</p>` : ''}<ol class="season-week-days">${items}</ol>`;
  nav.hidden = false;
}

// Leaving the day for an essay (turn the page, a species card): the
// week's header goes.
function leaveDay() {
  currentDay = null;
  weekPages = weekPageKey = weekPageLinks = null;
  const nav = document.getElementById('season-week');
  if (nav) { nav.hidden = true; nav.innerHTML = ''; }
}

// The day the page should open on: ?day=MM-DD, or today. A released
// day has its own page, and an essay's day its essay's, so the page goes
// on there ({ go }: the address, ?preview and #wander kept), as the links
// already out in the calendar, the year's feed and on Bluesky expect.
// Only a draft, with ?preview, is shown here ({ day, days }); a day with
// no card at all gives null, and the season's essays show as before.
// The coming essays (days/ahead.json, built by scripts/build_days.py from
// calendar.essaysAhead): each one's day has a placeholder page until the
// essay is published. Loaded with the days.
let aheadDays = new Map();
let aheadPromise = null;
function loadAhead() {
  if (!aheadPromise) {
    aheadPromise = fetch('/days/ahead.json')
      .then(response => (response.ok ? response.json() : []))
      .then(list => { aheadDays = new Map((Array.isArray(list) ? list : []).map(a => [a.date, { subject: a.subject || '', week: a.week }])); return aheadDays; })
      .catch(() => aheadDays);
  }
  return aheadPromise;
}

async function dayToShow() {
  const params = new URLSearchParams(window.location.search);
  if (params.get('season') || params.get('entry')) return null;
  const now = new Date();
  const key = params.get('day') || monthDayKey(now.getMonth() + 1, now.getDate());
  const [days] = await Promise.all([loadDays(), loadAhead()]);
  const day = days.find(d => d.date === key);
  const onward = href => ({ go: href + window.location.hash });
  if (day) return day.draft ? { day, days } : onward(dayHref(key, day));
  // The essay's own day, once the days have begun.
  if (days.length && /^\d\d-\d\d$/.test(key)) {
    const essay = Object.values(lectioSeasons || {}).flat().find(e => e.published && essayDayKey(e) === key);
    if (essay) return onward(dayHref(key, null, essay));
  }
  // A coming essay's day: its placeholder page.
  if (aheadDays.has(key)) return onward(`/days/${key}/`);
  return null;
}

// The list of posts, loaded on first use (at once on seasons.html; on a
// post page, when a reader turns the page).
async function loadSeasons() {
  if (!lectioSeasons) {
    lectioSeasons = (await loadLectioData()).seasons;
  }
  if (season && !season.entries) season.entries = lectioSeasons[season.key];
  return lectioSeasons;
}

/* ── The post's parts, named in the margin ────────────────────────
   A post is in parts, each under its own heading: Headnote, Readings,
   Supplementum (More, in early posts). On wide screens each part's
   heading moves into the left margin, beside the part: Headnote and
   Supplementum travel down with their text, as the reading numerals
   do; Readings travels too, with each reading's numeral held just
   beneath it in turn. On narrower screens the headings stay where they
   are, and the running head (below) names the part instead.
   Other headings inside a post are left alone.
────────────────────────────────────────────────────────────────── */
/* ── The running head (narrower screens) ─────────────────────────
   Where there's no margin, a slim line at the top of the screen names
   where you are in the post once you've scrolled into it, as a book's
   running head does: "Headnote", or "Readings · II · Vladimir
   Nabokov". It changes as each part and reading reaches the top, and
   hides above and below the post. On wide screens the margin labels
   do this job and the line stays hidden (CSS).
────────────────────────────────────────────────────────────────── */
const RUNNING_HEAD_LINE = 72;   // px from the top: what has passed this is "where you are"
let runningHead = null;

function updateRunningHead() {
  if (!runningHead) {
    runningHead = document.createElement('div');
    runningHead.className = 'running-head';
    runningHead.setAttribute('aria-hidden', 'true');   // the headings themselves are in the page
    document.body.appendChild(runningHead);
    let queued = false;
    const onScroll = () => {
      if (queued) return;
      queued = true;
      requestAnimationFrame(() => { queued = false; updateRunningHead(); });
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll);
  }
  const body = document.getElementById('season-reading-body');
  const passed = el => el.getBoundingClientRect().top < RUNNING_HEAD_LINE;
  const part = [...body.querySelectorAll('.post-part')].filter(passed).pop();
  const inPost = part && body.getBoundingClientRect().bottom > RUNNING_HEAD_LINE + 40;
  let text = '';
  if (inPost) {
    const heading = part.querySelector('.part-margin-label :is(h2, h3, h4)');
    text = heading ? heading.textContent.trim() : '';
    const reading = [...part.querySelectorAll('.reading')].filter(passed).pop();
    if (reading) {
      const label = reading.querySelector('.reading-margin-label');
      const bits = [...label.children].map(el => el.textContent.trim()).filter(Boolean);
      text += ' · ' + bits.slice(0, 2).join(' · ');   // numeral, and author if there is one
    }
  }
  if (text) runningHead.textContent = text;
  runningHead.classList.toggle('is-shown', !!text);
}

const POST_PARTS = /^\s*(headnote|readings|supplementum|more)\s*$/i;

function markParts(body) {
  const headings = [...body.children].filter(el => /^H[2-4]$/.test(el.tagName) && POST_PARTS.test(el.textContent));
  headings.forEach(heading => {
    const part = document.createElement('div');
    part.className = 'post-part';
    if (/readings/i.test(heading.textContent)) part.classList.add('post-part-readings');
    heading.before(part);
    // The part runs to the next part's heading.
    let node = heading.nextSibling;
    while (node && !headings.includes(node)) {
      const next = node.nextSibling;
      part.appendChild(node);
      node = next;
    }
    // A plain block, not an <aside>: it holds only the part's heading,
    // and a sidebar landmark inside the main text confuses screen readers.
    const margin = document.createElement('div');
    margin.className = 'part-margin';
    const label = document.createElement('div');
    label.className = 'part-margin-label';
    label.appendChild(heading);
    margin.appendChild(label);
    part.prepend(margin);
  });
}

/* ── The readings, marked in the margin ───────────────────────────
   Under a post's "Readings" heading, each reading arrives as a
   one-item list holding the passage, followed by its citation. Each
   gets a label in the margin: a numeral (I, II, III) and, where the
   post has them, the author and work from entry.readingLabels — one
   { author, work } per reading, in order, written by hand in
   data/lectio-data.json (import_substack.py leaves them alone unless the
   post is re-imported with --refresh). On wide screens the label sits
   in the left margin and travels down beside its passage; on narrower
   ones it sits just above it.

   The reading itself is left exactly as it came: the passage and its
   citation are only gathered into a <section> so the label can stay
   beside them.
────────────────────────────────────────────────────────────────── */
const ROMAN = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X'];
const READING_BLOCKS = new Set(['P', 'OL', 'UL', 'H2', 'H3', 'H4', 'FIGURE', 'HR', 'BLOCKQUOTE']);

/* ── Figures: click to see one large ──────────────────────────────
   Each figure's image is a link to its full-size master (for readers
   without JavaScript, and for a new tab). A plain click opens it in
   the lightbox instead, with its caption, without leaving the post.
────────────────────────────────────────────────────────────────── */
function wireFigures(body) {
  body.querySelectorAll('figure a').forEach(link => {
    const img = link.querySelector('img');
    if (!img) return;
    link.addEventListener('click', e => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
      e.preventDefault();
      const caption = link.closest('figure').querySelector('figcaption');
      openLightbox(img.dataset.master || img.getAttribute('src'), img.alt, caption ? caption.innerHTML : '');
    });
  });
}

/* ── Videos watched elsewhere: click to play ──────────────────────
   A video from YouTube sits in the post as a quiet card with its
   caption: nothing loads from YouTube until the reader presses play.
   Then the card becomes the player, from YouTube's privacy-enhanced
   address (youtube-nocookie.com). The caption keeps a plain link to the
   video for anyone who would rather watch it there.
────────────────────────────────────────────────────────────────── */
function wireVideoEmbeds(body) {
  body.querySelectorAll('.video-play[data-youtube]').forEach(button => {
    button.addEventListener('click', () => {
      const id = encodeURIComponent(button.dataset.youtube);
      const frame = document.createElement('iframe');
      frame.className = 'video-frame';
      frame.src = `https://www.youtube-nocookie.com/embed/${id}?autoplay=1&rel=0`;
      frame.title = button.getAttribute('aria-label').replace(/^Play the video: /, '');
      frame.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
      frame.allowFullscreen = true;
      frame.referrerPolicy = 'strict-origin-when-cross-origin';
      button.replaceWith(frame);
      frame.focus();
    });
  });
}

function markReadings(body, labels) {
  let inReadings = false;
  const lists = [];
  for (const el of body.children) {
    if (/^H[2-4]$/.test(el.tagName)) inReadings = /^\s*readings\s*$/i.test(el.textContent);
    else if (inReadings && el.tagName === 'OL') lists.push(el);
  }
  lists.forEach((list, i) => {
    const section = document.createElement('section');
    section.className = 'reading';
    list.before(section);
    // The passage, then its citation: everything up to the next block.
    let node = list;
    while (node && !(node !== list && node.nodeType === 1 && READING_BLOCKS.has(node.tagName))) {
      const next = node.nextSibling;
      section.appendChild(node);
      node = next;
    }
    const label = labels[i] || {};
    // A plain block, not an <aside>: it holds only the part's heading,
    // and a sidebar landmark inside the main text confuses screen readers.
    const margin = document.createElement('div');
    margin.className = 'reading-margin';
    margin.innerHTML = `<div class="reading-margin-label">
      <span class="reading-numeral">${ROMAN[i] || i + 1}</span>
      ${label.author ? `<span class="reading-author">${escapeHTML(label.author)}</span>` : ''}
      ${label.work ? `<span class="reading-work">${escapeHTML(label.work)}</span>` : ''}
    </div>`;
    section.prepend(margin);
  });
}

/* ── Rules between the parts and the readings ─────────────────────
   A short rule in the site's drawn hand (drawRule() in shared.js)
   before each part after the first (Readings, Supplementum; these carry
   the ◆, as the larger breaks), between
   one reading and the next (none before the Headnote, where one post had
   an <hr>), and in place of any other plain <hr> the
   post was imported with (most stood just before Readings, and become
   that part's rule). Placed between the sections, not inside them, so
   each reading's margin label still starts at its reading.
────────────────────────────────────────────────────────────────── */
// A part's rule carries the ◆; a rule between readings doesn't.
function postRule(seed, noon = false) {
  const svg = document.createElementNS(svgNS, 'svg');
  svg.setAttribute('class', 'drawn-rule post-rule');
  svg.setAttribute('viewBox', '0 0 220 24');
  svg.setAttribute('aria-hidden', 'true');
  drawRule(svg, 220, noon, seed);
  return svg;
}

function ruleReadings(body) {
  const parts = [...body.children].filter(el => /^H[2-4]$/.test(el.tagName) && POST_PARTS.test(el.textContent));
  // Nothing between the opening figure and the Headnote, as there's
  // nothing between the Supplementum and its closing one.
  if (parts[0] && parts[0].previousElementSibling && parts[0].previousElementSibling.tagName === 'HR') {
    parts[0].previousElementSibling.remove();
  }
  parts.slice(1).forEach((heading, i) => {
    const before = heading.previousElementSibling;
    if (before && before.tagName === 'HR') before.remove();
    heading.before(postRule(401 + i * 61, true));
  });
  // Each reading's citation follows its section, so the rule goes just
  // before every reading after the first.
  body.querySelectorAll('section.reading').forEach((reading, i) => {
    if (i > 0) reading.before(postRule(701 + i * 53));
  });
  body.querySelectorAll('hr').forEach((hr, i) => {
    hr.replaceWith(postRule(907 + i * 29));
  });
}

// "2026-07-14" -> "July 14, 2026". Read as UTC so the date doesn't slip
// back a day for readers west of Greenwich.
function longDate(isoDate) {
  const [y, m, d] = isoDate.split('-').map(Number);
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString('en-US',
    { timeZone: 'UTC', month: 'long', day: 'numeric', year: 'numeric' });
}

// On a post page, before the list of posts is loaded, the season has no
// entries yet (loadSeasons() fills them in).
function setSeason(key) {
  const entries = lectioSeasons ? lectioSeasons[key] : null;
  if (lectioSeasons && (!Array.isArray(entries) || !entries.length)) throw new Error(`No posts assigned to ${key}.`);
  // The emblem at the foot of the page is the season being read, which
  // may not be today's (Wander the Seasons).
  // (Only a decoration: if it's missing, say from an older cached
  // shared.js, the reading still opens.)
  const emblem = document.getElementById('season-emblem');
  if (emblem && typeof SEASON_EMBLEMS !== 'undefined') emblem.innerHTML = SEASON_EMBLEMS[key] || '';
  season = {
    key,
    label: SEASON_LABELS[key],
    subtitle: `${SEASON_LABELS[key]} ✦ ${SEASON_RANGES[key]}`,
    entries
  };
  // Only one post assigned to this season so far — a "turn the page" that
  // always lands back on the same reading reads as broken, not quiet, so
  // hide it until there's a second post to turn to; "keep this page"
  // stays. (A post page has it hidden in its HTML already.)
  if (entries) document.getElementById('season-turn-part').hidden = entries.length < 2;
}

// Shows a given entry (or a random one from that season, if the id is
// missing or unknown), switching seasons first if needed.
function showSeasonEntry(key, entryId) {
  if (!season || season.key !== key) setSeason(key);
  const entry = season.entries.find(e => isEntry(e, entryId)) || pick(season.entries);
  renderSeasonReading(entry);
}

// The button sits at the foot of the post, so the next post opens at its
// top, as a turned page does.
async function turnSeasonPage() {
  // On a day, or an essay's day: the week's next page, round to its first.
  if (weekPages && weekPages.length > 1) {
    const next = weekPages[(weekPages.indexOf(weekPageKey) + 1) % weekPages.length];
    window.location.href = weekPageLinks.get(next);
    return;
  }
  await loadSeasons();
  const next = pickExcluding(season.entries, entry => entry.id === currentEntryId);
  // A post page holds one post: the next one is read at its own address.
  if (POST_PAGE) { window.location.href = postAddress(season.key, next); return; }
  renderSeasonReading(next);
  window.scrollTo(0, 0);
}

/* ── Wander the Seasons: the dial ─────────────────────────────── */

// Center and arc radius are shared with the Hours dial (CX/CY/R_ARC in
// shared.js) — same wheel, different labels. The season names sit
// further out than the Hours dial's watch names (122 vs 110): they're
// larger and unrotated, and need clear space off the arc and its ticks.
const SEASON_R_LABEL = 122;
// Ticks start just clear of the band's outer edge (95, or 96.5 when the
// arc is active and widens to 17); the four season ticks run longer.
const SEASON_R_TICK_INNER = 98, SEASON_R_TICK = 101, SEASON_R_TICK_SEASON = 104;
// The quadrant axes stop short of the solstice and equinox names, which
// sit on them; the season ticks carry them on outside the band.
const SEASON_R_AXIS = 56;
// Solstice/equinox/cross-quarter marks sit inside the ring with room to
// spare off the active arc, each name curving along the ring inside it.
const SEASON_R_MARK = 74;
const SEASON_R_INNER_LABEL = 64.5;

// Quadrant order matches clock position: spring NE, summer NW,
// autumn SW mirrored to sit opposite spring, winter SE — arranged
// so the current season always renders in the same screen position
// as it would on a real yearly calendar face (spring at upper-right).
const SEASON_QUADRANTS = [
  { key: 'spring', startDeg: -90, endDeg: 0   },
  { key: 'summer', startDeg: 0,   endDeg: 90  },
  { key: 'autumn', startDeg: 90,  endDeg: 180 },
  { key: 'winter', startDeg: 180, endDeg: 270 }
];

/* ── The year's turning points ────────────────────────────────────
   Solstices and equinoxes named by season — spring equinox, summer
   solstice, and so on, matching the site's northern-hemisphere seasons,
   which open on them or within two days — and the four cross-quarter days at the true
   midpoints between them. No feast or festival names, on purpose, so
   the dial belongs to no one tradition. Dates come from Meeus's mean-equinox polynomials
   (Astronomical Algorithms, ch. 27, valid 2000–3000), which land within
   about ten minutes of the published times: plenty for a dial.
────────────────────────────────────────────────────────────────── */
const SOLSTICE_TERMS = {
  march:     [2451623.80984, 365242.37404,  0.05169, -0.00411, -0.00057],
  june:      [2451716.56767, 365241.62603,  0.00325,  0.00888, -0.00030],
  september: [2451810.21715, 365242.01767, -0.11575,  0.00337,  0.00078],
  december:  [2451900.05952, 365242.74049, -0.06223, -0.00823,  0.00032]
};

function solsticeDate(key, year) {
  const Y = (year - 2000) / 1000;
  const [a, b, c, d, e] = SOLSTICE_TERMS[key];
  const jde = a + b * Y + c * Y ** 2 + d * Y ** 3 + e * Y ** 4;
  return new Date((jde - 2440587.5) * 86400000);
}

// The dial's year runs from the first day of spring (top of the wheel, 22
// March, the start of Week 14) to the next.
const DIAL_STARTS = SEASON_QUADRANTS.map(q =>
  weekNumbered(SEASONS.find(s => s.key === q.key).weeks[0]).days[0]);

function dialYearOf(date) {
  const spring = new Date(date.getFullYear(), DIAL_STARTS[0].month - 1, DIAL_STARTS[0].day);
  return date >= spring ? date.getFullYear() : date.getFullYear() - 1;
}

// The day each season of a dial year opens, and the next year's spring.
function dialStarts(dialYear) {
  return [...DIAL_STARTS.map(d => new Date(dialYear, d.month - 1, d.day)),
    new Date(dialYear + 1, DIAL_STARTS[0].month - 1, DIAL_STARTS[0].day)];
}

// Each season fills exactly its quadrant (they run 91 or 92 days). The
// spring equinox, a day or two before the dial's year, falls just before
// its top.
function dialDeg(date, dialYear) {
  const starts = dialStarts(dialYear);
  let q = 3;
  while (q > 0 && date < starts[q]) q--;
  return -90 + 90 * (q + (date - starts[q]) / (starts[q + 1] - starts[q]));
}

// Every marker falling within one dial year, in order.
function turningPoints(dialYear) {
  const quarters = [
    { name: 'spring equinox',  date: solsticeDate('march', dialYear) },
    { name: 'summer solstice', date: solsticeDate('june', dialYear) },
    { name: 'autumn equinox',  date: solsticeDate('september', dialYear) },
    { name: 'winter solstice', date: solsticeDate('december', dialYear) },
    { name: 'spring equinox',  date: solsticeDate('march', dialYear + 1) }
  ];
  const points = [];
  for (let i = 0; i < 4; i++) {
    points.push({ ...quarters[i], kind: 'quarter' });
    points.push({
      name: 'cross-quarter', kind: 'cross',
      date: new Date((quarters[i].date.getTime() + quarters[i + 1].date.getTime()) / 2)
    });
  }
  return points;
}

// Whole calendar days between two dates, in local time.
function daysBetween(a, b) {
  const day = d => Date.UTC(d.getFullYear(), d.getMonth(), d.getDate());
  return Math.round((day(b) - day(a)) / 86400000);
}

const DIAL_DATE_FORMAT = new Intl.DateTimeFormat(undefined, { day: 'numeric', month: 'long' });

// "October 17 · 24 days since the autumn equinox · 65 days to the winter
// solstice": where today sits between the solstices and equinoxes. The
// cross-quarters are only named on the day itself; the legend explains
// their marks.
function turningPointCaption(now = new Date()) {
  const year = dialYearOf(now);
  const points = [...turningPoints(year - 1), ...turningPoints(year), ...turningPoints(year + 1)];
  const quarters = points.filter(p => p.kind === 'quarter');
  const plural = n => `${n} day${n === 1 ? '' : 's'}`;
  const date = DIAL_DATE_FORMAT.format(now);
  const today = points.find(p => daysBetween(now, p.date) === 0);
  const next = quarters.find(p => p.date > now && daysBetween(now, p.date) > 0);
  if (today && today.kind === 'quarter') return `${date} · Today is the ${today.name}`;
  const previous = [...quarters].reverse().find(p => p.date < now);
  if (today) return `${date} · A cross-quarter day, midway between the ${previous.name} and the ${next.name}`;
  return `${date} · ${plural(daysBetween(previous.date, now))} since the ${previous.name} · ${plural(daysBetween(now, next.date))} to the ${next.name}`;
}

function buildSeasonDial() {
  const svg = document.getElementById('season-dial');
  svg.innerHTML = '';

  const bgRing = document.createElementNS(svgNS, 'circle');
  bgRing.setAttribute('cx', CX); bgRing.setAttribute('cy', CY);
  bgRing.setAttribute('r', R_ARC);
  bgRing.setAttribute('fill', 'none');
  bgRing.setAttribute('stroke', 'currentColor');
  bgRing.setAttribute('stroke-width', '14');
  bgRing.setAttribute('opacity', '0.06');
  svg.appendChild(bgRing);

  const line1 = document.createElementNS(svgNS, 'line');
  line1.setAttribute('x1', CX); line1.setAttribute('y1', CY - SEASON_R_AXIS);
  line1.setAttribute('x2', CX); line1.setAttribute('y2', CY + SEASON_R_AXIS);
  line1.setAttribute('stroke', 'currentColor'); line1.setAttribute('stroke-width', '0.5'); line1.setAttribute('opacity', '0.15');
  svg.appendChild(line1);

  const line2 = document.createElementNS(svgNS, 'line');
  line2.setAttribute('x1', CX - SEASON_R_AXIS); line2.setAttribute('y1', CY);
  line2.setAttribute('x2', CX + SEASON_R_AXIS); line2.setAttribute('y2', CY);
  line2.setAttribute('stroke', 'currentColor'); line2.setAttribute('stroke-width', '0.5'); line2.setAttribute('opacity', '0.15');
  svg.appendChild(line2);

  SEASON_QUADRANTS.forEach(q => {
    const path = document.createElementNS(svgNS, 'path');
    path.setAttribute('d', arcPath(q.startDeg, q.endDeg, R_ARC));
    path.setAttribute('stroke', 'currentColor');
    path.setAttribute('fill', 'none');
    path.setAttribute('class', 'season-arc');
    path.setAttribute('data-season', q.key);
    svg.appendChild(path);

    const midDeg = (q.startDeg + q.endDeg) / 2;
    const lp = polarToXY(midDeg, SEASON_R_LABEL);
    const text = document.createElementNS(svgNS, 'text');
    text.setAttribute('x', lp.x);
    text.setAttribute('y', lp.y);
    text.setAttribute('class', 'season-label');
    text.setAttribute('data-season', q.key);
    text.textContent = SEASON_LABELS[q.key].toUpperCase();
    svg.appendChild(text);
  });

  // Month ticks, like the Hours dial's hour ticks; the four longer ones, on
  // the days the seasons open, carry the quadrant lines on past the band.
  const now = new Date();
  const year = dialYearOf(now);
  const ticks = [
    ...Array.from({ length: 12 }, (_, m) => ({ date: new Date(year, 3 + m, 1), isSeason: false })),
    ...dialStarts(year).slice(0, 4).map(date => ({ date, isSeason: true }))
  ];
  for (const { date, isSeason } of ticks) {
    const deg = dialDeg(date, year);
    const p1 = polarToXY(deg, SEASON_R_TICK_INNER);
    const p2 = polarToXY(deg, isSeason ? SEASON_R_TICK_SEASON : SEASON_R_TICK);
    const tick = document.createElementNS(svgNS, 'line');
    tick.setAttribute('x1', p1.x); tick.setAttribute('y1', p1.y);
    tick.setAttribute('x2', p2.x); tick.setAttribute('y2', p2.y);
    tick.setAttribute('stroke', 'currentColor');
    tick.setAttribute('stroke-width', isSeason ? '0.75' : '0.5');
    tick.setAttribute('stroke-linecap', 'round');
    tick.setAttribute('opacity', isSeason ? '0.3' : '0.18');
    svg.appendChild(tick);
  }

  // Solstices, equinoxes and cross-quarters: a mark just inside the arc,
  // the solstices and equinoxes with their name curving along the ring
  // inside it, clear of the season names outside. The ring says only
  // "Equinox"/"Solstice" — its quadrant already names the season — while
  // the hover title keeps the full name and date. Cross-quarters are a
  // bare dot, explained in the legend under the dial.
  const defs = document.createElementNS(svgNS, 'defs');
  svg.appendChild(defs);
  turningPoints(year).forEach((point, i) => {
    const deg = dialDeg(point.date, year);
    const g = document.createElementNS(svgNS, 'g');
    g.setAttribute('class', `turning-point turning-point-${point.kind}`);
    const title = document.createElementNS(svgNS, 'title');
    const titleName = point.kind === 'cross' ? 'Cross-quarter day' : point.name.charAt(0).toUpperCase() + point.name.slice(1);
    title.textContent = `${titleName} · ${DIAL_DATE_FORMAT.format(point.date)}`;
    g.appendChild(title);

    const m = polarToXY(deg, SEASON_R_MARK);
    const mark = document.createElementNS(svgNS, point.kind === 'quarter' ? 'rect' : 'circle');
    if (point.kind === 'quarter') {
      mark.setAttribute('x', m.x - 1.9); mark.setAttribute('y', m.y - 1.9);
      mark.setAttribute('width', 3.8); mark.setAttribute('height', 3.8);
      mark.setAttribute('transform', `rotate(${deg + 45}, ${m.x}, ${m.y})`);
    } else {
      mark.setAttribute('cx', m.x); mark.setAttribute('cy', m.y); mark.setAttribute('r', 1.4);
    }
    g.appendChild(mark);

    if (point.kind === 'cross') { svg.appendChild(g); return; }

    // Names follow the ring on a textPath: clockwise on the upper half
    // (letters' tops outward), counter-clockwise on the lower so they
    // stay upright (tops inward). The baseline is offset by a third of
    // the font size either way so the letters, not the baseline, sit
    // centred on SEASON_R_INNER_LABEL.
    const lower = deg > 0 && deg < 180;
    const fontSize = 7.4;
    const r = SEASON_R_INNER_LABEL + (lower ? 1 : -1) * fontSize / 3;
    const a = polarToXY(lower ? deg + 60 : deg - 60, r);
    const b = polarToXY(lower ? deg - 60 : deg + 60, r);
    const path = document.createElementNS(svgNS, 'path');
    path.setAttribute('id', `turning-point-path-${i}`);
    path.setAttribute('d', `M ${a.x} ${a.y} A ${r} ${r} 0 0 ${lower ? 0 : 1} ${b.x} ${b.y}`);
    defs.appendChild(path);

    const text = document.createElementNS(svgNS, 'text');
    text.setAttribute('class', 'turning-point-label');
    text.setAttribute('font-size', fontSize);
    const textPath = document.createElementNS(svgNS, 'textPath');
    textPath.setAttribute('href', `#turning-point-path-${i}`);
    textPath.setAttribute('startOffset', '50%');
    textPath.textContent = point.name.split(' ')[1].replace(/^./, c => c.toUpperCase());
    text.appendChild(textPath);
    g.appendChild(text);
    svg.appendChild(g);
  });

  // Today, as a star on the arc — the Hours dial's "now" mark.
  const nowPoint = polarToXY(dialDeg(now, year), R_ARC);
  const nowStar = document.createElementNS(svgNS, 'text');
  nowStar.setAttribute('x', nowPoint.x); nowStar.setAttribute('y', nowPoint.y);
  nowStar.setAttribute('class', 'dial-now');
  nowStar.textContent = '✦';
  const nowTitle = document.createElementNS(svgNS, 'title');
  nowTitle.textContent = `Today · ${DIAL_DATE_FORMAT.format(now)}`;
  nowStar.appendChild(nowTitle);
  svg.appendChild(nowStar);

  const caption = document.getElementById('season-dial-caption');
  if (caption) caption.textContent = turningPointCaption(now);

  const centerDot = document.createElementNS(svgNS, 'circle');
  centerDot.setAttribute('cx', CX); centerDot.setAttribute('cy', CY);
  centerDot.setAttribute('r', '3');
  centerDot.setAttribute('fill', 'currentColor'); centerDot.setAttribute('opacity', '0.35');
  svg.appendChild(centerDot);
}

function setSeasonDialActive(seasonKey) {
  document.querySelectorAll('.season-arc').forEach(el => {
    el.classList.toggle('active', el.dataset.season === seasonKey);
  });
  document.querySelectorAll('.season-label').forEach(el => {
    el.classList.toggle('active', el.dataset.season === seasonKey);
  });
}

/* ── Wander the Seasons: the species cards ────────────────────── */

// The grid always shows all four seasons stacked (see .species-grid in
// css/styles.css), starting from the season it is now and running on
// through the year — in October: autumn, winter, spring, summer. Built
// once per page load.
let speciesGridBuilt = false;
async function buildSpeciesGrid() {
  if (speciesGridBuilt) return;
  speciesGridBuilt = true;
  const grid = document.getElementById('species-grid');
  grid.innerHTML = '';
  let importedSeasons = null;
  try {
    const data = await loadLectioData();
    importedSeasons = data.seasons;
  } catch (error) {
    console.error(error);
    grid.innerHTML = '<p class="empty-note">The species could not be opened. Please return soon.</p>';
    speciesGridBuilt = false;
    return;
  }

  // Each card names its writers ("words") and the makers of its figures
  // ("images"), read from the image records its body lists (imageCredit:
  // the maker, or else the book, paper or holder it comes from); no
  // images line where there is none.
  const collection = await loadCollection();
  const imageMakers = new Map(collection.images.map(i => [i.id, [imageCredit(i).text].filter(Boolean)]));
  const figureMakers = entry => {
    const names = [];
    for (const part of entry.body || []) {
      for (const n of (part.image && imageMakers.get(part.image)) || []) if (!names.includes(n)) names.push(n);
    }
    return names;
  };

  const first = SEASON_KEYS.indexOf(currentSeason());
  const yearFromNow = [...SEASON_KEYS.slice(first), ...SEASON_KEYS.slice(0, first)];
  yearFromNow.forEach(key => {
    const group = document.createElement('section');
    group.className = 'species-season-section';
    group.dataset.season = key;

    const heading = document.createElement('h3');
    heading.className = 'species-season-heading';
    heading.textContent = SEASON_LABELS[key];
    group.appendChild(heading);

    const entryGrid = document.createElement('div');
    entryGrid.className = 'species-season-grid';
    // In the order of the book's year, from the season's first week.
    const place = e => {
      const [m, d] = (e.published ? essayDayKey(e) : '12-20').split('-').map(Number);
      return (dayOfYear(m, d) - dayOfYear(WEEK_ONE.month, WEEK_ONE.day) + 365) % 365;
    };
    const entries = (importedSeasons[key] || []).slice().sort((a, b) => place(a) - place(b));
    entries.forEach(entry => {
      const card = document.createElement('a');
      card.className = 'species-card';
      // A post with a page of its own is a plain link to it. (Opening it
      // in place would mean putting its address in the bar while this
      // page's relative links still point from here.)
      card.href = postAddress(key, entry);

      // A post without one (not yet built) opens right here, in place;
      // the link stays a real link so a new-tab/cmd-click still works.
      card.addEventListener('click', e => {
        if (POST_PAGE || entry.page || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
        e.preventDefault();
        // Remember which reading was showing (it may have been reached
        // by turning pages, which the URL doesn't record), so Back
        // returns to it rather than to a fresh random pick.
        history.replaceState({ season: season.key, entry: currentEntryId }, '', window.location.href);
        showSeasonEntry(key, entry.id);
        history.pushState({ season: key, entry: entry.id }, '', card.href);
        closeOverlayPane(document.getElementById('season-pane'));
        window.scrollTo(0, 0);
      });

      const { species, latin, readings } = resolveSpeciesFields(entry);

      if (entry.images && entry.images[0]) {
        const thumb = document.createElement('img');
        thumb.className = 'species-thumb';
        setWebImage(thumb, entry.images[0].src, '240px', [800]);
        thumb.alt = entry.images[0].alt || species;
        thumb.loading = 'lazy';
        card.appendChild(thumb);
      }

      const common = document.createElement('span');
      common.className = 'species-common';
      common.textContent = species;
      card.appendChild(common);

      if (latin) {
        const latinEl = document.createElement('span');
        latinEl.className = 'species-latin';
        latinEl.textContent = latin;
        card.appendChild(latinEl);
      }

      if (imageMakers) {
        const lines = [['words', readings], ['images', figureMakers(entry)]];
        for (const [label, names] of lines) {
          if (!names.length) continue;
          const credit = document.createElement('span');
          credit.className = 'species-credit';
          credit.innerHTML = `<span class="credit-label">${label}</span> ${escapeHTML(names.join(' \u00b7 '))}`;
          card.appendChild(credit);
        }
      } else if (readings.length) {
        const credit = document.createElement('span');
        credit.className = 'species-credit';
        credit.textContent = creditLine(readings);
        card.appendChild(credit);
      }

      entryGrid.appendChild(card);
    });
    group.appendChild(entryGrid);
    grid.appendChild(group);
  });
}

/* ── Wander the Seasons: the days ─────────────────────────────── */

// Under the dial's key: the calendar's line (shared.js), then This Week
// (its seven days, one line each: the card's subject, or the week's
// essay; Ryan, 23 November 2026), then The Essays, with the sign-in lock under that
// heading when the gate is on. (No dots on the dial for the days: Ryan,
// 23 November 2026.) Built once per page load.
let paneDaysBuilt = false;
async function buildPaneDays() {
  if (paneDaysBuilt) return;
  paneDaysBuilt = true;
  const [days, subjects] = await Promise.all([loadDays(), loadSubjects(), loadAhead()]);
  await loadSeasons();
  const now = new Date();

  // This week: the week of the day showing (a coming essay's placeholder
  // included), else today's.
  const key = weekPageKey || DAY_PAGE || monthDayKey(now.getMonth() + 1, now.getDate());
  const [km, kd] = key.split('-').map(Number);
  const leap = isLeapYear(now.getFullYear());
  // On an essay's own day, the week it opens, as its page shows.
  const opens = aheadDays.has(key) ? aheadDays.get(key).week
    : (e => e && essayWeek(e))(Object.values(lectioSeasons).flat().find(e => e.published && essayDayKey(e) === key));
  const week = opens && !days.some(d => d.date === key) ? weekNumbered(opens, leap) : weekOf(km, kd, leap);
  const byDate = new Map(days.map(d => [d.date, d]));
  // The week's essays, published or coming (days/ahead.json), as in the
  // week strip.
  const essays = weekEssays(week, byDate);
  const rows = weekStrip(week, essays).map(d => {
    const card = byDate.get(d.key);
    const own = essays.get(d.key);
    const here = d.key === key;
    const whose = own && !own.own ? `Week ${own.week}\u2019s essay` : 'The week\u2019s essay';
    let what = '<span class="pane-day-none" aria-hidden="true">\u00b7</span>';
    if (card) {
      what = `<a href="${escapeHTML(dayHref(d.key, card))}">${escapeHTML((subjects.get(card.subject) || {}).name || '')}</a>`;
    } else if (own && own.essay) {
      what = `<a href="${escapeHTML(dayHref(d.key, null, own.essay))}"><em>${whose}:</em> ${escapeHTML(own.name)}</a>`;
    } else if (own) {
      what = `<a href="${escapeHTML(own.href)}"><em>${whose}${own.name ? ':' : ', to come'}</em>${own.name ? ` ${escapeHTML(own.name)}` : ''}</a>`;
    }
    return `<li${here ? ' aria-current="date"' : ''}><span class="pane-day-date">${MONTH_NAMES[d.month - 1]} ${d.day}</span><span class="pane-day-what">${here ? '<span class="pane-day-here" aria-hidden="true">\u2726</span> ' : ''}${what}</span></li>`;
  }).join('');
  const section = document.createElement('section');
  section.className = 'pane-week';
  section.innerHTML = `<h3 class="species-season-heading">This Week</h3>
    <p class="pane-week-head">${week.threshold ? 'The year\u2019s eve' : `Week ${week.week} \u00b7 ${weekRangeWords(week)}`}</p>
    <ol class="pane-week-days">${rows}</ol>`;
  const essaysHeading = document.createElement('h3');
  essaysHeading.className = 'species-season-heading pane-essays-heading';
  essaysHeading.textContent = 'The Essays';
  const grid = document.getElementById('species-grid');
  (grid.wanderLock || grid).before(section, essaysHeading);
}

/* ── Wander the Seasons: the pane ─────────────────────────────── */

// Opens on the season currently being read, so the dial and subheading
// match the page behind the pane.
function openSeasonPane() {
  const pane = document.getElementById('season-pane');
  if (!document.querySelector('.season-arc')) buildSeasonDial();
  const key = season ? season.key : currentSeason();
  document.getElementById('season-subheading').textContent =
    'One species or phenomenon for each day of the year, and an essay for each week.';
  setSeasonDialActive(key);
  buildSpeciesGrid();
  buildPaneDays();
  // Open to everyone; with the DFOS gate on, the species cards wait
  // for sign-in (nav.js).
  syncWanderLock(document.getElementById('species-grid'), 'season');
  openOverlayPane(pane);
}

// Name kept distinct from nav.js's openWanderIfHashed() (the Hours
// deep-link) — both are globals, and the later script would win.
function openWanderSeasonsIfHashed() {
  if (window.location.hash !== '#wander') return;
  history.replaceState(null, '', window.location.pathname + window.location.search);
  openSeasonPane();
}

window.addEventListener('dfossignin', e => {
  if (e.detail && e.detail.intent === 'season') openSeasonPane();
});

/* ── Init ─────────────────────────────────────────────────────── */

async function initialiseSeason() {
  document.getElementById('season-turn-page').addEventListener('click', turnSeasonPage);

  // DOMContentLoaded (this runs from it, below), not script load: the
  // DFOS gate needs dfos-siwd.js, a module, to have run first. On
  // seasons.html, not until it's known the page stays (dayToShow()), so a
  // #wander bound for a day's page goes there with it.
  if (POST_PAGE || DAY_PAGE) openWanderSeasonsIfHashed();
  window.addEventListener('hashchange', openWanderSeasonsIfHashed);
  // On this page the menu's Wander item is a button (see nav.js).
  const wanderButton = document.getElementById('season-wander-open');
  if (wanderButton) wanderButton.addEventListener('click', openSeasonPane);
  // So is the season's name over the reading, whose dial it opens on.
  document.getElementById('season-reading-subtitle').addEventListener('click', openSeasonPane);
  // And the reading's title, as the watch's name opens Wander the Hours.
  document.getElementById('season-reading-title').addEventListener('click', openSeasonPane);
  // And the season's emblem at the foot of the reading.
  document.getElementById('season-emblem-open').addEventListener('click', openSeasonPane);

  if (POST_PAGE) {
    showPostPage();
    return;
  }
  if (DAY_PAGE) {
    showDayPage().catch(error => console.error(error));
    return;
  }

  try {
    const params0 = new URLSearchParams(window.location.search);
    // The quick way on (days/forward.json, built by build_days.py): a date
    // with a page of its own goes there before anything else loads, as
    // every Wander the Seasons link and old "Today" link pass through
    // here. Anything else (a draft, ?preview, a day with no page) takes
    // the long way below.
    if (!params0.has('season') && !params0.has('entry') && !params0.has('preview')) {
      const now = new Date();
      const key = params0.get('day') || monthDayKey(now.getMonth() + 1, now.getDate());
      const forward = await fetch('/days/forward.json').then(r => (r.ok ? r.json() : {})).catch(() => ({}));
      if (forward[key]) {
        window.location.replace(forward[key] + window.location.hash);
        return;
      }
    }
    lectioSeasons = (await loadLectioData()).seasons;
    const today = await dayToShow();
    if (today && today.go) {
      window.location.replace(today.go);
      return;
    }
    if (today && today.day) {
      await showDay(today.day, today.days);
    } else if (!params0.has('season') && !params0.has('entry') && window.location.hash !== '#wander') {
      // A day with no card yet: its season's page (The Current Season,
      // scripts/build_seasons.py), at the day's line.
      const asked = params0.get('day');
      const now = new Date();
      const [m, d] = asked && /^\d\d-\d\d$/.test(asked) ? asked.split('-').map(Number) : [now.getMonth() + 1, now.getDate()];
      window.location.replace(`/seasons/${weekOf(m, d).season}/#d-${monthDayKey(m, d)}`);
      return;
    } else {
      const { key, entryId } = seasonFromURL();
      showSeasonEntry(key, entryId);
    }
  } catch (error) {
    document.getElementById('season-reading-body').innerHTML = '<p>The seasonal reading could not be opened. Please return soon.</p>';
    console.error(error);
    return;
  }
  openWanderSeasonsIfHashed();

  // Back/forward between readings opened from the species cards.
  // popstate also fires for the in-page #wander link, which carries no
  // state and leaves the season unchanged — the reading behind the pane
  // stays put.
  window.addEventListener('popstate', e => {
    const { key, entryId } = e.state
      ? { key: e.state.season, entryId: e.state.entry }
      : seasonFromURL();
    // Back to the page as first opened, on a day: the day again.
    if (!e.state) {
      dayToShow().then(today => {
        if (today && today.go) { window.location.replace(today.go); return; }
        if (today && today.day) { showDay(today.day, today.days); return; }
        if (!currentDay && key === season.key && (!entryId || entryId === currentEntryId)) return;
        showSeasonEntry(key, entryId);
      });
      return;
    }
    if (!currentDay && key === season.key && (!entryId || entryId === currentEntryId)) return;
    showSeasonEntry(key, entryId);
  });
}

window.addEventListener('DOMContentLoaded', initialiseSeason);

// What "keep this page" (keep.js) keeps: the post's species, its first
// figure and the opening of its headnote, and the post's own address
// (its page under lectio-terra/ where it has one). Print is the whole
// post, as the page prints it; the iPhone home-screen app, which can't
// print, isn't offered it (a whole post is too long to draw as a PDF).
function keepPageData() {
  // A day keeps as the Hours do: its image above, its reading below.
  if (currentDay) {
    const imageRec = document.querySelector('#season-reading-body .day-figure img');
    return {
      kind: 'hours',
      title: document.getElementById('season-reading-title').textContent.trim(),
      // The day's place in the year, under its name: "December 23 · Week 1".
      dateLine: (() => {
        const [m, d] = currentDay.date.split('-').map(Number);
        return `${MONTH_NAMES[m - 1]} ${d} · Week ${weekOf(m, d).week}`;
      })(),
      names: currentDay.names,
      path: currentDay.draft ? `/seasons.html?day=${currentDay.date}` : `/days/${currentDay.date}/`,
      print: () => window.print(),
      printPdf: false,
      imageMaster: imageRec ? imageRec.dataset.master : null,
      titleEl: document.getElementById('season-reading-title'),
      quoteEl: document.getElementById('day-quote'),
      attrEl: document.getElementById('day-attr'),
      captionEl: document.getElementById('day-caption')
    };
  }
  const body = document.getElementById('season-reading-body');
  const headnote = body.querySelector('.post-part:not(.post-part-readings)') || body;
  const opening = [...headnote.querySelectorAll('p')].find(p => p.textContent.trim().length > 40) || null;
  const figure = body.querySelector('img[data-master]');
  let path;
  if (POST_PAGE) {
    // On the home page the canonical address is the site's; the post's own
    // page is named on <body> (scripts/build_today.py).
    const canonical = document.querySelector('link[rel="canonical"]');
    path = document.body.dataset.home
      || (canonical ? new URL(canonical.href).pathname : window.location.pathname);
  } else if (document.body.dataset.home || DAY_PAGE) {
    // The home page, or a day page without a card (a coming essay's
    // placeholder): the page's own address.
    path = document.body.dataset.home || `/days/${DAY_PAGE}/`;
  } else {
    const entry = season && season.entries && season.entries.find(e => e.id === currentEntryId);
    path = entry && entry.page
      ? `/${entry.page}`
      : `/seasons.html?season=${encodeURIComponent(season ? season.key : '')}&entry=${encodeURIComponent(currentEntryId || '')}`;
  }
  const species = document.getElementById('season-reading-title').textContent.trim();
  return {
    kind: 'season',
    title: species,
    names: [],
    path,
    print: () => window.print(),
    printPdf: false,
    imageMaster: figure ? figure.dataset.master : null,
    headnoteEl: opening,
    species,
    latin: document.getElementById('season-reading-latin').textContent.trim(),
    subtitle: document.getElementById('season-reading-subtitle').textContent.trim(),
    dek: document.getElementById('season-reading-dek').textContent.trim()
  };
}
