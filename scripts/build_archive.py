"""python -B scripts/build_archive.py CSV [--pilot] (beautifulsoup4, playwright, Edge)."""
import posixpath
import sys, re, json, hashlib, shutil
from pathlib import Path
from html import escape
from urllib.parse import urlsplit, parse_qs
from archive_media import cache, read_rows, download, filename, host, media_paths
sys.path.insert(0,'.archive-tools')
from bs4 import BeautifulSoup, Comment
from playwright.sync_api import sync_playwright

def write(path,text):
    b=text.encode('utf8')
    if not path.exists() or path.read_bytes()!=b:
        tmp=path.with_suffix('.part')
        tmp.write_bytes(b)
        tmp.replace(path)

def extract(n,row):
    key=hashlib.sha256(Path(__file__).read_bytes()+row['data1'].encode()).hexdigest()
    path=cache/f'{n}.json'
    if path.exists():
        result=json.loads(path.read_text('utf8'))
        if result[0]==key:
            return result[1:]
    soup=BeautifulSoup(row['data1'],'html.parser')
    html=[]
    text=[]
    for entry in soup.select('.entry_area .entry'):
        for tag in entry.select('script, style, iframe, form, link, #fb-root, .fb-like, object, embed, svg'):
            tag.decompose()
        # 「続く」などの本文がランキングと同じ段落に入っている場合もある。
        for a in entry.select('a[href*="airw.net"],a[href*="blogmura.com"]'):
            a.decompose()
        for node in entry.find_all(string=True):
            if re.fullmatch(r'(?:(?:こ?の内容が)?(?:よろし|良|よ)けれ?ば、?(?:応援|クリック)[^。\n]{0,25}ます。?;?|精神世界と日本[プブ]ログ村に参加しています。)',node.strip()):
                node.extract()
        for comment in entry.find_all(string=lambda x:isinstance(x,Comment)):
            comment.extract()
        entry.attrs={'class':'entry'}
        for t in list(entry.find_all(True)):
            if t.name=='img':
                src=t.get('src','')
                if urlsplit(src).hostname=='img-cdn.jg.jugem.jp':
                    t.attrs={'src':filename(urlsplit(src).path.lstrip('/')).as_posix(),'alt':t.get('alt','')}
                else:
                    t.decompose()
            elif t.name=='a':
                u=urlsplit(t.get('href',''))
                eid=parse_qs(u.query).get('eid',[''])[0]
                if u.hostname in (None,'kamikotokai-b.jugem.jp') and eid.isdecimal():
                    t.attrs={'href':f'article-{int(eid)}.html'}
                else:
                    t.unwrap()
            elif t.name in 'div p span b strong em i u s strike del ins br hr small big font sub sup center blockquote table tbody tr td th ul ol li h1 h2 h3 h4 h5 h6 pre ruby rt rp'.split():
                t.attrs={k:v for k,v in t.attrs.items() if k in ('color','size','align','colspan','rowspan','style') and not re.search(r'url|expression|@|\\|position|behavior',str(v),re.I)}
            else:
                t.unwrap()
        html.append(re.sub(r'(<br/>\s*){4,}(?=</(?:div|p)>)','',str(entry)))
        text.append(''.join(str(x) for x in entry.find_all(string=True)).strip())
    body=''.join(html)
    content='\n'.join(text).strip()
    if not content or body.count('<img')!=row['data1'].count('img-cdn.jg.jugem.jp/'):
        raise ValueError((n,len(content),body.count('<img'),row['data1'].count('img-cdn.jg.jugem.jp/')))
    write(path,json.dumps([key,body,content],ensure_ascii=False))
    return body,content

