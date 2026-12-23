const HOUR_NAMES = {
  spring: [
    "Midnight","The Middle Watch","Dead of Night",
    "Somnium","Soundings","Twilight",
    "Dawn","Insolation","Lift",
    "Prime","Tilt","Forenoon",
    "Noon","Zenith","Declension",
    "Lull","Deep Afternoon","The Golden Hour",
    "Sunset","Dusk","Eventide",
    "Tenebrae","Nocturne","Eleventh"
  ],
  summer: [
    "Midnight","The Middle Watch","Dead of Night",
    "Somnium","Twilight","Dawn",
    "Insolation","Lift","Prime",
    "Tilt","Late Morning","Forenoon",
    "Noon","Zenith","Zenith",
    "Declension","Lull","Deep Afternoon",
    "Early Evening","The Golden Hour","Sunset",
    "Dusk","Eventide","Eleventh"
  ],
  autumn: [
    "Midnight","The Middle Watch","Dead of Night",
    "Somnium","Soundings","Twilight",
    "Dawn","Insolation","Lift",
    "Prime","Tilt","Forenoon",
    "Noon","Zenith","Declension",
    "Lull","Deep Afternoon","The Golden Hour",
    "Sunset","Dusk","Eventide",
    "Tenebrae","Nocturne","Eleventh"
  ],
  winter: [
    "Midnight","The Middle Watch","Dead of Night",
    "Somnium","Somnium","Soundings",
    "Soundings", "Dawn","Lift",
    "Prime","Tilt","Forenoon",
    "Noon","Zenith","Declension",
    "The Golden Hour","Sunset","Dusk",
    "Eventide","Eventide","Flicker",
    "Tenebrae","Nocturne","Eleventh"
  ]
};

// Month names are MONTH_NAMES, in shared.js.

// The season emblems are SEASON_EMBLEMS, in shared.js.
  
// pick() / pickExcluding() now live in shared.js, loaded before
// this file — shared with seasons.js instead of duplicated here.

// pickAtmosphereAware() (picks leaning on the weather and the season,
// the same lean the Weather page uses) lives there too.

let lastQuoteText = null;
let lastImageSrc  = null;

// The first page of an hour is the "magic" one: picked leaning on the
// weather and the season (pickAtmosphereAware). Every turn of the page after
// that opens up the whole hour instead, drawing evenly from the pieces
// not yet shown on this visit, so a reader who keeps turning sees all of
// it before anything comes round again. Arriving at a different hour
// (the clock moving on, or wandering) starts a new visit.
let visitBlockName = null;
const shownThisVisit = { quotes: new Set(), images: new Set() };

function pickForVisit(items, shown, keyOf, lastKey, firstPage) {
  if (!items || items.length === 0) return null;
  let pick;
  if (firstPage) {
    pick = pickAtmosphereAware(items, item => keyOf(item) === lastKey);
  } else {
    let unseen = items.filter(item => !shown.has(keyOf(item)));
    if (unseen.length === 0) {
      // Seen the whole hour: start the round again, just not with the
      // piece already on the page.
      shown.clear();
      unseen = items.filter(item => keyOf(item) !== lastKey);
    }
    pick = pickExcluding(unseen, () => false) || pickExcluding(items, () => false);
  }
  shown.add(keyOf(pick));
  return pick;
}

function getSeason() {
  // The actual month-range logic lives in one place now: currentSeason()
  // in shared.js (loaded before this script). This wrapper exists
  // so every existing getSeason() call site in this file — and the
  // getSeason(now) call below, which, like the original, ignores its
  // argument — keeps working unchanged.
  return currentSeason();
}

// formatTime(), formatDate(), plainText() and escapeHTML() live in shared.js.

function phenomenaHTML(list) {
  if (!list || list.length === 0) return '';
  return list.map((p, i) =>
    p + (i < list.length - 1 ? '<span class="sep" aria-hidden="true">✦</span>' : '')
  ).join('');
}

function placeholderSVG(blockName) {
  return `<div class="image-placeholder">
    <svg width="44" height="44" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <circle cx="24" cy="24" r="20" stroke="currentColor" stroke-width="0.75" opacity="0.4"/>
      <path d="M24 8 L24 40 M8 24 L40 24" stroke="currentColor" stroke-width="0.5" opacity="0.3"/>
      <circle cx="24" cy="24" r="3" fill="currentColor" opacity="0.35"/>
    </svg>
    <span>${blockName}</span>
  </div>`;
}

function getBlockOverride() {
  const params = new URLSearchParams(window.location.search);
  const requested = params.get('block');
  return requested ? requested.toLowerCase() : null;
}

function blockForHour(blocks, h) {
  const override = getBlockOverride();
  if (override) {
    const match = blocks.find(b => b.cssClass === `block-${override}`);
    if (match) return match;
  }
  return blocks.find(b => h >= b.startHour && h < b.startHour + 3) || blocks[0];
}

let currentBlockName = null;
let currentQuote = null;   // the reading and image on the page now
let currentImage = null;
let lastRenderedHour = null;
let blocks = null;

