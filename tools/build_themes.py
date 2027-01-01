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

# Article topic navigation and related materials, following the Toldot pattern.
for name in items:
    if name == 'books.html':
        continue
    p = ROOT / name
    raw = p.read_text(encoding='utf-8')
    clean = re.sub(
        r'<!-- article-topics-start -->.*?<!-- article-topics-end -->',
        '', raw, flags=re.S)
    clean = re.sub(
        r'<!-- article-related-start -->.*?<!-- article-related-end -->',
        '', clean, flags=re.S)

    article_topics = []
    topic_targets = set()
    for k, (t, ls) in groups.items():
        if name in ls:
            url = targets[k]
            if url not in topic_targets:
                topic_targets.add(url)
                article_topics.append((url, t['label']))

    if article_topics:
        tags = ' · '.join(
            f'<a href="{esc(url)}">{esc(label)}</a>'
            for url, label in article_topics[:8])
        topic_block = (
            '<!-- article-topics-start -->'
            '<nav class="article-topic-tags" aria-label="Темы статьи" '
            'style="max-width:800px;margin:0 auto;padding:0 18px 18px;'
            'font:14px/1.7 Arial,sans-serif;color:#555;">'
            '<strong>Темы:</strong> ' + tags + '</nav>'
            '<!-- article-topics-end -->')

        author_pattern = (
            r'(<p\b[^>]*class=["\'][^"\']*\bauthor\b[^"\']*["\'][^>]*>.*?</p>)')
        if re.search(author_pattern, clean, flags=re.I | re.S):
            clean = re.sub(
                author_pattern,
                lambda m: m.group(1) + topic_block,
                clean, count=1, flags=re.I | re.S)
        else:
            clean = re.sub(
                r'(</h1>)',
                lambda m: m.group(1) + topic_block,
                clean, count=1, flags=re.I)

    # Rank other articles by the number of shared, meaningful topics.
    related_scores = collections.Counter()
    for k, (t, ls) in groups.items():
        if name in ls:
            for candidate in ls:
                if candidate != name and candidate != 'books.html' and candidate in items:
                    related_scores[candidate] += 1

    related = sorted(
        related_scores,
        key=lambda candidate: (-related_scores[candidate], items[candidate][0])
    )[:5]

    if related:
        entries = []
        for candidate in related:
            title, desc, _, _ = items[candidate]
            author_soup = soup(ROOT / candidate)
            author_node = author_soup.select_one('.author, .article-signature')
            author = author_node.get_text(' ', strip=True) if author_node else ''
            byline = f'<span class="related-author">{esc(author)}</span>' if author else ''
            summary = f'<p>{esc(desc)}</p>' if desc else ''
            entries.append(
                '<li><a href="' + esc(candidate) + '">' + esc(title) + '</a>'
                + byline + summary + '</li>')

        related_block = (
            '<!-- article-related-start -->'
            '<section class="article-related" aria-labelledby="related-title" '
            'style="max-width:800px;margin:28px auto 20px;padding:18px;'
            'border-top:1px solid #d8c9a7;font:15px/1.55 Arial,sans-serif;color:#25333e;">'
            '<h2 id="related-title" style="font:600 21px/1.3 Georgia,serif;'
            'color:#142b40;margin:0 0 14px;">Материалы по теме</h2>'
            '<ul style="margin:0;padding-left:22px;">'
            + ''.join(entries) +
            '</ul></section>'
            '<!-- article-related-end -->')

        clean = re.sub(
            r'</main>',
            lambda m: related_block + m.group(0),
            clean, count=1, flags=re.I)

    if clean != raw:
        p.write_text(clean, encoding='utf-8')
