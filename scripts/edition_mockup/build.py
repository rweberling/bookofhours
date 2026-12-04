"""A mockup of The Hours as a book: print PDF (6x9 in) and EPUB, for two watches.

Not part of the site build. Usage:
  python3 scripts/edition_mockup/build.py OUTDIR [hour ...]   (default: hush convivium)
  LANG=C.UTF-8 node scripts/edition_mockup/render.js OUTDIR    (cover, PDF, EPUB screens)
  python3 scripts/edition_mockup/build.py OUTDIR [hour ...]   (again, to take in the cover)
then zip OUTDIR/epub (mimetype first, stored) into an .epub.

Layout (Ryan, 3 December 2026): one image facing one reading; readings set in
the page's optical middle, sized by length; each hour opens on its phenomena
and name, and closes on its shortest reading with the versicle under it.
Next: refine the layout, then try an IDML for Affinity Publisher.
"""
import json, re, os, shutil, zipfile, html, sys
from PIL import Image
REPO=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT=os.path.abspath(sys.argv[1]) if len(sys.argv)>1 else sys.exit(__doc__)
os.makedirs(OUT,exist_ok=True)
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)),'cover.html'),OUT)
R={x['id']:x for x in json.load(open(f'{REPO}/data/readings.json'))}
I={x['id']:x for x in json.load(open(f'{REPO}/data/images.json'))}
W=json.load(open(f'{REPO}/data/writing.json'))
V={h['id']:h for h in json.load(open(f'{REPO}/data/vocab.json'))['hours']}
HOURS=sys.argv[2:] or ['hush','convivium']
def tagged(x,h): return h in [t if isinstance(t,str) else t['id'] for t in x.get('tags',{}).get('hours',[])]
def live(d): return sorted([x for x in d if x.get('shownIn')=='hours' and not x.get('draft')], key=lambda x:x['id'])
def unlink(s): return re.sub(r'</?a\b[^>]*>','',s)
def clock(h):
    def f(n): return {0:'midnight',12:'noon'}.get(n%24, f'{n%12} {"a.m." if n<12 else "p.m."}')
    return f"{f(h['startHour'])} to {f(h['endHour'])}"
os.makedirs(f'{OUT}/img',exist_ok=True)
def img(x):
    src=f"{REPO}/{x['file']}"; name=os.path.basename(x['file']).rsplit('.',1)[0]+'.jpg'
    dst=f'{OUT}/img/{name}'
    if not os.path.exists(dst):
        im=Image.open(src).convert('RGB'); im.thumbnail((2000,2000)); im.save(dst,quality=88)
    return name
def para(text, verse):
    text=text.strip()
    if verse:
        out=[]
        for st in text.split('<br><br>'):
            out.append('<p class="stanza">'+''.join(f'<span class="line">{l}</span>' for l in st.split('<br>'))+'</p>')
        return ''.join(out)
    return ''.join(f'<p>{p.strip()}</p>' for p in text.split('<br><br>') if p.strip())

def words(r): return len(re.sub('<[^>]+>',' ',r['text']).split())
def hour(h):
    allW=[x for x in W if x.get('shownIn')=='hours' and tagged(x,h)]
    vers=[x for x in allW if x.get('kind')=='versicle'][0]
    phen=sorted([x for x in allW if x.get('kind')=='phenomenon'],key=lambda x:x['place'])
    reads=[x for x in live(R.values()) if tagged(x,h)]
    imgs=[x for x in live(I.values()) if tagged(x,h)]
    return dict(id=h,label=V[h]['label'],sub=V[h]['subtitle'],clock=clock(V[h]),
        versicle=re.sub(r'</?p>','',vers['text']),phen=[p['text'] for p in phen],
        pairs=sorted(zip(imgs,reads),key=lambda p:p[1] is min(reads,key=words)))

def hour_html(H, epub=False):
    o=[]
    sep='<span class="sep">✦</span>'
    o.append(f'''<section class="phen-page" epub:type="epigraph">
<p class="label">In this hour</p>
<p class="phen">{sep.join(H["phen"])}</p></section>''')
    o.append(f'''<section class="opener" id="{H["id"]}">
<p class="label">The Hours</p>
<h1>{H["label"]}</h1>
<p class="sub">{H["sub"]} <span class="dot">·</span> {H["clock"]}</p>
<p class="asterism">✦<br/>✦ ✦</p></section>''')
    last=len(H['pairs'])
    for n,(i,r) in enumerate(H['pairs'],1):
        verse=bool(r.get('display',{}).get('verse'))
        wc=words(r); size='brief' if wc<60 else ('mid' if wc<170 else 'long')
        short=(not verse) and len(re.sub("<[^>]+>","",r["text"].split("<br><br>")[0]))<70
        cls=' '.join(['reading',size]+(['verse'] if verse else [])+(['short'] if short else [])+(['close'] if n==last else []))
        o.append(f'''<figure class="plate"><img src="{"../" if epub else ""}img/{img(i)}" alt="{html.escape(i.get("alt",""))}"/>
<figcaption>{unlink(i["caption"])}</figcaption></figure>''')
        tail=''
        if n==last:
            tail=f'''<p class="asterism">✦<br/>✦ ✦</p><p class="versicle"><span class="v">℣</span>{H["versicle"]}</p>'''
        o.append(f'''<section class="{cls}"><div class="inner">{'<p class="label">The close of the hour</p>' if n==last else ''}<div class="text">{para(r["text"],verse)}</div>
<p class="cite">{unlink(r["citation"]["display"])}</p>{tail}</div></section>''')
    return '\n'.join(o)
