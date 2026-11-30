#!/usr/bin/env python3
"""Build the postcard landing pages from data/postcards.csv.

Usage:
  python3 scripts/build_postcards.py

Each postcard's QR code points at a short link, earthlyhours.com/c/<path>
(e.g. /c/w26/1). The printed link never changes, so each one is a small
page on this site rather than a redirect: it shows the card's image and
citation, links to the digital original in its library or archive (with
a backup link), and, once one is written, to the card's Lectio Terra
entry. Changing where a card leads means editing its row and running this
again; the codes on cards already sent stay good.

Columns in data/postcards.csv:
  id            the card's permanent ID: pc- and its path, e.g. pc-w26-1 (see
                the Identifiers section of the metadata notes)
  path          the short link after /c/, e.g. w26/1; becomes c/w26/1/index.html
  destination   the digital original (museum, library or archive page)
  backup        a second copy, in case the first link breaks
  title         the card's title; *asterisks* mark italics, e.g. for a species name
  citation      the full citation; *asterisks* mark italics
  image         the card's front as printed (cropped to the postcard), from
                the site root, e.g. c/w26/1/1.jpg (next to its page)
                A small copy, <image>-thumb.webp (480 px wide), is made next to
                it for the Correspondence pane's row of cards (shared.js).
  image_full    the whole, uncropped image, e.g. c/w26/1/1-full.jpg;
                clicking the card opens it full screen. Optional.
  post          the Lectio Terra entry about the card, once there is one
  post_due      optional: while there is no post, when it is expected, finishing
                "Its Lectio Terra entry is coming …", e.g. "before the solstice"
                (left empty: "soon"). Ignored once there is a post.
  context       optional: a further text about the image, e.g. the artist's own
                description of it
  context_label how the context link reads on the page, e.g. "Read Trouvelot's
                account of that night (1882)"
  print_run, print_date, last_checked, status
                record keeping only; not shown on the page

A row with no title yet still gets a page, saying the card is being
prepared, so a code never leads to a missing page. Drafts and such
placeholders are kept out of search engines until their status is
something other than "draft". A status of "unlisted" keeps a finished
card's page out of search engines and the sitemap for good: it is
reached only by its QR code.

Every page is rewritten on each run. Nothing else in the site is touched.
"""

import csv
import html
import math
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

from build_shared import render as render_shared

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data' / 'postcards.csv'
OUT = ROOT / 'c'
SITE = 'https://earthlyhours.com'

# The series a short link belongs to, named on its page. No year: the
# cards can be sold again in later winters.
SERIES = {
    'w26': 'A postcard for the winter solstice',
}

# Series whose pages show the moment of the winter solstice under the
# subtitle: the coming one or, until the March equinox, the one just past.
# postcards.js works it out when the page is read; the line written here
# at build time is for readers without JavaScript. UT is Universal Time,
# the astronomers' clock at Greenwich.
SOLSTICE_SERIES = {'w26'}

# December solstices, UT, from published tables (timeanddate.com, USNO);
# keep in step with postcards.js. Other years use Meeus's method.
PUBLISHED_SOLSTICES = {
    2024: (12, 21, 9, 20), 2025: (12, 21, 15, 3), 2026: (12, 21, 20, 50),
    2027: (12, 22, 2, 42), 2028: (12, 21, 8, 19), 2029: (12, 21, 14, 14),
    2030: (12, 21, 20, 9), 2031: (12, 22, 1, 55), 2032: (12, 21, 7, 55),
    2033: (12, 21, 13, 45), 2034: (12, 21, 19, 33), 2035: (12, 22, 1, 30),
}
_TERMS = [(485, 324.96, 1934.136), (203, 337.23, 32964.467), (199, 342.08, 20.186),
          (182, 27.85, 445267.112), (156, 73.14, 45036.886), (136, 171.52, 22518.443),
          (77, 222.54, 65928.934), (74, 296.72, 3034.906), (70, 243.58, 9037.513),
          (58, 119.81, 33718.147), (52, 297.17, 150.678), (50, 21.02, 2281.226),
          (45, 247.54, 29929.562), (44, 325.15, 31555.956), (29, 60.93, 4443.417),
          (18, 155.12, 67555.328), (17, 288.79, 4562.452), (16, 198.04, 62894.029),
          (14, 199.76, 31436.921), (12, 95.39, 14577.848), (12, 287.11, 31931.756),
          (12, 320.81, 34777.259), (9, 227.73, 1222.114), (8, 15.45, 16859.074)]