// How long a hand-picked Wander-the-Hours block stays put before the
// 60s auto-render loop is allowed to snap it back to the real current
// hour. Long enough to actually read the block you picked without the
// clock yanking you back to "now" mid-read; short enough that an idle
// tab doesn't stay frozen on a stale hour indefinitely. Same shape as
// WEATHER_TTL_MS in atmosphere.js — a timed hold, not a manual toggle,
// so there's nothing for a pane-close/turn-the-page/etc. to forget to
// reset.
const WANDER_HOLD_MS = 10 * 60 * 1000;
let wanderHoldUntil = 0;
let wanderHour = null; // which hour selectWanderBlock() picked — "turn the page" reads this during the hold so it re-rolls that hour's content instead of jumping to real time

let lastRenderedSeason = null;

// watchHoursWords() ("9 pm to midnight") lives in shared.js, shared with sources.js.

// The time and date at the head of the page, and the season and moon at
// its foot, as of now. The time is left out while wandering, when the
// page shows another watch than now's.
function renderNow(now = new Date()) {
  document.getElementById('clock-time').textContent = formatTime(now);
  document.getElementById('clock-wrap').hidden = Date.now() < wanderHoldUntil;
  document.getElementById('date-long').textContent  = formatDate(now);
  document.getElementById('date-short').textContent = formatDateShort(now);
  document.getElementById('colophon-almanac').textContent =
    `${SEASON_LABELS[getSeason()]} ✦ ${moonPhase(now).name}`;
}

/* ── The band under the masthead ──────────────────────────────────
   The day laid flat as a line ruled by hand, midnight at each end: a
   hairline that swells and thins, a short tapering stroke where each
   watch begins, a curl at each end, as a scribe filled out a line, and
   the ◆ at noon. The watch on the page is laid on in gold and the ✦
   stands at the real time now, as on the Wander dial. The wobble comes
   from fixed seeds, so the hand is the same on every visit.
────────────────────────────────────────────────────────────────── */
const BAND_W = 420, BAND_Y = 22, BAND_X0 = 26, BAND_X1 = BAND_W - 26;
const bandX = h => BAND_X0 + h / 24 * (BAND_X1 - BAND_X0);

// seededRandom(), penStrokePath(), rulePath() and bandShape() are in shared.js, which
// draws the other rules on every page in the same hand.

// The fixed parts, drawn once.
function buildHoursBand(svg) {
  const y = BAND_Y, x0 = BAND_X0, x1 = BAND_X1;
  const rand = seededRandom(1387);
  bandShape(svg, 'path', { class: 'band-ink', d: rulePath(x0, x1, y, 1.3, rand) });
  for (let h = 3; h < 24; h += 3) {
    if (h === 12) continue;
    const len = 6 + rand() * 1.8, lean = (rand() - 0.5) * 1.6, cx = bandX(h);
    bandShape(svg, 'path', { class: 'band-ink',
      d: `M ${cx - 1.1} ${y + 0.6} L ${cx + lean - 0.15} ${y - len} L ${cx + lean + 0.15} ${y - len} L ${cx + 1.1} ${y + 0.6} Z` });
    bandShape(svg, 'path', { class: 'band-ink',
      d: `M ${cx - 0.9} ${y - 0.4} L ${cx - lean * 0.6} ${y + len * 0.6} L ${cx + 0.9} ${y - 0.4} Z` });
  }
  bandShape(svg, 'path', { class: 'band-watch' });
  const nx = bandX(12);
  bandShape(svg, 'path', { class: 'band-noon',
    d: `M ${nx} ${y - 4.2} L ${nx + 2.9} ${y} L ${nx} ${y + 4.2} L ${nx - 2.9} ${y} Z` });
  bandShape(svg, 'text', { class: 'band-now', y: y - 7, 'text-anchor': 'middle' }).textContent = '✦';
}

// The watch on the page in gold, and the ✦ at now.
function drawHoursBand(block, now = new Date()) {
  const button = document.getElementById('hours-band');
  if (!button || !block) return;
  const svg = button.querySelector('svg');
  if (!svg.firstChild) buildHoursBand(svg);
  svg.querySelector('.band-watch').setAttribute('d',
    penStrokePath(bandX(block.startHour) + 3, bandX(block.startHour + 3) - 3, BAND_Y, 3.2, seededRandom(97 + block.startHour)));
  svg.querySelector('.band-now').setAttribute('x', bandX(now.getHours() + now.getMinutes() / 60));
  button.setAttribute('aria-label', `${block.subtitle}, ${watchHoursWords(block)}. Open Wander the Hours`);
}

// The light on the watch from the reader's own sky (skyNow() in
// atmosphere.js): only on the real current watch, so a watch reached by
// wandering or turning the page shows in its own light; ?sky= forces it.
// Said in the subtitle too, so the changed light reads as meant.
const SKY_WORDS = {
  chorus: 'still dark', doldrums: 'already dark',
  hush: 'already light', convivium: 'still light', denouement: 'still light'
};
function syncSky(block) {
  const body = document.body;
  body.classList.remove('sky-dark', 'sky-light');
  const real = window.siteAtmosphere && window.siteAtmosphere.time;
  const forced = new URLSearchParams(window.location.search).has('sky');
  const skyClass = block && window.skyClassFor && (forced || block.key === real)
    ? window.skyClassFor(block.key) : null;
  if (skyClass) body.classList.add(skyClass);
  const words = document.getElementById('sky-words');
  if (words) words.innerHTML = skyClass
    ? `<span class="hour-sep" aria-hidden="true">✦</span>${SKY_WORDS[block.key]}` : '';
}

