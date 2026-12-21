#!/usr/bin/env python3
"""Write sitemap.xml: every page search engines should find.

Usage:
  python3 scripts/build_sitemap.py

Lists each page at its canonical address (its rel="canonical" link, or
its path on earthlyhours.com if it has none), skipping any page marked
noindex: the 404 page, colophon.html (which only forwards), and postcard
pages still in draft. A page whose canonical address is another's (a day's
record page, which names the day's own page) is listed once. Then each Seasons reading at its own address,
its own page (lectio-terra/<name>/, from build_lectio_pages.py) if it has
one, else seasons.html?season=…&entry=…: the address seasons.js gives it
as canonical. Each page's lastmod is the date of its last commit.
Each page's open-rights pictures are listed with it (<image:image>), read
from the image metadata in its JSON-LD (scripts/image_ld.py), so Google
Images finds them, even those the browser draws in.

build_postcards.py and import_substack.py (with --write) run this when
they finish, so new postcards and readings are listed without a separate
step. After adding a page by hand, run it yourself; scripts/check_data.py
says when the list of addresses no longer matches the site (it ignores
the lastmod dates, which change with every commit). robots.txt points
crawlers here.

It also writes the list of readings at the foot of llms.txt (a short
Markdown guide to the site for AI tools; see llmstxt.org): everything
after its "## Lectio Terra readings" heading. Edit the rest of llms.txt
by hand.
"""

import json
import re
import subprocess
from html import escape, unescape
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
SITE = 'https://earthlyhours.com'
SITEMAP = ROOT / 'sitemap.xml'
LLMS = ROOT / 'llms.txt'
LLMS_READINGS = '## Lectio Terra readings'
SKIP_DIRS = {'partials', 'scripts', 'worker', 'node_modules', 'fonts', 'images', 'data', 'docs'}

CANONICAL = re.compile(r'<link rel="canonical" href="([^"]+)"')
NOINDEX = re.compile(r'<meta name="robots" content="[^"]*noindex', re.I)
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


def page_images(html):
    """The contentUrl of every ImageObject in a page's JSON-LD, in order."""
    found = []

    def walk(node):
        if isinstance(node, dict):
            if node.get('@type') == 'ImageObject' and node.get('contentUrl') and node['contentUrl'] not in found:
                found.append(node['contentUrl'])
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    for block in LD.findall(html):
        try:
            walk(json.loads(block))
        except ValueError:
            pass
    return found


def pages():
    for path in sorted(ROOT.rglob('*.html')):
        rel = path.relative_to(ROOT)
        if rel.parts[0] in SKIP_DIRS or rel.parts[0].startswith('.'):
            continue
        yield rel


def last_commit_date(rel):
    result = subprocess.run(['git', 'log', '-1', '--format=%cs', '--', str(rel)],
                            cwd=ROOT, capture_output=True, text=True)
    return result.stdout.strip() or None


def address(rel, html):
    found = CANONICAL.search(html)
    if found:
        return found.group(1)
    if rel.name == 'index.html':
        parent = rel.parent.as_posix()
        return f'{SITE}/' if parent == '.' else f'{SITE}/{parent}/'
    return f'{SITE}/{rel.as_posix()}'


def post_address(season, entry):
    """A post's address: its own page if it has one, else on the Seasons page."""
    if entry.get('page'):
        return f'{SITE}/{entry["page"]}'
    return f'{SITE}/seasons.html?season={quote(season)}&entry={quote(entry["id"])}'


def addresses():
    """(address, lastmod or None, [image URLs]) for every page the sitemap should list."""
    entries = []
    for rel in pages():
        html = (ROOT / rel).read_text(encoding='utf-8')
        if NOINDEX.search(html) or rel.name == '404.html':
            continue
        entries.append((address(rel, html), last_commit_date(rel), page_images(html)))

    readings = json.loads((ROOT / 'data' / 'lectio-data.json').read_text(encoding='utf-8'))
    for season, items in readings['seasons'].items():
        for entry in items:
            if not entry.get('page'):   # a post page is listed with the pages above
                entries.append((post_address(season, entry), None, []))
    # One entry an address: a day's record page (id/dy-NNNN/) names its
    # day's page (days/MM-DD/) as canonical, so the two are listed once,
    # with the later date.
    by_address, images = {}, {}
    for loc, lastmod, pictures in entries:
        if loc not in by_address or (lastmod or '') > (by_address[loc] or ''):
            by_address[loc] = lastmod
        images.setdefault(loc, [])
        images[loc] += [p for p in pictures if p not in images[loc]]
    return [(loc, lastmod, images[loc]) for loc, lastmod in by_address.items()]


def stale_addresses():
    """Addresses the site has but sitemap.xml lacks, and the reverse; a
    page's picture counts as "<address> (image <url>)"."""
    listed = set()
    if SITEMAP.exists():
        for url in re.findall(r'<url>(.*?)</url>', SITEMAP.read_text(encoding='utf-8')):
            loc = unescape(re.search(r'<loc>([^<]+)</loc>', url).group(1))
            listed.add(loc)
            listed.update(f'{loc} (image {unescape(img)})' for img in re.findall(r'<image:loc>([^<]+)</image:loc>', url))
    current = set()
    for loc, _, pictures in addresses():
        current.add(loc)
        current.update(f'{loc} (image {img})' for img in pictures)
    return sorted(current - listed), sorted(listed - current)


def llms_text():
    """llms.txt as it should be: the hand-written top, then the readings."""
    top = LLMS.read_text(encoding='utf-8').split(LLMS_READINGS)[0]
    readings = json.loads((ROOT / 'data' / 'lectio-data.json').read_text(encoding='utf-8'))
    lines = []
    for season, items in readings['seasons'].items():
        for entry in sorted(items, key=lambda e: e.get('published') or ''):
            url = post_address(season, entry)
            note = f'{season}, {entry["published"]}' if entry.get('published') else season
            lines.append(f'- [{entry["title"]}]({url}): {note}')
    return top + LLMS_READINGS + '\n\n' + '\n'.join(lines) + '\n'


def llms_stale():
    return LLMS.read_text(encoding='utf-8') != llms_text()


def main():
    entries = addresses()
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'
             ' xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    for loc, lastmod, pictures in entries:
        lines.append(f'  <url><loc>{escape(loc)}</loc>'
                     + (f'<lastmod>{lastmod}</lastmod>' if lastmod else '')
                     + ''.join(f'<image:image><image:loc>{escape(p)}</image:loc></image:image>' for p in pictures)
                     + '</url>')
    lines.append('</urlset>')
    SITEMAP.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'Wrote sitemap.xml: {len(entries)} addresses.')
    LLMS.write_text(llms_text(), encoding='utf-8')
    print('Wrote the readings in llms.txt.')


if __name__ == '__main__':
    main()
