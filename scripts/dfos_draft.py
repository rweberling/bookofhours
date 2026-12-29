#!/usr/bin/env python3
"""The DFOS copy of a Lectio Terra post, made from its built page.

    python3 scripts/dfos_draft.py lt-0039            # writes the draft
    python3 scripts/dfos_draft.py lt-0039 --out DIR  # somewhere else
    python3 scripts/dfos_draft.py lt-0039 --again    # though dfos.posts has it

Ryan's essays go out to his DFOS space as long posts, emailed to its
subscribers as newsletters (Ryan, 22 December 2026). The connector can
post but not send a newsletter, and a post in Lectio Terra notifies the
space's members, so the import posts each new essay into the private
Drafts topic (`dfos.draftsTopic` in data/syndication.json); Ryan reads
it there, moves it into Lectio Terra (`dfos.topic`) and sends it.

The text is the site's: the post's built page (lectio-terra/<slug>/),
the one rendering of a post, turned into DFOS Markdown in the shape of
Ryan's own copies: each figure inline with its caption (the first
is the cover in his copies, which the connector can't set), the
readings numbered with their citations in bold, verse line by line,
links into the site absolute. Two parts are the newsletter's own and
come from the Substack post as Ryan wrote it, the parts the import
leaves off the site: the moon-and-countdown line at the top (as a
quotation, before the Headnote), and the closing "From The Earthly Book
of Hours" section with its images.

Writes DIR/<post id>.json (title, cover, images, body with
attachment://<key> where each image's media ID goes, the topic) and
DIR/<post id>.md, the body to read. The session then uploads each image
(dfos_create_media_upload, a PUT, dfos_get_media until uploaded), puts
the media IDs in the body, creates the post (dfos_create_post, format
long, title, the cover) and records its ID in `dfos.posts`.
"""
import argparse
import html
import json
import re
import sys
import tempfile
import urllib.request
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag
from markdownify import markdownify

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
from datafile import load  # noqa: E402
import import_substack  # noqa: E402

SITE = 'https://earthlyhours.com'


def post_of(post_id):
    for posts in load('lectio-data')['seasons'].values():
        for post in posts:
            if post['id'] == post_id:
                return post
    sys.exit(f'No post {post_id}')


def absolute(soup):
    for a in soup.find_all('a', href=True):
        if a['href'].startswith('/'):
            a['href'] = SITE + a['href']
        for attr in ('rel', 'target'):
            a.attrs.pop(attr, None)
    for mark in soup.select('a.record-mark'):
        mark.decompose()
    return soup


def md(node):
    """Inline Markdown for a piece of HTML."""
    text = markdownify(str(node), heading_style='ATX', bullets='-', escape_underscores=False,
                       strip=['span'])
    text = re.sub(r'[ \t]+\n', '\n', text)
    return re.sub(r'\n{3,}', '\n\n', text).strip()


def inline(node):
    return md(node).replace('\n\n', ' ').strip()


def bold(text):
    """Bold a citation, with no space inside the asterisks."""
    # A citation set in bold on Substack has its own asterisks already.
    text = text.replace('**', '').strip()
    return f'**{text}**' if text else ''


def verse(li):
    """A verse reading: one line per line, a blank line between stanzas."""
    stanzas, lines = [], []
    for span in li.find_all('span', recursive=False):
        classes = span.get('class') or []
        if 'verse-gap' in classes:
            stanzas.append(lines)
            lines = []
            continue
        indent = re.search(r'--indent:\s*([\d.]+)', span.get('style', ''))
        lead = '\u00a0' * round(float(indent.group(1))) if indent else ''
        lines.append(lead + inline(span))
    stanzas.append(lines)
    return ['\\\n'.join(lines) for lines in stanzas if lines]


def reading(li):
    if 'reading-verse' in (li.get('class') or []):
        return verse(li)
    return [md(p) for p in li.find_all(['p', 'blockquote'], recursive=False) if p.get_text(strip=True)] \
        or [md(li)]


def numbered(n, paragraphs):
    """A numbered list item, its later paragraphs indented to the number."""
    pad = ' ' * (len(str(n)) + 2)
    parts = [paragraphs[0]] + paragraphs[1:]
    item = f'\n\n'.join(parts)
    item = '\n'.join(line if i == 0 or not line else pad + line
                     for i, line in enumerate(item.split('\n')))
    return f'{n}. {item}'


def figure(fig, images, cover=False):
    img = fig.find('img')
    master = img.get('data-master') or img['src'].lstrip('/')
    key = f'fig{len(images) + 1}'
    images.append({'key': key, 'path': master, 'alt': img.get('alt', '')})
    caption = fig.find('figcaption')
    caption_md = inline(caption) if caption else ''
    if cover:
        return key, caption_md
    alt = re.sub(r'[\[\]]', '', img.get('alt', ''))
    return key, f'![{alt}](attachment://{key}){caption_md}'


# The closing section in Substack's own HTML (its heading carries a style,
# which the import's HOURS_SECTION, matched after cleaning, doesn't allow).
CLOSING = re.compile(
    r'<h2[^>]*>\s*✦\s*From\s+(?:<[^>]+>)*the\s+Earthly\s+Book\s+of\s+Hours(?:</[^>]+>)*\s*✦\s*</h2>.*?'
    r'(?=<div class="footnote"|<a [^>]*class="footnote-anchor|<p>Otherwise is a reader-supported|'
    r'<div class="subscription-widget|$)',
    re.S | re.I)


