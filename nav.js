
/* ═══════════════════════════════════════════════════════════════
nav.js — Shared navigation for Horae Terrenae
Include on every page after the nav HTML.
════════════════════════════════════════════════════════════════ */

/* ── DFOS gate switch ─────────────────────────────────────────────
   true:  choosing in the Wander panes — the hour blocks, the species,
          the weather conditions — asks visitors to sign in with DFOS
          first; the panes themselves, with their dials, open for all.
   false: everyone can choose.
   That's the only change either way: sign-in itself (dfos-siwd.js)
   stays in place, so turning the gate back on is this one word.
   Off since 21 December 2026 (Ryan: Wander open to everyone, as the
   one way to browse the essays); all of the sign-in and key-holder
   code below, the DFOS client (dfos-siwd.js) and the Worker are kept
   as they were, for turning it back on. ?gate=preview still shows it
   in one browser.
────────────────────────────────────────────────────────────────── */
let DFOS_GATE = false;

// Preview: ?gate=preview on any page turns the gate on in this browser
// only, to try sign-in before everyone gets it; ?gate=off turns it back
// off. Remembered in localStorage across the round trip to DFOS.
(() => {
const GATE_PREVIEW_KEY = 'earthly-hours-gate-preview';
try {
const asked = new URLSearchParams(location.search).get('gate');
if (asked === 'preview') localStorage.setItem(GATE_PREVIEW_KEY, '1');
if (asked === 'off') localStorage.removeItem(GATE_PREVIEW_KEY);
if (localStorage.getItem(GATE_PREVIEW_KEY)) DFOS_GATE = true;
} catch (error) {}
})();

// Where the lock sends signed-in visitors who aren't key holders yet:
// the support page on DFOS (editions.html, "Support the project"), whose
// purchase joins the Wanderers.
const KEY_HOLDER_URL = 'https://otherwise.dfos.com/p/earthlyhours';

function registerDropup(triggerId, menuId) {
const trigger = document.getElementById(triggerId);
const menu = document.getElementById(menuId);
if (!trigger || !menu) return;

trigger.addEventListener('click', (e) => {
e.stopPropagation();
const isOpen = menu.classList.contains('open');
menu.classList.toggle('open', !isOpen);
trigger.classList.toggle('open', !isOpen);
});

document.addEventListener('click', () => {
menu.classList.remove('open');
trigger.classList.remove('open');
});
}

registerDropup('nav-hours-trigger', 'nav-hours-menu');
registerDropup('nav-seasons-trigger', 'nav-seasons-menu');
registerDropup('nav-weather-trigger', 'nav-weather-menu');
registerDropup('nav-projects-trigger', 'nav-projects-menu');

// The Scriptorium holds the project's behind-the-scenes side: editions,
// support, Otherwise, and Add to Home Screen. The install tip folds away
// whenever the menu is toggled; clicks inside the menu don't count as
// clicking away.
const projectsTrigger = document.getElementById('nav-projects-trigger');
const projectsMenu = document.getElementById('nav-projects-menu');
if (projectsTrigger && projectsMenu) {
projectsTrigger.addEventListener('click', () => {
const tip = document.getElementById('install-tip');
if (tip) tip.classList.remove('open');
});
projectsMenu.addEventListener('click', e => e.stopPropagation());
}

/* ── DFOS gate (shared) ───────────────────────────────────────────
   Every Wander pane — Hours (hours.js), Seasons (seasons.js), Weather
   (weather.js) — opens for everyone: its upper part (dial, sky,
   station model) is the present moment, part of the site itself.
   Only the choosing below it is gated, when DFOS_GATE is on, and only
   key holders (members of the paid subgroup in the DFOS space) get
   it: each page calls syncWanderLock() with its pane's grid as the
   pane opens, which hides the grid behind a button — "Sign in to
   wander" for visitors who aren't signed in, "Hold a key to wander"
   (to KEY_HOLDER_URL) for those who are but aren't key holders.
   Cosmetic only; see dfos-siwd.js.

   Sign-in navigates away, then comes back to the page's #wander and
   fires 'dfossignin' with the same intent, and each page reopens its
   pane — with the grid, now.

   Only call these from a click or after DOMContentLoaded, never while
   scripts are still loading: dfos-siwd.js is a module, so it defines
   window.dfosIsKeyHolder after every classic script has run. Called
   earlier, a signed-in visitor looks signed out.
────────────────────────────────────────────────────────────────── */
function dfosMayWander() {
return !DFOS_GATE
  || (typeof window.dfosIsKeyHolder === 'function' && window.dfosIsKeyHolder());
}

function dfosSignedIn() {
return typeof window.dfosIsSignedIn === 'function' && window.dfosIsSignedIn();
}