HRS=[hour(h) for h in HOURS]
json.dump([{**h,'pairs':[(i['id'],r['id']) for i,r in h['pairs']]} for h in HRS],open(f'{OUT}/plan.json','w'),indent=1,ensure_ascii=False)

# ---------- shared type CSS ----------
def fonts(prefix):
    return f'''
@font-face{{font-family:"Fell";src:url("{prefix}IMFellEnglish-Roman.woff2")}}
@font-face{{font-family:"Fell";font-style:italic;src:url("{prefix}IMFellEnglish-Italic.woff2")}}
@font-face{{font-family:"FellSC";src:url("{prefix}IMFellEnglishSC.woff2")}}
@font-face{{font-family:"Morris";src:url("{prefix}GL-Morris.otf")}}
@font-face{{font-family:"Cormorant";font-weight:300 700;src:url("{prefix}CormorantGaramond-Variable.woff2")}}
@font-face{{font-family:"Cormorant";font-style:italic;font-weight:300 700;src:url("{prefix}CormorantGaramond-Italic-Variable.woff2")}}
@font-face{{font-family:"Fraunces";font-weight:300;font-style:italic;src:url("{prefix}Fraunces9pt-LightItalic.woff2")}}
@font-face{{font-family:"Fraunces";font-weight:300;src:url("{prefix}Fraunces9pt-Light.woff2")}}
@font-face{{font-family:"Star";unicode-range:U+2726;src:url("{prefix}EarthlyStar.woff2")}}
'''
FONTFILES=['im-fell/IMFellEnglish-Roman.woff2','im-fell/IMFellEnglish-Italic.woff2','im-fell/IMFellEnglishSC.woff2','gl-morris/GL-Morris.otf','cormorant-garamond/CormorantGaramond-Variable.woff2','cormorant-garamond/CormorantGaramond-Italic-Variable.woff2','fraunces/Fraunces9pt-LightItalic.woff2','fraunces/Fraunces9pt-Light.woff2','earthly-star/EarthlyStar.woff2']
os.makedirs(f'{OUT}/fonts',exist_ok=True)
for f in FONTFILES: shutil.copy(f'{REPO}/fonts/{f}',f'{OUT}/fonts/')