// Writes one block's content into the DOM — shared by render()'s regular
// tick and renderAtHour()'s hand-picked-hour view (Wander the Hours,
// "turn the page").
function applyBlockToDOM(blocksData, block, h) {
  blocksData.forEach(b => {
    if (b.cssClass) document.body.classList.remove(b.cssClass);
  });
  if (block.cssClass) document.body.classList.add(block.cssClass);

  const firstPage = block.name !== visitBlockName;
  if (firstPage) {
    visitBlockName = block.name;
    shownThisVisit.quotes.clear();
    shownThisVisit.images.clear();
  }
  // A shared link (?r=…&i=…) names the reading and image to open on.
  const shared = sharedPick && sharedPick.block === block ? sharedPick : null;
  sharedPick = null;
  if (shared && shared.quote) shownThisVisit.quotes.add(shared.quote.text);
  if (shared && shared.image) shownThisVisit.images.add(shared.image.src);
  const q   = (shared && shared.quote) || pickForVisit(block.quotes, shownThisVisit.quotes, item => item.text, lastQuoteText, firstPage) || { text: '', attr: '' };
  const img = (shared && shared.image) || pickForVisit(block.images, shownThisVisit.images, item => item.src, lastImageSrc, firstPage) || { src: null, caption: '' };
  currentQuote = q;
  currentImage = img;
  lastQuoteText = q.text;
  lastImageSrc  = img.src;

  // Only a decoration: an older cached shared.js has no recordMark.
  const markOf = id => (typeof recordMark === 'function' ? recordMark(id) : '');
  document.getElementById('block-subtitle').innerHTML =
    `${escapeHTML(block.subtitle || '')}<span class="hour-sep" aria-hidden="true">✦</span>${watchHoursWords(block)}<span id="sky-words"></span>`;
  syncSky(block);
  document.getElementById('block-name').textContent     = block.name;
  document.getElementById('hour-name').textContent      = HOUR_NAMES[getSeason()][h] || '';
  renderNow();
  drawHoursBand(block);
  document.getElementById('quote-text').innerHTML       = q.text;
  document.getElementById('quote-attr').innerHTML       = q.attr ? `— ${q.attr}${markOf(q.id)}` : '';
  document.getElementById('phenomena-list').innerHTML   = phenomenaHTML(block.phenomena);
  document.getElementById('versicle').innerHTML         = block.versicle || '';
  document.getElementById('image-caption').innerHTML    = img.caption ? `${img.caption}${markOf(img.id)}` : '';

  const inner = document.getElementById('image-inner');
  if (img.src) {
    const el = document.createElement('img');
    el.alt = img.alt || plainText(img.caption) || block.name;
    // The frame is at most 440px wide, less its padding, and narrower on phones.
    setWebImage(el, img.src, '(max-width: 480px) 85vw, 410px', [800, 1600]);
    inner.replaceChildren(el);
  } else {
    inner.innerHTML = placeholderSVG(block.name);
  }

  currentBlockName = block.name;
  syncWanderDial();
}

function render(blocksData, force) {
  const now   = new Date();
  // While a hold is on (wandering, or a shared link), a forced render
  // shows the held hour.
  const h     = Date.now() < wanderHoldUntil && wanderHour !== null ? wanderHour : now.getHours();
  const block = blockForHour(blocksData, h);

  renderNow(now);
  drawHoursBand(blocksData.find(b => b.name === currentBlockName) || block, now);

  // The emblem is a multi-path inline SVG — cheap to skip re-parsing on
  // every 60s tick when the season (changes ~4x/year) hasn't actually
  // moved since the last render.
  const season = getSeason(now);
  if (force || season !== lastRenderedSeason) {
    document.getElementById('season-emblem').innerHTML = SEASON_EMBLEMS[season];
    lastRenderedSeason = season;
  }

  renderWeatherLine();
  syncWanderDial();   // the real block may have moved on, even mid-hold
  syncSky(blocksData.find(b => b.name === currentBlockName) || block);   // the sky moves within a watch

  if (Date.now() < wanderHoldUntil && !force) return;
  
  if (block.name === currentBlockName && !force && h === lastRenderedHour) return;

  lastRenderedHour = h;
  const veil = document.getElementById('veil');

  function doUpdate() {
    applyBlockToDOM(blocksData, block, h);
  }

  if (force) {
    doUpdate();
  } else {
    veil.classList.add('active');
    setTimeout(() => {
      doUpdate();
      veil.classList.remove('active');
    }, 1200);
  }
}

function showError(msg, details = '') {
  const errorHTML = `
    <p class="load-error">
      ${msg}
      ${details ? `<div class="error-detail">${details}</div>` : ''}
      <button class="retry-button" onclick="location.reload()">Try Again</button>
    </p>
  `;
  document.querySelector('.page').innerHTML = errorHTML;
}

// The watches, built from the collection in data/ (loadCollection() and
// hoursView() in shared.js).
async function fetchWithRetry(retries = 3) {
  for (let attempt = 1; attempt <= retries; attempt++) {
    try {
      const data = hoursView(await loadCollection());
      if (!data.length) throw new Error('No hours found in data/vocab.json');
      return data;
    } catch (err) {
      console.error(`Attempt ${attempt}/${retries} failed:`, err.message);
      
      if (attempt === retries) {
        throw err;
      }
      
      const delayMs = Math.min(1000 * Math.pow(2, attempt - 1), 4000);
      await new Promise(r => setTimeout(r, delayMs));
    }
  }
}

