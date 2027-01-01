from pathlib import Path
import re, json, html, collections, xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]
BASE='https://ae-osipov.github.io/'
def norm(s): return re.sub(r'[^а-яa-z0-9]+',' ',s.lower().replace('ё','е')).strip()
def esc(s): return html.escape(s,quote=True)
def soup(p): return BeautifulSoup(p.read_text(encoding='utf-8'),'html.parser')
config=json.loads((ROOT/'tools/topics.json').read_text(encoding='utf-8'))
sections={}
for p in ROOT.glob('publications-*.html'):
 for a in soup(p).select('main a[href]'):
  name=a['href'].removeprefix('./').split('#')[0]
  sections.setdefault(name,set()).add(p.stem.removeprefix('publications-'))
items={}
for p in sorted(ROOT.glob('*.html')):
 if p.name not in config['initial'] and p.name!='books.html' and (p.name.startswith(('index','publications','tema-','google','yandex')) or p.name in ['themes.html','contact.html','reviews.html','video.html','privacy.html','vopros-otvet.html']): continue
 s=soup(p); h=s.h1
 if not h: continue
 if p.name not in config['initial'] and p.name!='books.html' and p.name not in sections and not (s.select_one('meta[property="og:type"][content="article"]') or re.search(r'"@type"\s*:\s*"Article"',str(s))): continue
 m=s.select_one('meta[name=description]'); desc=m.get('content','') if m else ''
 body=(s.select_one('main') or s.body or s).get_text(' ',strip=True)
 items[p.name]=(h.get_text(' ',strip=True),desc,norm(body),norm(h.get_text(' ',strip=True)+' '+desc))
groups={}
for t in config['topics']:
 matches=[]
 for name,(title,desc,body,head) in items.items():
  terms=[norm(x) for x in t['terms'] if norm(x)]
  score=sum(4 for x in terms if x in head)+sum(min(body.count(x),3) for x in terms)
  if name in t['seed'] or score>=4 or (t.get('section') in sections.get(name,set())): matches.append(name)
 if matches: groups[t['id']]=(t,matches)
# Identical result sets share one landing page; aliases remain visible in catalog.
sets={}; targets={}; pages={}
for key,(t,ls) in groups.items():
 sig=tuple(sorted(ls))
 if len(ls)<2: targets[key]='themes.html#'+key; continue
 if sig in sets: targets[key]='topics/'+sets[sig]+'.html'; continue
 sets[sig]=key; targets[key]='topics/'+key+'.html'; pages[key]=(t,ls)
def listing(ls,prefix=''):
 return '<ul>'+''.join(f'<li><a href="{prefix}{esc(n)}">{esc(items[n][0])}</a><p>{esc(items[n][1])}</p></li>' for n in ls)+'</ul>'
def page(title,desc,content,path,prefix=''):
 return f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(title)} | Ариэль-Эльханан Осипов</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{BASE}{path}"><link rel="stylesheet" href="{prefix}styles.css"><link rel="icon" href="{prefix}favicon.png"><script src="{prefix}analytics.js" defer></script><style>.topic-panel{{max-width:920px;margin:24px auto;padding:20px;background:#fffdf7;border:1px solid #d6c6a9;border-radius:10px;color:#25333e}}.topic-panel a{{color:#26394a}}.topic-links{{display:flex;flex-wrap:wrap;gap:8px}}.topic-links a{{padding:8px;border:1px solid #d6c6a9;border-radius:6px;text-decoration:none}}.topic-panel li{{margin:12px 0}}</style></head><body><main class="topic-panel"><nav><a href="{prefix}index.html">Об авторе</a> · <a href="{prefix}publications.html">Публикации</a> · <a href="{prefix}books.html">Книга</a> · <a href="{prefix}themes.html">Все темы</a></nav><h1>{esc(title)}</h1><p>{esc(desc)}</p>{content}</main></body></html>'