TYPE='''
:root{--red:#8b2020;--gold:#8b6914;--ink:#1c1510;--faint:#6b5744}
body{color:var(--ink);font-family:"Star","Fell",Georgia,serif}
.label{font-family:"Star","FellSC",serif;letter-spacing:.14em;text-transform:lowercase;color:var(--faint);text-align:center;margin:0}
.opener{text-align:center}
.opener h1{font-family:"Star","Morris",serif;font-weight:normal;color:var(--red);margin:0;line-height:1}
.opener .sub{font-family:"Cormorant",serif;font-style:italic;color:var(--faint);margin:.4em 0 0}
.opener .dot{color:var(--gold)}
.asterism{font-family:"Star",serif;color:var(--gold);line-height:1.05;text-align:center}
.versicle{font-family:"Star","Fraunces",serif;font-weight:300;line-height:1.55;text-align:center}
.versicle .v{font-family:"Fell",serif;color:var(--red);margin-right:.45em}
.phen-page{text-align:center}
.phen{font-family:"Star","Fraunces",serif;font-weight:300;font-style:italic;color:var(--faint);line-height:1.7;letter-spacing:.02em}
.phen .sep{display:block;font-style:normal;color:var(--gold);font-size:.55em;margin:.35em 0}
.plate{margin:0;text-align:center}
.plate img{max-width:100%}
.plate figcaption{font-family:"Cormorant",serif;font-weight:500;color:var(--faint);line-height:1.35;text-align:center}
.reading .text p{margin:0;text-indent:1.3em;line-height:1.48;hyphens:auto}
.reading .text p:first-child{text-indent:0}
.reading .text p:first-child::first-letter{font-family:"Morris",serif;color:var(--red);float:left;font-size:3.3em;line-height:.82;margin:.06em .08em 0 0}
.reading.verse .text p:first-child::first-letter,.reading.short .text p:first-child::first-letter{float:none;font-size:1.7em;line-height:0;margin:0 .03em 0 0}
.reading.verse .stanza{text-indent:0;margin:0 0 .9em}
.reading.verse .line{display:block;padding-left:1.4em;text-indent:-1.4em}
.cite{font-family:"Cormorant",serif;font-weight:500;color:var(--faint);text-align:right;margin-top:1.1em;line-height:1.35}
.cite::before{content:"— "}
'''
# ---------- PRINT ----------
PRINT=fonts('fonts/')+TYPE+'''
@page{size:6in 9in;margin:.85in .7in .95in .85in;
  @bottom-center{content:counter(page);font-family:"Cormorant",serif;font-size:9.5pt;color:#6b5744}}
@page :left{margin-left:.7in;margin-right:.85in}
@page :right{margin-left:.85in;margin-right:.7in}
@page bare{@bottom-center{content:none}}
@page plate{}
@page hush{@top-center{content:"Hush";font-family:"FellSC",serif;font-size:9pt;letter-spacing:.14em;color:#8b2020}}
@page convivium{@top-center{content:"Convivium";font-family:"FellSC",serif;font-size:9pt;letter-spacing:.14em;color:#8b2020}}
html{-webkit-print-color-adjust:exact}
body{margin:0;font-size:11pt}
.front{page:bare;break-after:page;height:7.1in;display:flex;flex-direction:column;justify-content:center;text-align:center}
.front h1{font-family:"Morris",serif;font-weight:normal;color:#8b2020;font-size:30pt;line-height:1.15;margin:0}
.front.half h1{font-size:18pt;color:#1c1510}
.front .by{font-family:"Cormorant",serif;font-style:italic;font-size:13pt;color:#6b5744;margin-top:1.2em}
.front{position:relative}.front .note{font-family:"Cormorant",serif;font-size:10pt;color:#6b5744;position:absolute;bottom:0;left:0;right:0}
.blank{page:bare;break-after:page;height:1px}
.phen-page{page:bare;break-before:left;height:7.1in;display:flex;flex-direction:column;justify-content:center}
.phen-page .label{font-size:10pt;margin-bottom:1.4em}
.phen{font-size:12.5pt;margin:0 .2in}
.opener{page:bare;break-before:right;height:7.1in;display:flex;flex-direction:column;justify-content:center}
.opener .label{font-size:10pt;margin-bottom:.9em}
.opener h1{font-size:46pt}
.opener .sub{font-size:13pt}
.asterism{font-size:8pt;margin:2.2em 0}
.versicle{font-size:12.5pt;margin:0 .25in}
.plate{break-before:left;height:7.1in;display:flex;flex-direction:column;justify-content:center;align-items:center}
.plate img{max-height:5.9in;max-width:4.45in;object-fit:contain}
.plate figcaption{font-size:9.5pt;margin-top:.9em;max-width:4in}
.reading{break-before:right;height:7.1in;display:flex;flex-direction:column}
.reading::before{content:"";flex:1}.reading::after{content:"";flex:1.6}
.reading.long::before{flex:0 0 .3in}
.reading .text{font-size:11.5pt}
.reading.mid .text{font-size:12.5pt}
.reading.brief .text{font-size:14.5pt}
.reading.brief.verse .inner{margin:0 .3in}
.reading.close .label{font-size:9.5pt;margin-bottom:2.2em}
.reading.close .asterism{margin:2.4em 0 1.8em}
.reading.close .versicle{font-size:12.5pt}
.cite{font-size:10pt}
'''
def page_wrap(H): return f'<div style="page:{H["id"]}">'+hour_html(H)+'</div>'
printdoc=f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>{PRINT}
/* the per-hour pages get running heads, but openers / plates stay bare */
.plate{{page:bare}}
</style></head><body>
<div class="front half"><h1>The Earthly Book of Hours</h1></div>
<div class="blank"></div>
<div class="front"><p class="label" style="font-size:11pt;margin-bottom:1em">The Earthly Book of Hours</p><h1>The Hours</h1>
<p class="by">Ryan Weberling</p><p class="note">Mockup · two watches, Hush and Convivium · not for distribution</p></div>
{"".join(page_wrap(H) for H in HRS)}
</body></html>'''
open(f'{OUT}/print.html','w').write(printdoc)

# ---------- EPUB ----------
EP=f'{OUT}/epub'; shutil.rmtree(EP,ignore_errors=True)
os.makedirs(f'{EP}/META-INF'); os.makedirs(f'{EP}/OEBPS/text'); os.makedirs(f'{EP}/OEBPS/css')
shutil.copytree(f'{OUT}/fonts',f'{EP}/OEBPS/fonts'); shutil.copytree(f'{OUT}/img',f'{EP}/OEBPS/img')
ECSS=fonts('../fonts/')+TYPE+'''
body{margin:0 4%;font-size:1em}
.phen-page{margin:18% 0 0;page-break-after:always;break-after:page}
.phen-page .label{margin-bottom:1.2em;font-size:.85em}
.phen{font-size:1.05em}
.opener{margin:22% 0 0;page-break-after:always;break-after:page}
.opener .label{font-size:.85em;margin-bottom:.6em}
.opener h1{font-size:3em}
.asterism{font-size:.6em;margin:1.8em 0}
.versicle{font-size:1.08em}
.plate{page-break-before:always;break-before:page;page-break-inside:avoid;margin:1.5em 0 0}
.plate img{max-height:80vh}
.plate figcaption{font-size:.82em;margin-top:.7em}
.reading{page-break-before:always;break-before:page;margin-top:2em}
.reading.brief{margin-top:30%}.reading.brief .text{font-size:1.25em}
.reading.close .label{font-size:.85em;margin-bottom:1.8em}
.reading.close .asterism{margin:2em 0 1.5em}
.cite{font-size:.9em}
'''
open(f'{EP}/OEBPS/css/book.css','w').write(ECSS)
def xhtml(title,body,cls=''):
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="en" xml:lang="en">
<head><meta charset="utf-8"/><title>{title}</title><link rel="stylesheet" href="../css/book.css"/></head>
<body{cls}>{body}</body></html>'''
open(f'{EP}/OEBPS/text/title.xhtml','w').write(xhtml('The Hours','''<section class="opener" epub:type="titlepage"><p class="label">The Earthly Book of Hours</p><h1>The Hours</h1><p class="sub">Ryan Weberling</p><p class="asterism">✦<br/>✦ ✦</p><p class="sub" style="font-size:.85em">Mockup · two watches</p></section>'''))
open(f'{EP}/OEBPS/text/cover.xhtml','w').write(xhtml('Cover','<div style="text-align:center;margin:0;padding:0"><img src="../img/cover.jpg" alt="The Earthly Book of Hours: The Hours" style="max-width:100%;max-height:100vh"/></div>',' style="margin:0"'))
for H in HRS:
    def fix(s): return s.replace('<br>','<br/>')
    open(f'{EP}/OEBPS/text/{H["id"]}.xhtml','w').write(xhtml(H['label'],fix(hour_html(H,epub=True))))