/* ── Shared links ────────────────────────────────────────────────
   "keep this page" (keep.js) gives each page a link naming its reading
   and image by ID: /?r=r-0006&i=i-0006. Opening one shows that reading
   and image in their watch, held there as if wandered to (the clock
   comes back after WANDER_HOLD_MS); turning the page goes on in that
   watch. A reading in several watches opens in the one that also holds
   the image, now's if it can. An unknown ID is ignored. */
let sharedPick = null;

function sharedFromURL(blocksData) {
  const params = new URLSearchParams(window.location.search);
  const r = params.get('r'), i = params.get('i');
  if (!r && !i) return null;
  const has = (b, kind, id) => id && b[kind].some(x => x.id === id);
  let candidates = blocksData.filter(b => has(b, 'quotes', r) || has(b, 'images', i));
  if (!candidates.length) return null;
  const both = candidates.filter(b => has(b, 'quotes', r) && has(b, 'images', i));
  if (both.length) candidates = both;
  const nowBlock = blockForHour(blocksData, new Date().getHours());
  const block = candidates.includes(nowBlock) ? nowBlock : candidates[0];
  return {
    block,
    quote: block.quotes.find(x => x.id === r) || null,
    image: block.images.find(x => x.id === i) || null
  };
}

async function init() {
  try {
    blocks = await fetchWithRetry(3);

    sharedPick = sharedFromURL(blocks);
    if (sharedPick && sharedPick.block !== blockForHour(blocks, new Date().getHours())) {
      wanderHoldUntil = Date.now() + WANDER_HOLD_MS;
      wanderHour = sharedPick.block.startHour;
    }
    render(blocks, true);
    // nav.js (which defines it) loads after this script; the collection
    // can arrive first, so wait for the page's scripts to have all run.
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', () => openWanderIfHashed(), {once: true});
    } else {
      openWanderIfHashed();
    }
    blocksRef = blocks;
    
    // Shares atmosphere.js's one 60s heartbeat instead of running a second,
    // independently-scheduled setInterval doing the same "what time/season
    // is it now" work a few milliseconds apart.
    window.addEventListener('atmospheretick', () => render(blocks, false));
    window.addEventListener('atmospherechange', () =>
      syncSky(blocks.find(b => b.name === currentBlockName)));
    setTimeout(() => document.getElementById('reading-actions').classList.add('visible'), 5000);
  } catch (err) {
    showError(
      `Could not load the collection in <em>data/</em>.<br>
       ${err.message}<br><br>
       If you are working locally, run:<br>
       <code>python3 -m http.server 8000</code><br>
       then open <code>http://localhost:8000</code>`,
      `Error: ${err.message}`
    );
    
    console.error('Data fetch failed after retries:', err);
  }
}

init();

// The framed image, whole, in the lightbox (openLightbox() in shared.js).
document.getElementById('image-inner').addEventListener('click', () => {
  const img = document.querySelector('#image-inner img');
  if (!img) return;
  openLightbox(img.dataset.master || img.src, img.alt, document.getElementById('image-caption').innerHTML);
});

// CX/CY/R_ARC (dial center and arc radius) live in shared.js,
// shared with seasons.js's Wander the Seasons dial.
const R_TICK = 100;
const R_TICK_INNER = 96;
const R_LABEL = 110;

// Each watch's dial color is in HOURS, in shared.js.
  
function hourToAngleDeg(h) {
  return h * 15 - 90;
}

// A label set along the ring at angle deg and radius r, as the Seasons
// dial's turning points are: clockwise on the upper half (tops outward),
// counter-clockwise on the lower so it stays upright. Its arc goes into
// defs; the baseline is offset by a third of the font size so the
// letters, not the baseline, sit centred on r.
function ringText(defs, id, deg, r, fontSize, words) {
  const lower = deg > 0 && deg < 180;
  const rr = r + (lower ? 1 : -1) * fontSize / 3;
  const a = polarToXY(lower ? deg + 60 : deg - 60, rr);
  const b = polarToXY(lower ? deg - 60 : deg + 60, rr);
  const path = document.createElementNS(svgNS, 'path');
  path.setAttribute('id', id);
  path.setAttribute('d', `M ${a.x} ${a.y} A ${rr} ${rr} 0 0 ${lower ? 0 : 1} ${b.x} ${b.y}`);
  defs.appendChild(path);
  const text = document.createElementNS(svgNS, 'text');
  const textPath = document.createElementNS(svgNS, 'textPath');
  textPath.setAttribute('href', `#${id}`);
  textPath.setAttribute('startOffset', '50%');
  textPath.textContent = words;
  text.appendChild(textPath);
  return text;
}

// polarToXY() / arcPath() / svgNS live in shared.js too.

// The dial's own defs, for the label arcs (made on first use).
function dialDefs(svg) {
  let defs = svg.querySelector(':scope > defs');
  if (!defs) {
    defs = document.createElementNS(svgNS, 'defs');
    svg.insertBefore(defs, svg.firstChild);
  }
  return defs;
}