folder=ROOT/'topics'; folder.mkdir(exist_ok=True)
for p in folder.glob('*.html'):
 if p.stem not in pages: p.unlink()
for key,(t,ls) in pages.items():
 aliases=[v[0]['label'] for k,v in groups.items() if targets[k]==targets[key] and k!=key]
 content=('<p>Связанные темы: '+esc(', '.join(aliases))+'</p>' if aliases else '')+listing(ls,'../')
 (folder/(key+'.html')).write_text(page(t['label'],'Авторские публикации по теме «'+t['label']+'».',content,targets[key],'../'),encoding='utf-8')
content='<div class="topic-links">'+''.join(f'<a href="{esc(targets[k])}">{esc(t["label"])}</a>' for k,(t,ls) in groups.items())+'</div>'
for k,(t,ls) in groups.items():
 if targets[k].startswith('themes.html#'): content+=f'<section id="{esc(k)}"><h2>{esc(t["label"])}</h2>{listing(ls)}</section>'
(ROOT/'themes.html').write_text(page('Все темы публикаций','Шлом-байт, еврейская психология, мусар и другие направления авторского проекта.',content,'themes.html'),encoding='utf-8')
p=ROOT/'publications.html'; raw=p.read_text(encoding='utf-8'); marker='<!-- automatic-topic-link -->'
if marker not in raw:
 raw,n=re.subn(r'</h1>', '</h1>'+marker+'<p><a class="pub-button" href="themes.html">Все темы публикаций →</a></p>',raw,count=1,flags=re.I)
 if not n: raise RuntimeError('No publications heading')
 p.write_text(raw,encoding='utf-8')
ns='http://www.sitemaps.org/schemas/sitemap/0.9'; ET.register_namespace('',ns); ET.register_namespace('image','http://www.google.com/schemas/sitemap-image/1.1'); q=lambda x:'{'+ns+'}'+x
p=ROOT/'sitemap.xml'; tree=ET.parse(p); root=tree.getroot()
for u in list(root):
 loc=u.findtext(q('loc'),'');
 if loc.startswith(BASE+'topics/') or loc==BASE+'themes.html': root.remove(u)
existing={u.findtext(q('loc')) for u in root}
for name in sorted(set(items)|{'themes.html'}|{'topics/'+k+'.html' for k in pages}):
 if BASE+name not in existing: ET.SubElement(ET.SubElement(root,q('url')),q('loc')).text=BASE+name
ET.indent(tree); tree.write(p,encoding='utf-8',xml_declaration=True)
print(f'{len(items)} publications including book; {len(groups)} active topics; {len(pages)} distinct landing pages')

# Automatic article topic links
for name in items:
    if name == 'books.html':
        continue
    p = ROOT / name
    raw = p.read_text(encoding='utf-8')
    clean = re.sub(
        r'<!-- article-topics-start -->.*?<!-- article-topics-end -->',
        '', raw, flags=re.S)
    links = {}
    keys = sorted(groups, key=lambda k: k != 'shlom-bayt')
    for k in keys:
        t, ls = groups[k]
        if name in ls and targets[k].startswith('topics/'):
            links.setdefault(targets[k], t['label'])
    if links:
        tags = ' · '.join(
            f'<a href="{esc(url)}">{esc(label)}</a>'
            for url, label in list(links.items())[:5])
        block = (
            '<!-- article-topics-start -->'
            '<nav aria-label="Темы публикации" '
            'style="margin:24px 0;font-size:14px;'
            'border-top:1px solid #d8c9a7;padding:12px;">'
            '<strong>Темы публикации:</strong> '
            + tags + '</nav>'
            '<!-- article-topics-end -->')
        pattern = r'</main>' if re.search(r'</main>', clean, re.I) else r'</body>'
        clean = re.sub(pattern, lambda m: block + m.group(0),
                       clean, count=1, flags=re.I)
    if clean != raw:
        p.write_text(clean, encoding='utf-8')