nav='<nav epub:type="toc" id="toc"><h2 class="label">Contents</h2><ol>'+''.join(f'<li><a href="{H["id"]}.xhtml#{H["id"]}">{H["label"]} · {H["clock"]}</a></li>' for H in HRS)+'</ol></nav>'
nav+='<nav epub:type="landmarks" hidden=""><ol><li><a epub:type="cover" href="cover.xhtml">Cover</a></li><li><a epub:type="bodymatter" href="hush.xhtml">The Hours</a></li></ol></nav>'
open(f'{EP}/OEBPS/text/nav.xhtml','w').write(xhtml('Contents',nav))
open(f'{EP}/mimetype','w').write('application/epub+zip')
open(f'{EP}/META-INF/container.xml','w').write('<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
items=[('nav','text/nav.xhtml','application/xhtml+xml',' properties="nav"'),('cover','text/cover.xhtml','application/xhtml+xml',''),('title','text/title.xhtml','application/xhtml+xml','')]
items+=[(H['id'],f'text/{H["id"]}.xhtml','application/xhtml+xml','') for H in HRS]
items+=[('css','css/book.css','text/css','')]
for n,f in enumerate(sorted(os.listdir(f'{EP}/OEBPS/fonts'))):
    items.append((f'f{n}',f'fonts/{f}','font/woff2' if f.endswith('woff2') else 'font/otf',''))
for n,f in enumerate(sorted(os.listdir(f'{EP}/OEBPS/img'))):
    items.append((f'i{n}',f'img/{f}','image/jpeg',' properties="cover-image"' if f=='cover.jpg' else ''))
spine=['cover','title']+[H['id'] for H in HRS]
opf=f'''<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" xml:lang="en">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="uid">urn:uuid:5b1d6f0e-earthly-hours-mockup-0001</dc:identifier>
<dc:title>The Hours</dc:title><dc:creator>Ryan Weberling</dc:creator><dc:language>en</dc:language>
<meta property="dcterms:modified">2026-12-03T00:00:00Z</meta>
<meta property="belongs-to-collection" id="c1">The Earthly Book of Hours</meta>
</metadata><manifest>
{chr(10).join(f'<item id="{a}" href="{b}" media-type="{c}"{d}/>' for a,b,c,d in items)}
</manifest><spine>{"".join(f'<itemref idref="{s}"/>' for s in spine)}</spine></package>'''
open(f'{EP}/OEBPS/content.opf','w').write(opf)
print('ok')
