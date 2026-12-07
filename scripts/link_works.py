#!/usr/bin/env python3
"""Link editions to the Wikidata item for the work they are an edition of.

Usage:
  python3 scripts/link_works.py           # report what it would add
  python3 scripts/link_works.py --write   # add the confident matches

An edition's identifiers point to the records for that edition (HathiTrust,
OCLC, ISBN); its "wikidata" points to the work itself (data/README.md, What
an edition holds): To the Lighthouse, whatever printing was quoted. The work's
item leads on to its other editions, translations and library records.

A match is written only when it is confident:

  - a book: among the works Wikidata gives each linked author (P50), exactly
    one whose English label has the same main title as the edition (words
    compared without case, accents, punctuation or a subtitle). Items that
    are themselves editions or translations (they have "edition or
    translation of", P629, or are classed as a version, edition or
    translation, Q3331189, as the Biodiversity Heritage Library's imported
    records are) are left out: the link is to the work. So are single
    poems (Q5185279), since an edition is a book and its work the book,
    nor any item Wikidata describes as a "poem" (some are classed only as
    literary works), and single copies of a book (Q53731850).
  - an article with a DOI: the Wikidata item carrying that DOI (P356).

Everything else is listed with its candidates for a person to choose, and
nothing already linked is changed. An edition shared by several records is
written on every copy. The query service may allow only one request a
minute, so the authors go in batches with a pause between.
"""

import json
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from collections import defaultdict

from datafile import load, save

AGENT = 'EarthlyHours/1.0 (https://earthlyhours.com; linking works to Wikidata)'
BATCH = 25          # authors (or DOIs) per query
PAUSE = 65          # seconds between queries

WORKS = '''SELECT ?author ?work ?label ?desc WHERE {
  VALUES ?author { %s }
  ?work wdt:P50 ?author ; rdfs:label ?label .
  FILTER(LANG(?label) = "en")
  OPTIONAL { ?work schema:description ?desc . FILTER(LANG(?desc) = "en") }
  FILTER NOT EXISTS { ?work wdt:P629 ?of }
  FILTER NOT EXISTS { ?work wdt:P31 wd:Q3331189 }
  FILTER NOT EXISTS { ?work wdt:P31 wd:Q5185279 }
  FILTER NOT EXISTS { ?work wdt:P31 wd:Q53731850 }
}'''
DOIS = '''SELECT ?doi ?work WHERE {
  VALUES ?doi { %s }
  ?work wdt:P356 ?doi .
}'''


def words(text):
    text = unicodedata.normalize('NFKD', re.sub(r'<[^>]+>', '', text or '')).encode('ascii', 'ignore').decode().lower()
    text = re.split(r'[:;(]|, or,? ', text)[0]
    text = re.sub(r',?\s*vol(ume)?\.?\s*[0-9ivxlc]+$', '', text.strip())
    return tuple(re.sub(r'[^a-z0-9 ]+', ' ', text).split())


def query(sparql):
    url = 'https://query.wikidata.org/sparql?' + urllib.parse.urlencode({'query': sparql, 'format': 'json'})
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers={'User-Agent': AGENT})
            with urllib.request.urlopen(request, timeout=180) as response:
                return json.load(response)['results']['bindings']
        except Exception as error:
            print(f'  query failed ({error}); waiting', file=sys.stderr)
            time.sleep(PAUSE)
    return []


def editions(readings, images):
    """{e- ID: [edition copy, ...]} for every edition shown on the site."""
    copies = defaultdict(list)
    for r in readings:
        if not r.get('draft') and (r.get('citation') or {}).get('edition'):
            copies[r['citation']['edition']['id']].append((r['id'], r['citation']['edition']))
    for img in images:
        if not img.get('draft') and img.get('edition'):
            copies[img['edition']['id']].append((img['id'], img['edition']))
    return copies


def main(args):
    write = '--write' in args
    readings, images = load('readings'), load('images')
    copies = editions(readings, images)
    todo = {eid: held for eid, held in copies.items()
            if not (held[0][1].get('identifiers') or {}).get('wikidata')}

    books, articles = {}, {}
    for eid, held in todo.items():
        edition = held[0][1]
        doi = (edition.get('identifiers') or {}).get('doi')
        if edition.get('type') == 'article' and doi:
            articles[eid] = doi.upper()
            continue
        authors = [c['wikidata'] for c in edition.get('contributors') or []
                   if c.get('role') == 'author' and c.get('wikidata')]
        if authors and words(edition.get('title')):
            books[eid] = authors

    found, unsure = {}, {}

    # Articles: the item that carries the DOI.
    dois = sorted(set(articles.values()))
    for start in range(0, len(dois), BATCH):
        if start:
            time.sleep(PAUSE)
        batch = dois[start:start + BATCH]
        rows = query(DOIS % ' '.join(json.dumps(d) for d in batch))
        by_doi = defaultdict(set)
        for row in rows:
            by_doi[row['doi']['value']].add(row['work']['value'].rsplit('/', 1)[-1])
        for eid, doi in articles.items():
            if doi in batch:
                hits = by_doi.get(doi, set())
                if len(hits) == 1:
                    found[eid] = hits.pop()
                elif hits:
                    unsure[eid] = sorted(hits)

    # Books: the author's one work with the same main title.
    authors = sorted({a for alist in books.values() for a in alist})
    works = defaultdict(set)      # (author, title words) -> {QID}
    if dois and authors:
        time.sleep(PAUSE)
    for start in range(0, len(authors), BATCH):
        if start:
            time.sleep(PAUSE)
        print(f'  searching authors {start + 1}–{min(start + BATCH, len(authors))} of {len(authors)}', file=sys.stderr)
        batch = authors[start:start + BATCH]
        rows = query(WORKS % ' '.join(f'wd:{a}' for a in batch))
        for row in rows:
            author = row['author']['value'].rsplit('/', 1)[-1]
            # A single poem classed only as a literary work (Auden's "The
            # Shield of Achilles", Q7763808, 7 December 2026): its
            # description gives it away. "poems" (a collection) still counts.
            if re.search(r'\bpoem\b', row.get('desc', {}).get('value', ''), re.I):
                continue
            works[(author, words(row['label']['value']))].add(row['work']['value'].rsplit('/', 1)[-1])
    for eid, alist in books.items():
        title = words(todo[eid][0][1].get('title'))
        hits = set().union(*(works.get((a, title), set()) for a in alist))
        if len(hits) == 1:
            found[eid] = hits.pop()
        elif hits:
            unsure[eid] = sorted(hits)

    for eid, qid in sorted(found.items()):
        held = todo[eid]
        for _, copy in held:
            copy.setdefault('identifiers', {})['wikidata'] = qid
        print(f'linked: {eid} {held[0][1].get("title")!r} → {qid} ({", ".join(o for o, _ in held)})')
    print(f'\n{len(found)} linked; {len(unsure)} with more than one candidate; '
          f'{len(todo) - len(found) - len(unsure)} with none (or no linked author to search by).')
    for eid, qids in sorted(unsure.items()):
        print(f'  {eid} {todo[eid][0][1].get("title")!r}: {", ".join(qids)}')
    if write:
        save('readings', readings)
        save('images', images)
        print('\nSaved. Now run python3 scripts/check_data.py.')
    else:
        print('\nNothing saved; add --write to save.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