function buildDial(blocksData) {
  const svg = document.getElementById('wander-dial');

  const bgRing = document.createElementNS(svgNS, 'circle');
  bgRing.setAttribute('cx', CX); bgRing.setAttribute('cy', CY);
  bgRing.setAttribute('r', R_ARC);
  bgRing.setAttribute('fill', 'none');
  bgRing.setAttribute('stroke', 'currentColor');
  bgRing.setAttribute('stroke-width', '14');
  bgRing.setAttribute('opacity', '0.06');
  svg.insertBefore(bgRing, svg.firstChild);

  for (let i = 0; i < 24; i++) {
    const ang = hourToAngleDeg(i);
    const isBlock = i % 3 === 0;
    const p1 = polarToXY(ang, isBlock ? R_TICK_INNER - 2 : R_TICK_INNER + 1);
    const p2 = polarToXY(ang, isBlock ? R_TICK + 2 : R_TICK);
    const tick = document.createElementNS(svgNS, 'line');
    tick.setAttribute('x1', p1.x); tick.setAttribute('y1', p1.y);
    tick.setAttribute('x2', p2.x); tick.setAttribute('y2', p2.y);
    tick.setAttribute('stroke', 'currentColor');
    tick.setAttribute('stroke-width', isBlock ? '1' : '0.5');
    tick.setAttribute('opacity', isBlock ? '0.3' : '0.14');
    svg.insertBefore(tick, document.getElementById('dial-hand'));
  }

  blocksData.forEach((block, i) => {
    const color = (HOURS.find(hour => hour.key === block.key) || {}).color || '#888888';

    const path = document.createElementNS(svgNS, 'path');
    path.setAttribute('d', arcPath(hourToAngleDeg(block.startHour), hourToAngleDeg(block.startHour + 3), R_ARC));
    path.setAttribute('stroke', color);
    path.setAttribute('fill', 'none');
    path.setAttribute('class', 'dial-arc');
    path.setAttribute('data-block', block.name);
    svg.insertBefore(path, document.getElementById('dial-hand'));

    // Curved along the ring, turned upright on the lower half — as the
    // seasons dial's turning points and the sunrise/sunset labels are.
    const midAngle = hourToAngleDeg(block.startHour + 1.5);
    const text = ringText(dialDefs(svg), `dial-label-path-${i}`, midAngle, R_LABEL, 9, block.name.toUpperCase());
    text.setAttribute('class', 'dial-label');
    text.setAttribute('data-block', block.name);
    svg.insertBefore(text, document.getElementById('dial-hand'));
  });

    const nowDot = document.createElementNS(svgNS, 'text');
    nowDot.setAttribute('id', 'dial-now-dot');
    nowDot.setAttribute('class', 'dial-now');
    nowDot.textContent = '✦';
    svg.insertBefore(nowDot, document.getElementById('dial-hand'));
    updateDialNowDot();
    renderDialSky();
}

function updateDialNowDot() {
  const dot = document.getElementById('dial-now-dot');
  if (!dot) return;
  const now = new Date();
  const h = now.getHours() + now.getMinutes() / 60;
  const p = polarToXY(hourToAngleDeg(h), R_ARC);
  dot.setAttribute('x', p.x);
  dot.setAttribute('y', p.y);
}

/* ── The dial's sky: moon, daylight, caption ──────────────────────
   Three quiet layers on Wander the Hours, echoing the seasons dial's
   solstices and equinoxes:
     moon      — today's phase, drawn in the dial's empty center. Worked
                 out offline from a known new moon and the mean length of
                 the lunar month, so it needs no location. The real moon
                 wanders around that mean by up to most of a day, so a
                 phase can occasionally be named a day early or late —
                 fine for "full moon in 3 days", not for an almanac.
     daylight  — a full band inside the ring: gold from sunrise to
                 sunset, shadow through the night, and half an hour of
                 twilight at each end, with sunrise and sunset marked. Only once "look outside"
                 has run in this browser: atmosphere.js keeps its rounded
                 location and works out each day's times from it
                 (siteAtmosphere.sun).
     caption   — the time, the watch and how long until the next one.
     legend    — a key under it: the ✦ ("you are here"), the moon's
                 phase in words, and the daylight band's hours.
────────────────────────────────────────────────────────────────── */
const SYNODIC_MONTH = 29.530588853;                        // days
const REFERENCE_NEW_MOON = Date.UTC(2000, 0, 6, 18, 14);   // 6 Jan 2000, 18:14 UTC
const R_MOON = 15;   // the hand starts just outside it (index.html)
const R_NIGHT = 74, NIGHT_WIDTH = 7;   // just inside the watches' ring
const R_SUN_LABEL = 60;

function moonPhase(now = new Date()) {
  const days = (now.getTime() - REFERENCE_NEW_MOON) / 86400000;
  const age = ((days / SYNODIC_MONTH) % 1 + 1) % 1;       // 0 new → 0.5 full → 1 new
  const illumination = (1 - Math.cos(2 * Math.PI * age)) / 2;
  const day = 1 / SYNODIC_MONTH;                          // "on the day" window
  const name =
    age < day || age > 1 - day ? 'New moon'
    : age < 0.25 - day ? 'Waxing crescent'
    : age < 0.25 + day ? 'First quarter'
    : age < 0.5 - day ? 'Waxing gibbous'
    : age < 0.5 + day ? 'Full moon'
    : age < 0.75 - day ? 'Waning gibbous'
    : age < 0.75 + day ? 'Last quarter'
    : 'Waning crescent';
  return {
    age, illumination, name,
    daysToFull: ((0.5 - age + 1) % 1) * SYNODIC_MONTH,
    daysToNew: ((1 - age) % 1) * SYNODIC_MONTH
  };
}