def december_solstice(year):
    """The December solstice of a year, as a UTC datetime."""
    if year in PUBLISHED_SOLSTICES:
        mo, d, h, mi = PUBLISHED_SOLSTICES[year]
        return datetime(year, mo, d, h, mi, tzinfo=timezone.utc)
    Y = (year - 2000) / 1000
    jde0 = 2451900.05952 + 365242.74049 * Y - 0.06223 * Y**2 - 0.00823 * Y**3 + 0.00032 * Y**4
    T = (jde0 - 2451545) / 36525
    W = math.radians(35999.373 * T - 2.47)
    dl = 1 + 0.0334 * math.cos(W) + 0.0007 * math.cos(2 * W)
    S = sum(A * math.cos(math.radians(B + C * T)) for A, B, C in _TERMS)
    jde = jde0 + 0.00001 * S / dl
    return datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(days=jde - 2440587.5, seconds=-70)


def solstice_line(now=None):
    """'December 21, 2026, at 20:50 UT (3:50 p.m. Eastern)' for the solstice
    that matters on a given day; December is always standard time, UT - 5."""
    now = now or datetime.now(timezone.utc)
    when = december_solstice(now.year)
    if now < when and now < datetime(now.year, 3, 20, tzinfo=timezone.utc):
        when = december_solstice(now.year - 1)
    ut = when.replace(second=0, microsecond=0)
    east = ut - timedelta(hours=5)
    clock = f"{east.hour % 12 or 12}:{east.minute:02d} {'a.m.' if east.hour < 12 else 'p.m.'}"
    east_day = f", {east:%B} {east.day}" if east.day != ut.day else ''
    return (f'{ut:%B} {ut.day}, {ut.year}, at {ut:%H:%M} UT '
            f'({clock} Eastern{east_day})')

# Names for the libraries and archives the cards link to; any other host
# is shown by its domain.
HOLDERS = {
    'commons.wikimedia.org': 'Wikimedia Commons',
    'www.digitalcommonwealth.org': 'Digital Commonwealth',
    'digitalcollections.nypl.org': 'The New York Public Library',
    'archive.org': 'the Internet Archive',
    'www.wbc.poznan.pl': 'the Wielkopolska Digital Library',
    'www.atlascoelestis.com': 'Atlas Coelestis',
    'www.biodiversitylibrary.org': 'the Biodiversity Heritage Library',
    'www.loc.gov': 'the Library of Congress',
    'www.metmuseum.org': 'The Metropolitan Museum of Art',
    'www.rijksmuseum.nl': 'the Rijksmuseum',
    'hdl.handle.net': 'HathiTrust',
    'babel.hathitrust.org': 'HathiTrust',
}

PATH = re.compile(r'^[a-z0-9-]+(/[a-z0-9-]+)*$')