def generate(rows,root):
    (root/'articles').mkdir(exist_ok=True)
    ids=list(rows)
    template=Path('index.html').read_text('utf8')
    top=template.split('<ol class="archive">')[0]
    head=re.sub(r'<script.*?</script>','',top.split('<main id="main">')[0])
    tail=template.split('</aside>')[-1]
    items=[]
    for n,row in rows.items():
        date=row['date'][:10]
        items.append(f'<li><time datetime="{date.replace(".","-")}">{date}</time><a href="article-{n}.html">{escape(row["link"])}</a></li>\n')
    side='<aside id="side"><div class="side_header"><dl><dt>最新の記事</dt><dd><ul>'+''.join(items[:10])+'</ul></dd></dl></div><div class="side_footer"></div></aside>'+tail
    top=top.replace('href="article-', 'href="articles/article-')
    head=head.replace('href="assets/', 'href="../assets/').replace('href="index.html"', 'href="../index.html"')
    output={}
    data={}
    for i,n in enumerate(ids):
        body,text=extract(n,rows[n])
        body=re.sub(r'<a href="article-(\d+)\.html">(.*?)</a>',lambda m:m[0] if int(m[1]) in rows else m[2],body,flags=re.S)
        body=body.replace('src="assets/', 'src="../assets/')
        nav=['<a href="../index.html">記事一覧</a>']
        if i+1<len(ids):
            nav.insert(0,f'<a href="article-{ids[i+1]}.html">← 古い記事</a>')
        if i:
            nav.append(f'<a href="article-{ids[i-1]}.html">新しい記事 →</a>')
        bar='<nav class="entry_navi">'+'　|　'.join(nav)+'</nav>'
        title=escape(rows[n]['link'])
        date=escape(rows[n]['date'])
        name=f'articles/article-{n}.html'
        data[name]=text
        output[name]=head.replace('<title>記事一覧','<title>'+title)+'<main id="main">'+bar+f'<div class="entry_area"><h2>{title}</h2><ul class="state"><li>{date}</li></ul>'+body+'<br class="clear"></div>'+bar+'</main>\n'+side
        if (i+1)%50==0:
            print('converted',i+1,flush=True)
    items=[item.replace('href="article-', 'href="articles/article-') for item in items]
    side=side.replace('href="article-', 'href="articles/article-')
    output['index.html']=top+'<ol class="archive">'+''.join(items)+'</ol><br class="clear"></div></main>\n'+side
    for name,html in output.items():
        for ref in re.findall(r'(?:src|href)="([^"]+)"',html):
            if ref=='#top':
                continue
            ref=posixpath.normpath(posixpath.join(posixpath.dirname(name),urlsplit(ref).path))
            if ref not in output and ref!='assets/search-data.js' and not (ref.startswith('assets/') and (root/ref).is_file()):
                raise ValueError((name,ref))
    write(root/'assets/search-data.js','const archiveData = '+json.dumps(data,ensure_ascii=False,indent=2)+';\n')
    for name,html in output.items():
        write(root/name,html)
    print('verified links',len(output),flush=True)

def check(root,rows):
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='msedge')
        p=browser.new_page(offline=True)
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.set_default_timeout(5000)
        p.goto((root/'index.html').resolve().as_uri())
        assert p.locator('#filters').is_visible(),errors
        p.fill('[name=q]',rows[next(iter(rows))]['link'])
        p.wait_for_timeout(350)
        assert p.locator(f'.archive a[href="articles/article-{next(iter(rows))}.html"]').count()
        for i,n in enumerate(rows):
            p.set_viewport_size({'width':390 if i%2 else 1200,'height':800})
            p.goto((root/f'articles/article-{n}.html').resolve().as_uri())
            assert p.evaluate('document.querySelector(".entry").textContent.trim().length>0 && [...document.images].every(i=>i.naturalWidth>0)'),n
        assert not errors,errors
        browser.close()
        print('Edge OK',len(rows),flush=True)

if __name__=='__main__':
    rows=read_rows(sys.argv[1])
    pilot=dict(list(rows.items())[:50])
    preview=cache/'preview'
    shutil.copytree('assets',preview/'assets',dirs_exist_ok=True,ignore=shutil.ignore_patterns('images'))
    (preview/'assets/images').mkdir(exist_ok=True)
    download(pilot)
    for path in media_paths(pilot):
        shutil.copy2(filename(path),preview/filename(path))
    generate(pilot,preview)
    check(preview,pilot)
    if '--pilot' not in sys.argv:
        download(rows)
        generate(rows,Path('.'))
        check(Path('.'),rows)