// The lit part of the moon's disc: the bright limb (right side while
// waxing, left while waning) closed by the terminator, an ellipse whose
// width follows the phase — bulging toward the lit side as a crescent,
// away from it as a gibbous moon.
function moonLitPath(cx, cy, r, age) {
  const k = Math.cos(2 * Math.PI * age);   // 1 at new, −1 at full
  const rx = Math.abs(k) * r;
  const waxing = age < 0.5;
  const limbSweep = waxing ? 1 : 0;
  const terminatorSweep = waxing ? (k > 0 ? 0 : 1) : (k > 0 ? 1 : 0);
  return `M ${cx} ${cy - r} A ${r} ${r} 0 0 ${limbSweep} ${cx} ${cy + r} A ${rx} ${r} 0 0 ${terminatorSweep} ${cx} ${cy - r} Z`;
}

// Like arcPath(), but for spans over 180° too (a long winter night).
function longArcPath(startDeg, endDeg, r) {
  const p1 = polarToXY(startDeg, r), p2 = polarToXY(endDeg, r);
  return `M ${p1.x} ${p1.y} A ${r} ${r} 0 ${endDeg - startDeg > 180 ? 1 : 0} 1 ${p2.x} ${p2.y}`;
}

function hoursOf(date) {
  return date.getHours() + date.getMinutes() / 60;
}

function renderDialSky() {
  const svg = document.getElementById('wander-dial');
  if (!svg) return;
  const old = document.getElementById('dial-sky');
  if (old) old.remove();
  const sky = document.createElementNS(svgNS, 'g');
  sky.setAttribute('id', 'dial-sky');

  const sun = window.siteAtmosphere && window.siteAtmosphere.sun;
  const skyDefs = document.createElementNS(svgNS, 'defs');
  sky.appendChild(skyDefs);
  if (sun) {
    const set = hoursOf(sun.sunset), rise = hoursOf(sun.sunrise) + 24;
    const TWILIGHT = 0.5;
    const band = (from, to, cls) => {
      const path = document.createElementNS(svgNS, 'path');
      path.setAttribute('d', longArcPath(hourToAngleDeg(from), hourToAngleDeg(to), R_NIGHT));
      path.setAttribute('class', cls);
      path.setAttribute('stroke-width', NIGHT_WIDTH);
      sky.appendChild(path);
    };
    // A full inner circle, as on old astronomical clocks: day in gold,
    // night in shadow, and half an hour of twilight at each end between.
    band(rise - 24, set, 'dial-day');
    band(set, set + TWILIGHT, 'dial-twilight');
    band(set + TWILIGHT, rise - TWILIGHT, 'dial-night');
    band(rise - TWILIGHT, rise, 'dial-twilight');

    [['sunrise', sun.sunrise], ['sunset', sun.sunset]].forEach(([word, time]) => {
      const deg = hourToAngleDeg(hoursOf(time));
      const a = polarToXY(deg, R_NIGHT - NIGHT_WIDTH / 2 - 2), b = polarToXY(deg, R_NIGHT + NIGHT_WIDTH / 2 + 2);
      const mark = document.createElementNS(svgNS, 'line');
      mark.setAttribute('x1', a.x); mark.setAttribute('y1', a.y);
      mark.setAttribute('x2', b.x); mark.setAttribute('y2', b.y);
      mark.setAttribute('class', 'dial-sun-mark');
      sky.appendChild(mark);
      // Curved along the ring, turned upright on the lower half. Its arc
      // lives in the sky group's own defs, so it goes when the sky is redrawn.
      const text = ringText(skyDefs, `dial-sun-path-${word}`, deg, R_SUN_LABEL, 7.4, `${word} ${formatTime(time)}`);
      text.setAttribute('class', 'dial-sun-label');
      sky.appendChild(text);
    });
  }

  // The moon, in the center, clear of the hand.
  const phase = moonPhase();
  const moon = document.createElementNS(svgNS, 'g');
  moon.setAttribute('class', 'dial-moon');
  moon.innerHTML = `<title>${phase.name}, ${Math.round(phase.illumination * 100)}% lit</title>`
    + `<circle cx="${CX}" cy="${CY}" r="${R_MOON}" class="dial-moon-disc"/>`
    + `<path d="${moonLitPath(CX, CY, R_MOON, phase.age)}" class="dial-moon-lit"/>`;
  sky.appendChild(moon);

  svg.insertBefore(sky, document.getElementById('dial-hand'));
  renderDialCaption();
}

function durationWords(minutes) {
  const h = Math.floor(minutes / 60), m = minutes % 60;
  const part = (n, unit) => `${n} ${unit}${n === 1 ? '' : 's'}`;
  if (!h) return part(m, 'minute');
  return m ? `${part(h, 'hour')} ${part(m, 'minute')}` : part(h, 'hour');
}