PAGE = '''<!DOCTYPE html>
<html lang="en">
<head>
{head}
  <!-- Built by scripts/build_postcards.py from data/postcards.csv; edit those, not this. -->
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title_text} — The Earthly Book of Hours</title>
  <meta name="description" content="{description}">
{robots}  <meta name="application-name" content="The Earthly Book of Hours">
  <meta property="og:title" content="{title_text}">
  <meta property="og:description" content="{description}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="The Earthly Book of Hours">
  <meta property="og:url" content="{url}">
{og_image}  <link rel="canonical" href="{url}">
  <link rel="stylesheet" href="/css/styles.css">
</head>
<body>

{frame}

<main class="page">
  <p class="publication-name">The Earthly Book of Hours</p>

  <div class="rule-ornament" aria-hidden="true">
    <div class="line"></div>
    <div class="lozenge">✦</div>
    <div class="diamond"></div>
    <div class="lozenge">✦</div>
    <div class="line"></div>
  </div>

  <h1 class="page-title">{title}</h1>
  <p class="page-subtitle">{series}</p>
{dateline}
{body}
{turn}
  <p class="postcard-follow">These cards are the first release from <a href="/editions.html">Otherwise Editions</a>.
    A new set will follow each solstice and equinox. To hear when the next arrives, subscribe to the letters.</p>
  <noscript><p class="postcard-follow"><a href="/editions.html#letters-and-feeds">Subscribe to the letters</a>.</p></noscript>
  <p class="postcard-follow postcard-days">The book keeps the year a day at a time, too: a species or phenomenon for every day,
    at <a href="/seasons.html">earthlyhours.com/seasons</a>, or <a href="https://otherwise.dfos.com/p/daily-calendar-feed" target="_blank" rel="noopener">in your own calendar</a>.</p>

  <footer class="page-footer">
    <div class="rule-ornament" style="max-width:260px; margin-bottom:0;" aria-hidden="true">
      <div class="line"></div>
      <div class="diamond"></div>
      <div class="line"></div>
    </div>
    <p class="colophon">A project of <a href="https://otherwise.dfos.com" target="_blank">Otherwise</a></p>
  </footer>
</main>

<!-- ═══════════════════════════════════════════════
     FOOTER NAV BAR
════════════════════════════════════════════════ -->
{nav}

<script src="/shared.js"></script>
<script src="/atmosphere.js"></script>
<script src="/nav.js"></script>
<script src="/postcards.js"></script>
{lightbox}
</body>
</html>
'''


def esc(text):
    return html.escape(text, quote=True)


def curly(text):
    """Typographer's quotes for the straight ones typed into the CSV."""
    text = re.sub(r'(^|[\s(\[])"', '\\1\u201c', text)
    text = re.sub(r'(^|[\s(\[])\'', '\\1\u2018', text)
    return text.replace('"', '\u201d').replace("'", '\u2019')


def rich(text):
    """Escape a citation, turning *asterisks* into italics."""
    return re.sub(r'\*([^*]+)\*', r'<em>\1</em>', esc(curly(text)))


def plain(text):
    """Text for places that can't show italics: tab titles, link previews, alt text."""
    return curly(text).replace('*', '')


def holder(url):
    host = urlparse(url).netloc
    return HOLDERS.get(host, host.removeprefix('www.'))


def has(row, col):
    return bool(row[col]) and (ROOT / row[col]).is_file()


def figure(row):
    """The card's front and citation; the front opens the whole image."""
    alt = esc(plain(row['title']))
    if has(row, 'image'):
        img = f'<img src="/{esc(row["image"])}" alt="{alt}">'
        if has(row, 'image_full'):
            # A plain link to the full image, which the script below opens
            # in the lightbox instead.
            img = (f'<a class="postcard-zoom" href="/{esc(row["image_full"])}" '
                   f'title="See the whole image">{img}</a>')
    else:
        img = '<div class="image-placeholder">The image for this card is on its way.</div>'
    caption = f'\n      <p class="image-caption">{rich(row["citation"])}</p>' if row['citation'] else ''
    return f'''  <div class="image-frame-outer postcard-figure">
    <div class="image-frame">
      <div class="image-inner">{img}</div>{caption}
    </div>
  </div>'''


def links(row):
    """Onward links, one marked line each: the card's Lectio Terra entry
    (or when it is due), with a line saying what Lectio Terra is; the
    original with its backup; any further text about the image."""
    def line(html, cls=''):
        attr = f' class="{cls}"' if cls else ''
        return f'<li{attr}>{html}</li>'

    def out(url, text):
        return f'<a href="{esc(url)}" target="_blank">{text}</a>'

    lectio = ('<span class="postcard-gloss">An essay from <em>The Earthly Book of Hours</em>, '
              'with readings and related images.</span>')
    items = []
    if row['post']:
        items.append(line(f'<a href="{esc(row["post"])}">Read this card’s '
                          f'<em>Lectio Terra</em> entry</a>{lectio}', 'postcard-lectio'))
    elif row['title']:
        due = row.get('post_due') or 'soon'
        items.append(line(f'This card’s <em>Lectio Terra</em> entry is coming {esc(due)}.{lectio}',
                          'postcard-lectio postcard-coming'))
    if row['destination']:
        original = 'See the original at ' + out(row['destination'], esc(holder(row['destination'])))
        if row['backup']:
            original += ', or at ' + out(row['backup'], esc(holder(row['backup'])))
        items.append(line(original))
    if row.get('context'):
        label = row.get('context_label') or 'Read more about this image'
        items.append(line(out(row['context'], rich(label))))
    if not items:
        return ''
    inner = '\n    '.join(items)
    return f'  <ul class="postcard-links">\n    {inner}\n  </ul>'