// Starts sign-in; onUnavailable runs when it can't even start —
// dfos-siwd.js never loaded (ad blocker, offline, CDN outage) or its
// CDN import failed.
function beginDfosSignIn(intent, onUnavailable) {
if (typeof window.dfosBeginSignIn === 'function') {
Promise.resolve(window.dfosBeginSignIn(intent)).catch(onUnavailable);
} else {
onUnavailable();
}
}

// What each pane's lock lets you choose, for the note under it.
const WANDER_CHOICE = { wander: 'another hour', season: 'another season', weather: 'other weather' };

// Shows gridEl, or in its place the lock: a button that starts sign-in
// with intent (the page's name for its pane), or, for a visitor already
// signed in without a key, points them to KEY_HOLDER_URL. Under it, a
// note in parentheses says what the key is for, and thanks a visitor
// who has just signed in. Button and note are made once, just above
// the grid, and kept; each knows the other and the grid.
function syncWanderLock(gridEl, intent) {
if (!gridEl) return;
let lock = gridEl.wanderLock;
if (!lock) {
lock = document.createElement('button');
lock.type = 'button';
lock.className = 'wander-btn wander-lock';
lock.dataset.intent = intent;
lock.addEventListener('click', () => {
if (dfosSignedIn()) {
window.open(KEY_HOLDER_URL, '_blank', 'noopener');
return;
}
beginDfosSignIn(intent, () => {
lock.textContent = 'Sign-in unavailable — try again';
setTimeout(() => syncWanderLock(gridEl, intent), 5000);
});
});
const note = document.createElement('p');
note.className = 'wander-lock-note';
gridEl.before(lock, note);
gridEl.wanderLock = lock;
lock.wanderNote = note;
lock.wanderGrid = gridEl;
}
const open = dfosMayWander();
const signedIn = dfosSignedIn();
gridEl.hidden = !open;
lock.hidden = open;
lock.wanderNote.hidden = open;
lock.textContent = signedIn ? 'Hold a key to wander' : 'Sign in to wander';
const choosing = `Choosing ${WANDER_CHOICE[intent] || 'another hour'} is for Wanderers, who keep this book going; the present is open to all.`;
lock.wanderNote.textContent = signedIn ? `(Thank you for signing in. ${choosing})` : `(${choosing})`;
// A second way to support the book, for a visitor with no key yet (Ryan,
// 6 December 2026): the calendar, straight to its DFOS page for purchase
// (as wherever the calendar is offered). It doesn't bring a key; signed in
// without one, the button itself goes to the support page.
if (!signedIn) {
const support = document.createElement('a');
support.className = 'wander-lock-support';
support.href = 'https://otherwise.dfos.com/p/daily-calendar-feed';
support.target = '_blank';
support.rel = 'noopener';
support.textContent = 'No key yet? Support the project: subscribe to the calendar \u2192';
lock.wanderNote.append(document.createElement('br'), support);
}
// Signed in without a key: ask again (dfos-siwd.js keeps this to once a
// minute); a key found since unlocks the pane through 'dfossignin'.
if (!open && dfosSignedIn() && typeof window.dfosRefreshSession === 'function') window.dfosRefreshSession();
}

// Signing in or out, or a key gained or lost, re-locks or unlocks any
// pane already built.
window.addEventListener('dfossignin', () => {
document.querySelectorAll('.wander-lock').forEach(lock => {
syncWanderLock(lock.wanderGrid, lock.dataset.intent);
});
});

/* ── Overlay pane close (Wander, Season, Weather panes) ───────────
   Each pane lives on its own page now — wander-pane on hours/index.html,
   season-pane on seasons.html, weather-pane on weather.html — and
   whichever one is present gets wired up here.
   Wander-the-Hours' hold duration (how long a picked block stays put
   before the clock resumes) is a timed expiry in hours.js now, not a
   flag this needs to clear — so one close function covers all three
   panes.
────────────────────────────────────────────────────────────────── */
// Shows an overlay pane (Wander the Hours, Seasons or Weather) and fades
// it in; closeOverlayPane() below fades it out again.
function openOverlayPane(paneEl) {
if (!paneEl) return;
paneEl.style.display = 'flex';
requestAnimationFrame(() => paneEl.classList.add('open'));
}

function closeOverlayPane(paneEl) {
if (!paneEl) return;
paneEl.classList.remove('open');
paneEl.addEventListener('transitionend', () => {
if (!paneEl.classList.contains('open')) {
paneEl.style.display = 'none';
}
}, { once: true });
}

const seasonPane = document.getElementById('season-pane');
const seasonClose = document.getElementById('season-close');
if (seasonPane && seasonClose) {
seasonClose.addEventListener('click', () => closeOverlayPane(seasonPane));
seasonPane.addEventListener('click', e => {
if (e.target === seasonPane) closeOverlayPane(seasonPane);
});
}