function renderDialCaption() {
  const el = document.getElementById('wander-dial-caption');
  const data = blocks || blocksRef;
  if (!el || !data) return;
  const now = new Date();
  const hour = hoursOf(now);
  const i = data.findIndex(b => hour >= b.startHour && hour < b.startHour + 3);
  const current = data[i], next = data[(i + 1) % data.length];
  const minutesLeft = ((next.startHour * 60 - (now.getHours() * 60 + now.getMinutes())) % 1440 + 1440) % 1440;
  const said = renderDialLegend(now);
  el.innerHTML = `${formatTime(now)} · ${current.name} · ${next.name} in ${durationWords(minutesLeft)}`
    + `<span class="visually-hidden">. ${said}</span>`;
}

// The key under the dial: what the ✦, the center and the inner band
// are. It's hidden from screen readers (like the dial itself), so it
// returns the moon and daylight in words for the caption to carry.
function renderDialLegend(now) {
  const el = document.getElementById('wander-dial-legend');
  const phase = moonPhase(now);
  const upcoming = phase.name === 'Full moon' || phase.name === 'New moon' ? ''
    : phase.daysToFull < phase.daysToNew
      ? `, full in ${durationDays(phase.daysToFull)}`
      : `, new in ${durationDays(phase.daysToNew)}`;
  const moonWords = `${phase.name}${upcoming}`;
  const moonIcon = `<svg class="dial-key-moon" viewBox="0 0 20 20">`
    + `<circle cx="10" cy="10" r="8" class="dial-moon-disc"/>`
    + `<path d="${moonLitPath(10, 10, 8, phase.age)}" class="dial-moon-lit"/></svg>`;
  const sun = window.siteAtmosphere && window.siteAtmosphere.sun;
  const sunWords = sun ? `Daylight ${formatTime(sun.sunrise)} – ${formatTime(sun.sunset)}` : '';
  if (el) el.innerHTML = `<span class="dial-key"><span class="dial-key-star">✦</span>You are here</span>`
    + `<span class="dial-key">${moonIcon}${moonWords}</span>`
    + (sun ? `<span class="dial-key"><span class="dial-key-day"></span>${sunWords}</span>` : '');
  return sun ? `${moonWords}. ${sunWords}.` : `${moonWords}.`;
}

function durationDays(days) {
  const n = Math.max(1, Math.round(days));
  return n === 1 ? 'a day' : `${n} days`;
}

window.addEventListener('atmospheretick', () => {
  if (document.getElementById('wander-dial-caption')) renderDialCaption();
});

function setDialHand(hour) {
  const hand = document.getElementById('dial-hand');
  hand.setAttribute('transform', `rotate(${hour * 15}, ${CX}, ${CY})`);
}

function setDialActive(blockName) {
  document.querySelectorAll('.dial-arc').forEach(el => {
    el.classList.toggle('active', el.dataset.block === blockName);
  });
  document.querySelectorAll('.dial-label').forEach(el => {
    el.classList.toggle('active', el.dataset.block === blockName);
  });
}

// The dial keeps two layers, as Wander the Seasons does. "Now" — the ✦,
// the caption, the sky, and the dim .current arc — is always real time.
// "Where you're reading" — the hand, the bright .active arc and the
// tile's marker — follows the block on the page, which is the wandered
// one during the hold and the real one otherwise. Re-synced whenever
// either could have moved: the pane opening, a hover ending, a block
// being written to the page, and each tick.
function syncWanderDial() {
  const data = blocks || blocksRef;
  if (!data || !document.querySelector('.dial-arc')) return;
  const real = blockForHour(data, new Date().getHours());
  const reading = data.find(b => b.name === currentBlockName) || real;
  setDialActive(reading.name);
  setDialHand(reading.startHour + 1.5);
  document.querySelectorAll('.dial-arc').forEach(el => {
    el.classList.toggle('current', el.dataset.block === real.name);
  });
  updateWanderTileCurrent(reading.name);
}

function formatBlockHours(startHour) {
  const fmt = h => {
    const ampm = h >= 12 ? 'pm' : 'am';
    return `${h % 12 || 12}${ampm}`;
  };
  return `${fmt(startHour)} – ${fmt((startHour + 3) % 24)}`;
}

function buildWander(blocksData) {
  buildDial(blocksData);

  const grid = document.getElementById('wander-grid');

  blocksData.forEach((block, i) => {
    const tile = document.createElement('div');
    tile.className = 'wander-tile';
    tile.dataset.blockName = block.name;
    tile.dataset.startHour = block.startHour;

    tile.innerHTML = `
      <span class="tile-name">${block.name}</span>
      <span class="tile-hours">${formatBlockHours(block.startHour)}</span>
      ${block.subtitle ? `<span class="tile-subtitle">${block.subtitle}</span>` : ''}
    `;

    tile.addEventListener('mouseenter', () => {
      setDialActive(block.name);
      setDialHand(block.startHour + 1.5);
    });
    tile.addEventListener('mouseleave', syncWanderDial);
    tile.addEventListener('click', () => {
      selectWanderBlock(block, blocksData);
    });

    grid.appendChild(tile);
  });

  syncWanderDial();
}

function updateWanderTileCurrent(blockName) {
  document.querySelectorAll('.wander-tile').forEach(el => {
    el.classList.toggle('is-current', el.dataset.blockName === blockName);
  });
}

// toTop: start the new content at the top of the page, scrolled there
// while the veil covers the swap ("turn the page", whose button sits
// below the reading).
function renderAtHour(blocksData, overrideHour, { toTop = false } = {}) {
  const h = overrideHour;
  const block = blockForHour(blocksData, h);
  const veil = document.getElementById('veil');

  veil.classList.add('active');
  setTimeout(() => {
    applyBlockToDOM(blocksData, block, h);
    if (toTop) window.scrollTo(0, 0);
    veil.classList.remove('active');
  }, 1200);
}