# The hours' lightbox (css/styles.css), for the whole image. Without
# JavaScript the card's link simply opens the image file.
LIGHTBOX = '''
<div class="lightbox" id="lightbox" role="dialog" aria-label="The whole image" aria-modal="true" tabindex="-1">
  <img id="lightbox-img" src="" alt="">
  <p class="lightbox-caption" id="lightbox-caption"></p>
</div>
<script>
(() => {
  const zoom = document.querySelector('.postcard-zoom');
  const box = document.getElementById('lightbox');
  const img = document.getElementById('lightbox-img');
  zoom.addEventListener('click', (e) => {
    e.preventDefault();
    img.src = zoom.href;
    img.alt = zoom.querySelector('img').alt;
    document.getElementById('lightbox-caption').innerHTML =
      document.querySelector('.postcard-figure .image-caption')?.innerHTML || '';
    box.style.display = 'flex';
    box.focus();
    requestAnimationFrame(() => box.classList.add('open'));
  });
  const close = () => {
    if (!box.classList.contains('open')) return;
    box.classList.remove('open');
    setTimeout(() => { box.style.display = 'none'; }, 300);
    zoom.focus();
  };
  box.addEventListener('click', close);
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') close(); });
})();
</script>
'''


def intro(row):
    note = ('The image on this card is in the public domain. Follow the links below '
            'to learn more about this subject or to see the image in its original context.')
    return f'''  <article class="content-block postcard-note">
    <p>{note}</p>
  </article>'''


def turn(row, rows):
    """The hours' "turn the page", here leading to the series' next card."""
    series = row['path'].split('/')[0]
    cards = [r['path'] for r in rows if r['path'].split('/')[0] == series]
    if len(cards) < 2:
        return ''
    nxt = cards[(cards.index(row['path']) + 1) % len(cards)]
    return f'''
  <div class="turn-the-page visible postcard-turn">
    <span class="ttp-bracket">[</span>
    <a class="page-action" href="/c/{esc(nxt)}/" aria-label="The next card in this set">turn the page</a>
    <span class="ttp-bracket">]</span>
  </div>
'''


def build(row, rows=()):
    path = row['path']
    series = SERIES.get(path.split('/')[0], 'A postcard from the Earthly Book of Hours')
    dateline = ''
    if path.split('/')[0] in SOLSTICE_SERIES:
        dateline = (f'  <p class="postcard-dateline" data-solstice="december">'
                    f'{esc(solstice_line())}</p>\n')
    url = f'{SITE}/c/{path}/'
    ready = bool(row['title'])
    title_text = plain(row['title']) if ready else 'A Card in Preparation'
    title = rich(row['title']) if ready else esc(title_text)
    if ready:
        # The note points readers to the original, so it waits for one.
        note = intro(row) if row['destination'] else ''
        body = '\n\n'.join(part for part in (figure(row), note, links(row)) if part)
        description = f'{title_text}: {plain(row["citation"])}' if row['citation'] else title_text
    else:
        body = '''  <article class="content-block postcard-note">
    <p>This card is still being prepared. Its image, citation and links will appear here soon.</p>
    <p><a href="/index.html">Return to the current hour</a></p>
  </article>'''
        description = 'A postcard from The Earthly Book of Hours.'
    robots = '' if ready and row['status'] not in ('draft', 'unlisted') else '  <meta name="robots" content="noindex">\n'
    # Until a card has its image, link previews show the site's emblem.
    og_image = f'  <meta property="og:image" content="{SITE}/images/emblemicon/og-card.jpg">\n'
    if ready and has(row, 'image'):
        og_image = f'  <meta property="og:image" content="{SITE}/{esc(row["image"])}">\n'
    return PAGE.format(
        title=title, title_text=esc(title_text), series=esc(series),
        description=esc(description), url=esc(url), robots=robots,
        og_image=og_image, body=body, dateline=dateline,
        turn=turn(row, rows),
        head=render_shared('head', f'c/{path}/index.html'),
        frame=render_shared('frame', f'c/{path}/index.html'),
        nav=render_shared('nav', f'c/{path}/index.html'),
        lightbox=LIGHTBOX if ready and has(row, 'image') and has(row, 'image_full') else '')


