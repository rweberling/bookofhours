"""An image as Google's image metadata reads it, shared by the record,
day and essay pages (build_records.py, build_days.py,
build_lectio_pages.py) and gathered into the sitemap (build_sitemap.py).

Only pictures whose rights are open (public domain, CC0, CC BY, CC BY-SA)
are described, so Google Images can mark them "Licensable" without
suggesting anyone may reuse a picture still in copyright. Each points to
its record page, which states the rights, as the page to learn about
reuse (acquireLicensePage)."""

from datafile import creators

SITE = 'https://earthlyhours.com'
PD = ('http://rightsstatements.org/vocab/NoC-US/1.0/', 'https://creativecommons.org/publicdomain/')
OPEN = PD + ('https://creativecommons.org/licenses/by/', 'https://creativecommons.org/licenses/by-sa/')


def is_open(rights):
    return bool(rights) and rights.startswith(OPEN)


def person_ld(p):
    out = {'@type': 'Person', 'name': p['name']}
    if p.get('wikidata'):
        out['sameAs'] = f'https://www.wikidata.org/wiki/{p["wikidata"]}'
    return out


def image_ld(r, content_url):
    """An open-rights image record shown at content_url, or None."""
    rights = r.get('rights')
    if not content_url or not is_open(rights) or r.get('media') == 'video':
        return None
    names = [p['name'] for p in creators(r) if p.get('name')]
    credit = ', '.join(names) or None
    if r.get('institution'):
        credit = f'{credit}, {r["institution"]}' if credit else r['institution']
    out = {'@type': 'ImageObject', 'contentUrl': content_url, 'url': content_url,
           'license': rights, 'acquireLicensePage': f'{SITE}/id/{r["id"]}/',
           'creditText': credit, 'creator': [person_ld(p) for p in creators(r) if p.get('name')] or None,
           'caption': r.get('alt')}
    return {k: v for k, v in out.items() if v}