function selectWanderBlock(block, blocksData) {
  wanderHoldUntil = Date.now() + WANDER_HOLD_MS;
  wanderHour = block.startHour;
  renderAtHour(blocksData, block.startHour);
  if (typeof closeOverlayPane === 'function') closeOverlayPane(document.getElementById('wander-pane'));
}

const ttpBtn = document.getElementById('turn-the-page');
let blocksRef = null;

ttpBtn.addEventListener('click', () => {
  if (!blocksRef) return;
  currentBlockName = null;
  // Mid-wander-hold, re-roll content for the hour that was picked, not
  // real time — otherwise "turn the page" while reading a wandered-to
  // hour would yank you straight back to now.
  const isWandering = Date.now() < wanderHoldUntil;
  const hour = isWandering ? wanderHour : new Date().getHours();
  renderAtHour(blocksRef, hour, { toTop: true });
});

// "keep this page" opens the keep pane (keep.js), which reads what the
// page shows from keepPageData() and prints it with printKeepsake().
function printKeepsake() {
  document.getElementById('print-block-name').textContent = currentBlockName || '';
  const now = new Date();
  document.getElementById('print-timestamp').textContent = formatDate(now) + ' · ' + formatTime(now);
  window.print();
}

function keepPageData() {
  const params = new URLSearchParams();
  if (currentQuote && currentQuote.id) params.set('r', currentQuote.id);
  if (currentImage && currentImage.id) params.set('i', currentImage.id);
  const watch = (blocks || []).find(b => b.name === currentBlockName);
  return {
    kind: 'hours',
    title: currentBlockName || '',
    // The watch's part of the day and its hours, as over the reading:
    // "Pre-dawn · 3 am to 6 am".
    dateLine: watch ? [watch.subtitle, watchHoursWords(watch)].filter(Boolean).join(' · ') : '',
    names: [currentQuote && currentQuote.author, ...(currentImage ? currentImage.credit.keep : [])],
    path: '/hours/?' + params,
    print: printKeepsake,
    printPdf: true,
    imageMaster: currentImage && currentImage.src,
    quoteEl: document.getElementById('quote-text'),
    attrEl: document.getElementById('quote-attr'),
    captionEl: document.getElementById('image-caption')
  };
}

/* ── Wander the Hours: the pane ───────────────────────────────────
   Every way in (the menu's Wander button, the hour's name over the
   reading, the #wander deep-link other pages use) comes through here.
   The pane opens for everyone; with the DFOS gate on, only its grid
   of blocks waits for sign-in (syncWanderLock in nav.js, shared with
   seasons.js and weather.js).
────────────────────────────────────────────────────────────────── */
function openWanderPane() {
  const pane = document.getElementById('wander-pane');
  if (!pane) return;
  openOverlayPane(pane);
  if (typeof updateDialNowDot === 'function') updateDialNowDot();
  if (!document.querySelector('.wander-tile') && blocks) buildWander(blocks);
  else {
    renderDialSky();   // moon, daylight and caption as of now
    syncWanderDial();
  }
  syncWanderLock(document.getElementById('wander-grid'), 'wander');
}

/* ══════════════════════════════════════════════════════════════
   THE DFOS GATE
   Cosmetic only — see dfos-siwd.js. With DFOS_GATE on (nav.js),
   picking a block in Wander the Hours waits for Sign In With DFOS
   (scope=identity: proves *a* DFOS identity, nothing about this
   project specifically); the pane and its dial don't. Wander the
   Seasons and Wander the Weather are gated the same way.
══════════════════════════════════════════════════════════════ */

const wanderOpenBtn = document.getElementById('wander-open');
if (wanderOpenBtn) wanderOpenBtn.addEventListener('click', openWanderPane);
// So is the hour's name over the reading: the dial is the hour at large.
const blockNameBtn = document.getElementById('block-name');
if (blockNameBtn) blockNameBtn.addEventListener('click', openWanderPane);
// And the band under the masthead: the day at large.
const hoursBandBtn = document.getElementById('hours-band');
if (hoursBandBtn) hoursBandBtn.addEventListener('click', openWanderPane);

window.addEventListener('dfossignin', e => {
  const intent = e.detail && e.detail.intent;
  if (intent === 'wander') openWanderPane();
});


/* ══════════════════════════════════════════════════════════════
   THE WEATHER
   Choosing/detecting conditions lives on its own page now
   (weather.html / weather.js). The hour page only reads back whatever
   is active, as the #weather-line readout, which links to Wander the
   Weather.
══════════════════════════════════════════════════════════════ */

function renderWeatherLine() {
  const el = document.getElementById('weather-line');
  if (!el) return;
  const active = (window.siteAtmosphere && window.siteAtmosphere.weather) || [];
  el.innerHTML = active.length
    ? `<span class="sep" aria-hidden="true">✦</span><a class="weather-line-link" href="weather.html#wander" aria-label="Wander the Weather: ${active.map(weatherLabel).join(', ')}">${weatherConditionsHTML(active)}</a>`
    : '';
  el.hidden = !active.length;
}
window.addEventListener('atmospherechange', renderWeatherLine);
