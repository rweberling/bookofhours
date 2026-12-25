#!/usr/bin/env python3
"""Keep a Wayback Machine copy of every fragile page the collection cites.

Usage:
  python3 scripts/wayback.py            # save up to 30 pages that have no copy
  python3 scripts/wayback.py --list     # only list the fragile links (no network)
  python3 scripts/wayback.py --check    # say which have no copy; save nothing

Run weekly by .github/workflows/wayback.yml (the steward's container can't
reach archive.org; Ryan, 25 December 2026). Fragile means a link outside
the big, stable institutions, DOIs and shops: personal, faculty and
project sites, small societies and galleries, blogs, newsletters,
departmental PDFs. For each one the Internet Archive has no copy of, it
asks Save Page Now for one, a minute apart, at most 20 a run and stopping
after two refusals in a row, so
a long backlog clears over a few weeks. It changes nothing in the
repository; what it did goes to the run's summary (GITHUB_STEP_SUMMARY)
and standard output.
"""
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from datafile import load  # noqa: E402

UA = {'User-Agent': 'EarthlyHours-Wayback/1.0 (archiving the pages a public collection cites)'}
# The big, stable holders: their pages last, or are archived anyway.
STABLE = r'(archive\.org|handle\.net|hathitrust|wikimedia|wikipedia|wikisource|biodiversitylibrary|gutenberg|metmuseum|artic\.edu|rijksmuseum|nga\.gov|si\.edu|loc\.gov|nypl\.org|wellcome|gallica|harvard\.edu|jstor|doi\.org|bookshop|youtube|google\.|clevelandart|nih\.gov|europeana|purl\.org|nal\.usda|britishmuseum|royalacademy|musee-orsay|gardnermuseum|mfa\.org|theatlantic|researchgate|umich\.edu|oah\.org|bnf\.fr|flickr|springer|sagepub|whp-journals|wmo\.int|uh\.edu|lacma|louvre|rmg\.co\.uk|dia\.org|sciencemuseumgroup|proquest|patents|phillipscollection|fitzmuseum|vassar|emuseum\.com|thedigitalwalters|amherst\.edu|walden\.org|sothebys|space\.com|usgs\.gov|nasa\.gov|cornell\.edu|digitalcommonwealth|manchester\.ac\.uk|brown\.edu|uchicago\.edu|diglib\.hab\.de|centrepompidou)'
LIMIT, PAUSE = 20, 60


def links():
    """Every cited, copy and caption link on the shown readings and images."""
    found = set()

    def add(url):
        url = html.unescape(url).strip()
        if url.startswith('http'):
            found.add(url)

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == 'url' and isinstance(v, str):
                    add(v)
                elif k in ('display', 'caption') and isinstance(v, str):
                    for u in re.findall(r'href="([^"]+)"', v):
                        add(u)
                else:
                    walk(v)
        elif isinstance(o, list):
            for x in o:
                walk(x)

    for name in ('readings', 'images'):
        for r in load(name):
            if not r.get('draft'):
                walk({'citation': r.get('citation') or {}, 'links': r.get('links'),
                      'locator': r.get('locator'), 'caption': r.get('caption')})
    return sorted(u for u in found if not re.search(STABLE, u))


def get(url, timeout=60):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout)


def has_copy(url):
    """True, False, or None when the archive didn't answer."""
    try:
        data = json.load(get('https://archive.org/wayback/available?url=' + urllib.parse.quote(url, safe='')))
        return bool((data.get('archived_snapshots') or {}).get('closest'))
    except Exception:
        return None


def save(url):
    try:
        response = get('https://web.archive.org/save/' + url, timeout=120)
        return f'saved ({response.status})'
    except urllib.error.HTTPError as e:
        return f'refused ({e.code})'
    except Exception as e:
        return f'failed ({str(e)[:60]})'


def main():
    fragile = links()
    if '--list' in sys.argv:
        print('\n'.join(fragile))
        print(f'{len(fragile)} fragile links')
        return
    missing, unknown = [], []
    for url in fragile:
        state = has_copy(url)
        (missing if state is False else unknown if state is None else []).append(url)
        time.sleep(1.5)
    lines = [f'{len(fragile)} fragile links; {len(fragile) - len(missing) - len(unknown)} have a copy, '
             f'{len(missing)} have none' + (f', {len(unknown)} unanswered' if unknown else '') + '.']
    if '--check' not in sys.argv:
        # The archive refuses anonymous saves that come too fast (the first
        # run, 25 December 2026: five saved 15 seconds apart, then fifteen
        # refused). So one a minute, and after two refusals in a row it
        # stops: the rest wait for next week.
        done, refusals = 0, 0
        for url in missing[:LIMIT]:
            if done:
                time.sleep(PAUSE)
            result = save(url)
            done += 1
            lines.append(f'- {result}: {url}')
            print(lines[-1], flush=True)
            refusals = 0 if result.startswith('saved') else refusals + 1
            if refusals >= 2:
                lines.append('Stopped after two refusals in a row; the archive limits how fast it takes saves.')
                break
        left = len(missing) - done
        if left > 0:
            lines.append(f'{left} more next week.')
    else:
        lines += [f'- no copy: {u}' for u in missing]
    text = '\n'.join(lines)
    print(text)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as f:
            f.write('## Wayback\n\n' + text + '\n')


if __name__ == '__main__':
    main()
