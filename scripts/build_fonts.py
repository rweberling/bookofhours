#!/usr/bin/env python3
"""Make the web fonts the site serves from the full fonts in fonts/*/source/.

Usage:
  python3 scripts/build_fonts.py           # write the served files
  python3 scripts/build_fonts.py --check   # only say whether they cover the site

The full fonts carry alphabets the site never prints (Cyrillic, much of
Vietnamese and more), and they were the largest thing every page
downloaded (the steward's performance review, 25 December 2026). So the
site serves subsets: the Latin alphabet with its extensions and accents,
Greek, punctuation, arrows, rules and dingbats, plus every character that
the site's own text uses (the data, the built pages, the scripts and the
styles). GL-Morris is served whole, as WOFF2 rather than .otf.

A new reading in another alphabet (Cyrillic, say) would show those
letters in a fallback font until this is run again; --check names any
character the site uses that a served font lacks but its full font has.
The print editions use the full fonts (scripts/edition_mockup).

Needs fontTools and brotli (pip install fonttools brotli).
"""
import glob
import html
import re
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

REPO = Path(__file__).resolve().parent.parent
FONTS = REPO / 'fonts'
SUBSET = ['cormorant-garamond/CormorantGaramond-Variable.woff2',
          'cormorant-garamond/CormorantGaramond-Italic-Variable.woff2',
          'im-fell/IMFellEnglish-Roman.woff2',
          'im-fell/IMFellEnglish-Italic.woff2',
          'im-fell/IMFellEnglishSC.woff2']
WHOLE = {'gl-morris/GL-Morris.otf': 'gl-morris/GL-Morris.woff2'}
RANGES = ('U+0000-024F,U+02B0-02FF,U+0300-036F,U+0370-03FF,U+1E00-1EFF,'
          'U+2000-206F,U+2070-209F,U+20A0-20CF,U+2100-214F,U+2190-21FF,'
          'U+2200-22FF,U+2500-257F,U+25A0-25FF,U+2700-27BF,U+FB00-FB06,'
          'U+FEFF,U+FFFD')


def site_characters():
    files = (glob.glob(str(REPO / 'data' / '*.json')) + glob.glob(str(REPO / 'data' / 'substack' / '*.html'))
             + glob.glob(str(REPO / 'partials' / '*.html')) + glob.glob(str(REPO / '*.js'))
             + glob.glob(str(REPO / 'css' / '*.css'))
             + [f for f in glob.glob(str(REPO / '**' / '*.html'), recursive=True)
                if '/worker/' not in f and '/node_modules/' not in f and '/scripts/' not in f])
    chars = set()
    for f in files:
        text = html.unescape(Path(f).read_text(encoding='utf-8', errors='ignore'))
        text = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), text)
        chars |= set(text)
    return {c for c in chars if ord(c) >= 32}


def unicodes(chars):
    out = set()
    for part in RANGES.split(','):
        a, _, b = part[2:].partition('-')
        out |= set(range(int(a, 16), int(b or a, 16) + 1))
    return out | {ord(c) for c in chars}


def missing(chars):
    """Characters the site uses that a served font lacks but its source has."""
    out = {}
    for rel in SUBSET:
        src = FONTS / Path(rel).parent / 'source' / Path(rel).name
        full, served = TTFont(src).getBestCmap(), TTFont(FONTS / rel).getBestCmap()
        lost = sorted(c for c in chars if ord(c) in full and ord(c) not in served)
        if lost:
            out[rel] = lost
    return out


def main():
    chars = site_characters()
    if '--check' in sys.argv:
        lost = missing(chars)
        for rel, cs in lost.items():
            print(f'{rel} lacks {"".join(cs)}: run python3 scripts/build_fonts.py')
        if not lost:
            print(f'The served fonts cover all {len(chars)} characters the site uses.')
        sys.exit(1 if lost else 0)
    keep = unicodes(chars)
    for rel in SUBSET:
        src = FONTS / Path(rel).parent / 'source' / Path(rel).name
        options = subset.Options()
        options.layout_features = ['*']
        options.name_IDs = ['*']
        options.notdef_outline = True
        options.flavor = 'woff2'
        font = TTFont(src)
        sub = subset.Subsetter(options)
        sub.populate(unicodes=keep)
        sub.subset(font)
        font.flavor = 'woff2'
        font.save(FONTS / rel)
        print(f'{rel}: {src.stat().st_size // 1024} KB -> {(FONTS / rel).stat().st_size // 1024} KB')
    for src_rel, out_rel in WHOLE.items():
        src = FONTS / Path(src_rel).parent / 'source' / Path(src_rel).name
        font = TTFont(src)
        font.flavor = 'woff2'
        font.save(FONTS / out_rel)
        print(f'{out_rel}: {src.stat().st_size // 1024} KB -> {(FONTS / out_rel).stat().st_size // 1024} KB')


if __name__ == '__main__':
    main()