// weather.html's condition picker (weather.js opens it; #wander deep-link
// handled there too, after the DFOS module has loaded).
const weatherPane = document.getElementById('weather-pane');
const weatherClose = document.getElementById('weather-close');
if (weatherPane && weatherClose) {
weatherClose.addEventListener('click', () => closeOverlayPane(weatherPane));
weatherPane.addEventListener('click', e => {
if (e.target === weatherPane) closeOverlayPane(weatherPane);
});
}


const wanderPane = document.getElementById('wander-pane');
const wanderClose = document.getElementById('wander-close');

// Opening Wander the Hours (button click, hash deep-link) is handled
// in hours.js via openWanderPane(), alongside Wander the Seasons and
// Wander the Weather — one place per pane, not split across files.
// Closing stays here since it isn't part of the gating concern.
if (wanderPane && wanderClose) {
wanderClose.addEventListener('click', () => closeOverlayPane(wanderPane));
wanderPane.addEventListener('click', e => {
if (e.target === wanderPane) closeOverlayPane(wanderPane);
});
}


document.addEventListener('keydown', e => {
if (e.key === 'Escape') {
if (typeof closeLightbox === 'function') closeLightbox();
closeOverlayPane(wanderPane);
closeOverlayPane(seasonPane);
closeOverlayPane(weatherPane);
}
});


function openWanderIfHashed() {
if (window.location.hash === '#wander' && typeof openWanderPane === 'function') {
openWanderPane();
history.replaceState(null, '', window.location.pathname);
}
}


const installBtn = document.getElementById('install-btn');
const installTip = document.getElementById('install-tip');

if (installBtn && installTip) {
const standalone = window.matchMedia('(display-mode: standalone)').matches
|| window.navigator.standalone === true;

const ua = navigator.userAgent;

const isIPad = /iPad/i.test(ua) || (/Macintosh/i.test(ua) && navigator.maxTouchPoints > 1);
const isMobile = /Android|iPhone|iPod/i.test(ua) || isIPad;
const isIOS = /iPhone|iPod/i.test(ua) || isIPad;
const isRealMac = /Macintosh/i.test(ua) && navigator.maxTouchPoints <= 1;
const isSafariEngine = /^((?!chrome|crios|fxios|edg|opr).)*safari/i.test(ua);
const isDesktopSafari = isRealMac && isSafariEngine;

// Already installed: nothing to offer. Everywhere else the item is shown,
// worded for the device; a browser that offers an install prompt gets it
// (Chrome, Edge, Android), and any other shows a note on how to add the
// site itself.
if (!standalone) {
installBtn.textContent = isMobile ? 'Add to Home Screen' : (isRealMac ? 'Add to Dock' : 'Install App');
installBtn.classList.add('visible');

let tip;
if (isIOS) tip = 'Tap the Share icon, then "Add to Home Screen."';
else if (isMobile) tip = 'Open the browser menu, then choose "Add to Home Screen" or "Install app."';
else if (isDesktopSafari) tip = 'Click the Share icon in the toolbar, or choose File, then "Add to Dock."';
else if (/Firefox/i.test(ua)) tip = 'Firefox can\u2019t add sites to the desktop. Safari ("File, Add to Dock") and Chrome can.';
else tip = 'Click the install icon in the address bar, or open the browser menu and choose "Install."';
installTip.textContent = tip;

let deferredPrompt = null;
window.addEventListener('beforeinstallprompt', (e) => {
e.preventDefault();
deferredPrompt = e;
});
installBtn.addEventListener('click', async () => {
if (deferredPrompt) {
deferredPrompt.prompt();
await deferredPrompt.userChoice;
deferredPrompt = null;
installBtn.classList.remove('visible');
installTip.classList.remove('open');
return;
}
installTip.classList.toggle('open');
});
document.addEventListener('click', (e) => {
if (!installTip.contains(e.target) && e.target !== installBtn) {
installTip.classList.remove('open');
}
});
}
}

/* ── The site maker's own visits ────────────────────────────────────
   Pressing and holding the ornament at the foot of a page for three
   seconds marks this browser's visits as the site maker's own, as ?me
   does (partials/head.html), so Google Analytics can leave them out;
   holding it again unmarks them. For the home-screen app, which has no
   address bar to type ?me into. A short note says which way it went;
   the change applies from the next page.
────────────────────────────────────────────────────────────────── */
(() => {
const ME_KEY = 'earthlyhours-me';
const HOLD_MS = 3000;
document.querySelectorAll('.page-footer .rule-ornament').forEach(ornament => {
ornament.classList.add('quiet-switch');
let timer = null;
const cancel = () => { clearTimeout(timer); timer = null; };
ornament.addEventListener('pointerdown', () => {
cancel();
timer = setTimeout(() => {
timer = null;
let marked = false;
try {
marked = localStorage.getItem(ME_KEY) !== '1';
if (marked) localStorage.setItem(ME_KEY, '1');
else localStorage.removeItem(ME_KEY);
} catch (error) { return; }
const note = document.createElement('p');
note.className = 'quiet-note';
note.textContent = marked ? 'Visits from here won’t be counted.' : 'Visits from here will be counted again.';
document.body.appendChild(note);
setTimeout(() => note.remove(), 3000);
}, HOLD_MS);
});
['pointerup', 'pointerleave', 'pointercancel'].forEach(type => ornament.addEventListener(type, cancel));
ornament.addEventListener('contextmenu', e => e.preventDefault());
// iOS starts its own long press (text selection, the magnifier) from a
// touch; claiming the touch here leaves the hold to the timer above.
ornament.addEventListener('touchstart', e => e.preventDefault(), { passive: false });
});
})();

