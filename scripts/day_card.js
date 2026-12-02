#!/usr/bin/env node
/* The share cards of the days, drawn by the site's own keep.js, as JPEGs.

   Usage: node scripts/day_card.js MM-DD [MM-DD ...]

   For each day, opens its built page (days/MM-DD/, from this checkout,
   served here) and draws its wide keep card (1200×630, the link-preview
   size) exactly as "keep this page" would, to days/MM-DD/card.jpg. The
   page's colours follow the clock, so the clock is set to noon in Boston
   on the day's own date: the card is that day's, and the same at every
   build. scripts/build_days.py runs it for the cards that are due.
   Needs Playwright and Chromium (as hour_card.js). */

const http = require('http');
const fs = require('fs');
const path = require('path');
const {chromium} = require('playwright');

const ROOT = path.resolve(__dirname, '..');
const TYPES = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css',
  '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.woff2': 'font/woff2', '.woff': 'font/woff',
  '.ttf': 'font/ttf', '.otf': 'font/otf', '.ico': 'image/x-icon', '.txt': 'text/plain'};

function serve() {
  const server = http.createServer((req, res) => {
    let file = path.join(ROOT, decodeURIComponent(new URL(req.url, 'http://x').pathname));
    if (!file.startsWith(ROOT)) { res.writeHead(403); return res.end(); }
    if (fs.existsSync(file) && fs.statSync(file).isDirectory()) file = path.join(file, 'index.html');
    fs.readFile(file, (err, body) => {
      if (err) { res.writeHead(404); return res.end(); }
      res.writeHead(200, {'Content-Type': TYPES[path.extname(file).toLowerCase()] || 'application/octet-stream'});
      res.end(body);
    });
  });
  return new Promise(resolve => server.listen(0, '127.0.0.1', () => resolve(server)));
}

function browserPath() {
  for (const p of [process.env.CHROME, '/opt/pw-browsers/chromium']) if (p && fs.existsSync(p)) return p;
  return undefined;   // Playwright's own
}

// Noon in Boston on the day's date, in the book's first year (Week 1
// begins 21 December 2026, so January to mid-December fall in 2027).
function noonOn(key) {
  const [m, d] = key.split('-').map(Number);
  const year = m === 12 || (m === 11 && d >= 23) ? 2026 : 2027;
  // 17:00 UTC is noon in Boston in winter, 1 pm in summer: daylight either way.
  return new Date(Date.UTC(year, m - 1, d === 29 && m === 2 ? 28 : d, 17, 0));
}

(async () => {
  const keys = process.argv.slice(2);
  if (!keys.length) { console.error('Usage: node scripts/day_card.js MM-DD [MM-DD ...]'); process.exit(2); }
  const server = await serve();
  const browser = await chromium.launch({executablePath: browserPath()});
  const base = `http://127.0.0.1:${server.address().port}`;
  let failed = 0;
  try {
    for (const key of keys) {
      const context = await browser.newContext({viewport: {width: 1280, height: 900}, timezoneId: 'America/New_York'});
      const page = await context.newPage();
      try {
        await page.clock.setFixedTime(noonOn(key));
        // Nothing leaves this machine: only the checkout is served.
        await page.route(url => !url.href.startsWith(base), route => route.abort());
        await page.addInitScript(() => document.addEventListener('DOMContentLoaded', () => {
          const style = document.createElement('style');
          style.textContent = '*, *::before, *::after { transition: none !important; animation: none !important; }';
          document.head.appendChild(style);
        }));
        await page.goto(`${base}/days/${key}/`, {waitUntil: 'load'});
        await page.waitForFunction(k => typeof currentDay !== 'undefined' && currentDay && currentDay.date === k,
          key, {timeout: 30000});
        await page.waitForTimeout(300);
        const jpeg = await page.evaluate(async () => {
          const data = await keepCardData();
          if (!data.img) throw new Error('the image did not load');
          const canvas = document.createElement('canvas');
          drawKeepCardFor(canvas, data, 'wide', 1);
          return canvas.toDataURL('image/jpeg', 0.88).split(',')[1];
        });
        fs.writeFileSync(path.join(ROOT, 'days', key, 'card.jpg'), Buffer.from(jpeg, 'base64'));
        console.log(`drew days/${key}/card.jpg`);
      } catch (err) {
        failed++;
        console.error(`${key}: ${err.message || err}`);
      } finally {
        await context.close();
      }
    }
  } finally {
    await browser.close();
    server.close();
  }
  process.exit(failed ? 1 : 0);
})().catch(err => { console.error(err.message || err); process.exit(1); });
