"""Read and write the collection's JSON files in data/, keeping their layout.

Scripts that change data/ save through save(), which writes the same
hand-editable layout as the files already have: two-space indentation,
with short lists and small objects kept on one line. The text is checked
to parse back to exactly the same data before anything is written, so a
failed save never leaves a file half-written.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'

# The credit line carried by the site's machine-readable copies (the
# record JSON, today/today.json, the feeds' <copyright>) and llms.txt, so
# whoever quotes the book, an AI answer included, can lead back to it
# (Ryan, 18 December 2026). Change it here and in llms.txt together.
SUPPORT_URL = 'https://earthlyhours.com/editions.html'
CREDIT = ('From The Earthly Book of Hours by Ryan Weberling, earthlyhours.com. '
          'Please credit it and link the page you quote. The book is kept by its '
          f'readers: the calendar, postcards and editions are at {SUPPORT_URL}')
FEED_CREDIT = ('The Earthly Book of Hours by Ryan Weberling (earthlyhours.com). '
               f'Credit and link when quoting; support the book at {SUPPORT_URL}')

_SCALAR = r'(?:"(?:[^"\\\n]|\\.)*"|-?[\d.]+|null|true|false)'
_PAIR = r'"[^"\n]+": ' + _SCALAR
_OBJ = re.compile(r'\{\n\s*(' + _PAIR + r'(?:,\n\s*' + _PAIR + r')*)\n\s*\}')
_ITEM = r'(?:' + _SCALAR + r'|\{ [^\n]* \})'
_LIST = re.compile(r'\[\n\s*(' + _ITEM + r'(?:,\n\s*' + _ITEM + r')*)\n\s*\]')
_WIDTH = 90


def dumps(obj):
    text = json.dumps(obj, ensure_ascii=False, indent=2)

    def inline_list(m):
        joined = '[' + ', '.join(re.split(r',\n\s*', m.group(1))) + ']'
        return joined if len(joined) <= _WIDTH else m.group(0)

    def inline_obj(m):
        joined = '{ ' + ', '.join(re.split(r',\n\s*', m.group(1))) + ' }'
        return joined if len(joined) <= _WIDTH else m.group(0)

    text = _LIST.sub(inline_list, text)
    text = _OBJ.sub(inline_obj, text)
    text = _LIST.sub(inline_list, text)
    return re.sub(r'\[\n\s*\]', '[]', text) + '\n'


def creators(rec):
    """An image's makers as a list: its `creator` is one person
    ({"id", "name"}) or, where there are several, a list of them."""
    c = rec.get('creator')
    return [p for p in c if p] if isinstance(c, list) else [c] if c else []


def creator_names(rec):
    """The makers' names as a phrase: "A", "A and B", "A, B and C"."""
    names = [p['name'] for p in creators(rec) if p.get('name')]
    return ' and '.join(names) if len(names) < 3 else ', '.join(names[:-1]) + ' and ' + names[-1]


def load(name):
    if name == 'lectio-data':
        return load_posts()
    records = json.loads((DATA / f'{name}.json').read_text())
    if name in EDITION_HOLDERS:
        join_editions(records)
    return records


def save(name, obj):
    if name == 'lectio-data':
        return save_posts(obj)
    if name in EDITION_HOLDERS:
        obj = split_editions(obj)
    _write(name, obj)


def _write(name, obj):
    text = dumps(obj)
    if json.loads(text) != obj:
        raise ValueError(f'formatting data/{name}.json changed its contents; nothing written')
    (DATA / f'{name}.json').write_text(text)


# The editions. Each edition is written once, in data/editions.json (a
# list, in ID order); a reading's citation (and any edition it quotes,
# citation.quotes) and an image name theirs by ID: "edition": "e-0045".
# load() puts the whole edition back in place of the ID, one shared object
# for every record in that load that names it, so scripts read and change
# editions as before; save() takes each back out to editions.json.
# Since 11 December 2026 (Ryan: merge the copies), when 31 editions were
# copied onto two to four records each.
#
# save() writes an edition only where this load changed it, merging that
# change onto the file as it stands: a script that loads, runs for a
# while and saves can't put back an edition another session changed
# meanwhile, and saving readings and then images from one run doesn't
# write a stale copy over the first. Two different changes to one field
# stop the save.
EDITIONS = DATA / 'editions.json'
EDITION_HOLDERS = ('readings', 'images')
_loaded = {}   # id(records) -> (records, {edition id: its JSON when loaded})


def _holders(record):
    """The places in a record that hold an edition: an image itself; a
    reading's citation, and each passage the citation quotes."""
    if 'citation' in record:
        cit = record.get('citation') or {}
        return [cit] + [q for q in cit.get('quotes') or [] if isinstance(q, dict)]
    return [record]


def load_editions():
    return {e['id']: e for e in json.loads(EDITIONS.read_text())}