/* ── Contents ─────────────────────────────────────────────────────
   The link under the book's name at the head of a page leads to the menu
   at its foot (Ryan, 29 December 2026). Scrolled to here, because on a
   page with <base href="/"> "#site-nav" alone would open the home page.
────────────────────────────────────────────────────────────────── */
(() => {
const nav = document.getElementById('site-nav');
const link = document.querySelector('.contents-link a');
if (!nav || !link) return;
link.addEventListener('click', event => {
  event.preventDefault();
  const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  // The keyboard goes on from the menu's first item.
  nav.querySelector('a')?.focus({ preventScroll: true });
  nav.scrollIntoView({ behavior: still ? 'auto' : 'smooth', block: 'end' });
});
})();

/* ── The home page's sentence ─────────────────────────────────────
   Its x closes it for a week, so a daily reader isn't asked every day
   (Ryan, 30 December 2026): eh-sentence holds when it opens again. The
   home page's first script (scripts/build_today.py) keeps it closed.
────────────────────────────────────────────────────────────────── */
(() => {
const sentence = document.querySelector('.home-sentence');
if (!sentence) return;
const x = document.createElement('button');
x.type = 'button'; x.className = 'sentence-dismiss';
x.setAttribute('aria-label', 'Hide this description for a week');
x.textContent = '×';
x.addEventListener('click', () => {
  document.documentElement.classList.add('sentence-closed');
  try { localStorage.setItem('eh-sentence', String(Date.now() + 7 * 24 * 60 * 60 * 1000)); } catch (e) { /* closed for this visit only */ }
  document.querySelector('.contents-link a')?.focus({ preventScroll: true });
});
sentence.append(x);
})();

/* ── The clasp ────────────────────────────────────────────────────
   On a long page, once the reader has gone a screen or so down, a small
   drawn arrow comes up in the middle of the frame's lower edge. A tap goes to the
   foot of the page: the turn-the-page row where there is one, otherwise
   the menu. It fades away while either is in view, and never shows on
   a page short enough to see the foot without much scrolling.
────────────────────────────────────────────────────────────────── */
(() => {
const nav = document.getElementById('site-nav');
if (!nav) return;
const foot = () => document.querySelector('.turn-the-page.visible') || nav;
const clasp = document.createElement('a');
clasp.className = 'frame-clasp';
clasp.href = '#site-nav';
// A drawn downward arrow hanging from the frame's inner rule into the
// margin, in the corners' fine gold line.
clasp.innerHTML = '<svg viewBox="0 0 12 20" aria-hidden="true">'
  + '<path d="M6 0 L6 18.5" stroke="currentColor" stroke-width="1"/>'
  + '<path d="M1.5 12.5 Q5 14.5 6 19 Q7 14.5 10.5 12.5" stroke="currentColor" stroke-width="1" fill="none"/>'
  + '</svg>';
clasp.title = 'To the foot of the page';
// A pointer's shortcut only: keyboards and screen readers have their own
// way to the foot (End, landmarks), so it stays out of their way.
clasp.setAttribute('aria-hidden', 'true');
clasp.tabIndex = -1;
clasp.addEventListener('click', event => {
  event.preventDefault();
  foot().scrollIntoView({ behavior: 'smooth', block: 'center' });
  clasp.blur();
});
document.body.appendChild(clasp);
// Hidden while the foot (the turn-the-page row or the menu) is on screen.
const onScreen = el => {
  const r = el.getBoundingClientRect();
  return r.height > 0 && r.top < window.innerHeight && r.bottom > 0;
};
function update() {
  const long = document.documentElement.scrollHeight > window.innerHeight * 3;
  const down = window.scrollY > window.innerHeight * 0.8;
  const atFoot = [nav, ...document.querySelectorAll('.turn-the-page')].some(onScreen);
  clasp.classList.toggle('shown', long && down && !atFoot);
}
window.addEventListener('scroll', update, { passive: true });
window.addEventListener('resize', update);
})();