def substack_parts(post):
    """The moon line and the closing section, from the Substack post."""
    slug = import_substack.substack_slug(post)
    body = import_substack.substack_json(f'/api/v1/posts/{slug}').get('body_html') or ''
    moon = ''
    headnote = re.search(r'<h[2-4][^>]*>\s*headnote', body, re.I)
    for paragraph in import_substack.COUNTDOWN_PARAGRAPH.finditer(body[:headnote.start() if headnote else 0]):
        text = html.unescape(re.sub(r'<[^>]+>', '', paragraph.group(1))).strip()
        if (len(text) < 160 and re.search(r'\bmoon\b', text, re.I)
                and re.search(r'days? to|equinox|solstice|cross-quarter', text, re.I)):
            moon = inline(absolute(BeautifulSoup(paragraph.group(0), 'html.parser')))
    section = CLOSING.search(body)
    return moon, section.group(0) if section else ''


def closing(section_html, images):
    """The closing section in Markdown, its images to be uploaded."""
    soup = absolute(BeautifulSoup(section_html, 'html.parser'))
    for hr in soup.find_all('hr'):
        hr.decompose()
    for junk in soup.select('button, svg, .image-link-expand, .subscription-widget-wrap, '
                            '.button-wrapper, p.button-wrapper'):
        junk.decompose()
    for a in soup.select('a.image-link'):
        a.unwrap()
    for picture in soup.find_all('picture'):
        picture.unwrap()
    for source in soup.find_all('source'):
        source.decompose()
    for fig in soup.find_all('figure'):
        container = fig.find_parent('div', class_='captioned-image-container') or fig
        img = container.find('img')
        if not img:
            container.decompose()
            continue
        key = f'fig{len(images) + 1}'
        src = img.get('data-src') or img['src']
        images.append({'key': key, 'url': src, 'alt': img.get('alt') or ''})
        caption = container.find('figcaption')
        container.replace_with(BeautifulSoup(
            f'<p>@@IMG {key}@@{caption.decode_contents() if caption else ""}</p>', 'html.parser'))
    for div in soup.find_all('div'):
        div.unwrap()
    text = md(soup)
    text = re.sub(r'@@IMG (\w+)@@', lambda m: f'![](attachment://{m.group(1)})', text)
    text = re.sub(r'^##\s*✦\s*From\s+\*?The Earthly Book of Hours\*?\s*✦',
                  '## ✦ From The Earthly Book of Hours ✦', text)
    return text


def draft(post_id):
    post = post_of(post_id)
    page = ROOT / post['page'] / 'index.html'
    soup = absolute(BeautifulSoup(page.read_text(encoding='utf-8'), 'html.parser'))
    body = soup.find(id='season-reading-body')
    images, blocks, cover = [], [], None
    moon, section = substack_parts(post)
    readings = 0
    children = [c for c in body.children if isinstance(c, Tag)]
    i = 0
    while i < len(children):
        node = children[i]
        name = node.name
        if name == 'figure':
            # The connector can't set a post's cover, so the first figure
            # goes in the body too; `cover` names it, for setting by hand.
            key, text = figure(node, images)
            if cover is None:
                cover = key
            blocks.append(text)
        elif name in ('h2', 'h3', 'h4'):
            heading = node.get_text(' ', strip=True)
            if heading.lower() == 'headnote' and moon:
                blocks.append(f'> {moon}')
            if heading.lower() == 'readings':
                blocks.append('---')
            blocks.append('#' * int(name[1]) + ' ' + heading)
        elif name == 'ol' and node.find('li') and (
                i + 1 < len(children) and 'reading-citation' in (children[i + 1].get('class') or [])):
            readings += 1
            blocks.append(numbered(readings, reading(node.find('li'))))
            blocks.append(bold(inline(children[i + 1])))
            i += 1
        elif 'reading-citation' in (node.get('class') or []):
            blocks.append(bold(inline(node)))
        elif name == 'p' and not node.get_text(strip=True) and not node.find('img'):
            pass
        else:
            text = md(node)
            if text:
                blocks.append(text)
        i += 1
    if section:
        blocks.append('---')
        blocks.append(closing(section, images))
    kept = []
    for block in blocks:
        if block and not (block == '---' and kept and kept[-1] == '---'):
            kept.append(block)
    text = '\n\n'.join(kept).strip() + '\n'
    config = json.loads((ROOT / 'data' / 'syndication.json').read_text(encoding='utf-8')).get('dfos', {})
    return {
        'post': post_id,
        'title': post['title'],
        'topic': config.get('draftsTopic'),
        'cover': cover,
        'images': images,
        'body': text,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('post')
    parser.add_argument('--out', default=tempfile.gettempdir())
    parser.add_argument('--again', action='store_true', help='even if the post already has a DFOS copy')
    args = parser.parse_args()
    config = json.loads((ROOT / 'data' / 'syndication.json').read_text(encoding='utf-8')).get('dfos', {})
    posted = config.get('posts', {}).get(args.post)
    if posted and not args.again:
        sys.exit(f'{args.post} is already on DFOS ({posted}). --again writes it anyway.')
    result = draft(args.post)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f'{args.post}.json').write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')
    (out / f'{args.post}.md').write_text(result['body'], encoding='utf-8')
    print(f'Wrote {out / args.post}.json and .md: {len(result["images"])} images, cover {result["cover"]}')


if __name__ == '__main__':
    main()