def load_rows():
    with DATA.open(encoding='utf-8', newline='') as f:
        rows = [{k: (v or '').strip() for k, v in r.items()} for r in csv.DictReader(f)]
    for row in rows:
        for col in ('context', 'context_label', 'post_due'):
            row.setdefault(col, '')
    return rows


def stale_pages():
    """Card pages that don't match data/postcards.csv and the template."""
    rows = load_rows()
    return [f'c/{row["path"]}/index.html' for row in rows
            if not (OUT / row['path'] / 'index.html').exists()
            or (OUT / row['path'] / 'index.html').read_text(encoding='utf-8') != build(row, rows)]


def make_thumb(row):
    """The card's front, 480 px wide, as <image>-thumb.webp: for the
    Correspondence pane, which shows the set together. Remade when the
    image is newer."""
    if not has(row, 'image'):
        return
    src = ROOT / row['image']
    thumb = src.with_name(src.stem + '-thumb.webp')
    if thumb.exists() and thumb.stat().st_mtime >= src.stat().st_mtime:
        return
    from PIL import Image
    with Image.open(src) as im:
        im = im.convert('RGB')
        im.thumbnail((480, 480))
        im.save(thumb, 'WEBP', quality=80, method=6)
    print(f'wrote {thumb.relative_to(ROOT)}')


def main():
    rows = load_rows()

    errors, warnings, seen = [], [], set()
    for row in rows:
        p = row['path']
        if not PATH.match(p):
            errors.append(f'{p!r}: path should look like w26/1')
        if p in seen:
            errors.append(f'{p}: listed twice')
        if row.get('id') != 'pc-' + p.replace('/', '-'):
            errors.append(f'{p}: id should be pc-{p.replace("/", "-")}, not {row.get("id")!r}')
        seen.add(p)
        for col in ('destination', 'backup', 'post', 'context'):
            if row[col] and urlparse(row[col]).scheme not in ('http', 'https'):
                errors.append(f'{p}: {col} is not a web address')
        for col in ('image', 'image_full'):
            if row[col] and not (ROOT / row[col]).is_file():
                warnings.append(f'{p}: {col} not found yet at {row[col]}')
        if row['image_full'] and not row['image']:
            warnings.append(f'{p}: has image_full but no image; nothing to click')
        if row['title'] and not row['destination']:
            warnings.append(f'{p}: has a title but no destination')
    if errors:
        print('\n'.join(errors), file=sys.stderr)
        sys.exit(1)

    for row in rows:
        make_thumb(row)

    written = 0
    for row in rows:
        page = OUT / row['path'] / 'index.html'
        html = build(row, rows)
        if page.exists() and page.read_text(encoding='utf-8') == html:
            continue
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(html, encoding='utf-8')
        print(f'wrote {page.relative_to(ROOT)}')
        written += 1
    if not written:
        print('Every card page is up to date.')
    for w in warnings:
        print(f'note: {w}')
    # A card leaving draft joins the sitemap (draft and unlisted pages are
    # noindex); the sitemap is rewritten only when its list changes, since
    # its dates come from the commits.
    import build_sitemap
    if any(build_sitemap.stale_addresses()):
        build_sitemap.main()


if __name__ == '__main__':
    main()