def join_editions(records, editions=None):
    import copy
    editions = load_editions() if editions is None else editions
    shared = {}
    for record in records:
        for holder in _holders(record):
            ref = holder.get('edition')
            if isinstance(ref, str):
                if ref not in editions:
                    raise ValueError(f'{record.get("id")}: edition {ref} is not in data/editions.json')
                if ref not in shared:
                    shared[ref] = copy.deepcopy(editions[ref])
                holder['edition'] = shared[ref]
    _loaded[id(records)] = (records, {k: json.dumps(v, sort_keys=True) for k, v in shared.items()})
    return records


def _merge(eid, before, now, mine):
    """Put this load's change to an edition (from before to mine) onto the
    edition as it stands in the file (now)."""
    if now == before:
        return mine
    out = dict(now)
    for key in list(dict.fromkeys([*before, *mine])):
        if before.get(key) == mine.get(key):
            continue
        if key == 'identifiers' and isinstance(mine.get(key), dict) and isinstance(now.get(key), dict):
            out[key] = _merge(eid, before.get(key) or {}, now[key], mine[key])
            continue
        if now.get(key) not in (before.get(key), mine.get(key)):
            raise ValueError(f'{eid}: "{key}" was changed both here and in data/editions.json since loading; nothing written')
        if key in mine:
            out[key] = mine[key]
        else:
            out.pop(key, None)
    # Keep the field order of this load's copy, where it has the field.
    return {**{k: out[k] for k in mine if k in out}, **{k: v for k, v in out.items() if k not in mine}}


def split_editions(records):
    """records as data/<name>.json stores them, each edition back to its
    ID; editions this load added or changed are written to editions.json."""
    import copy
    seen = _loaded.get(id(records))
    before = seen[1] if seen and seen[0] is records else {}
    stored = load_editions()
    changed = False
    out = copy.deepcopy(records)
    for record in out:
        for holder in _holders(record):
            ed = holder.get('edition')
            if not isinstance(ed, dict):
                continue
            eid = ed.get('id')
            if not eid:
                raise ValueError(f'{record.get("id")}: an edition with no id')
            text = json.dumps(ed, sort_keys=True)
            if eid not in stored:
                stored[eid] = ed
                changed = True
            elif before.get(eid) != text and json.dumps(stored[eid], sort_keys=True) != text:
                old = json.loads(before[eid]) if eid in before else stored[eid]
                stored[eid] = _merge(eid, old, stored[eid], ed)
                changed = True
            holder['edition'] = eid
    if changed:
        _write('editions', [stored[k] for k in sorted(stored)])
    # What was just saved is the new starting point for this load.
    shared = {}
    for record in records:
        for holder in _holders(record):
            ed = holder.get('edition')
            if isinstance(ed, dict):
                shared[ed['id']] = json.dumps(stored[ed['id']], sort_keys=True)
    _loaded[id(records)] = (records, shared)
    return out


# The Lectio Terra posts. data/lectio-data.json holds each post's record;
# its text as it came from Substack (bodyHtml) is kept beside it, a file a
# post, in data/substack/<post id>.html, so the pages, which don't use it,
# don't download it. load_posts() puts each text back on its post and
# save_posts() takes it off again, so scripts see the posts whole.
# The file keeps the plain two-space layout it has always had.
POSTS = DATA / 'lectio-data.json'


def _posts(data):
    return [e for entries in data.get('seasons', {}).values() for e in entries]


def load_posts(path=POSTS):
    path = Path(path)
    data = json.loads(path.read_text(encoding='utf-8'))
    folder = path.parent / 'substack'
    for entry in _posts(data):
        original = folder / f'{entry["id"]}.html'
        if 'bodyHtml' not in entry and original.exists():
            entry['bodyHtml'] = original.read_text(encoding='utf-8')
    return data


def save_posts(data, path=POSTS):
    path = Path(path)
    folder = path.parent / 'substack'
    folder.mkdir(exist_ok=True)
    stripped = json.loads(json.dumps(data))
    for entry in _posts(stripped):
        if 'bodyHtml' not in entry:
            continue
        original = folder / f'{entry["id"]}.html'
        text = entry.pop('bodyHtml')
        if not original.exists() or original.read_text(encoding='utf-8') != text:
            original.write_text(text, encoding='utf-8')
    path.write_text(json.dumps(stripped, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


FOOTNOTE_REF = re.compile(r'<a href="#footnote-(\d+)"[^>]*>\1</a>')


def text_with_notes(reading):
    """A reading's text for pages and feeds outside the Seasons page (the
    record pages, year.xml): each footnote reference a raised number, the
    notes after it in small type. The post pages have their own
    (post_render.py)."""
    text = FOOTNOTE_REF.sub(lambda m: f'<sup>{m.group(1)}</sup>', reading.get('text') or '')
    for note in reading.get('footnotes') or []:
        body = re.sub(r'^\s*<p>|</p>\s*$', '', note['text'])
        text += f'<p class="record-footnote"><small>{note["marker"]}. {body}</small></p>'
    return text
