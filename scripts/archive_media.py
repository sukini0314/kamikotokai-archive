"""CSV archive helpers. Run in the repository root on Windows."""
import csv, re, sys, time, subprocess, json
from pathlib import Path
from urllib.robotparser import RobotFileParser
from urllib.parse import urlsplit

cache = Path('.archive-cache')
cache.mkdir(exist_ok=True)
images = Path('assets/images')
images.mkdir(exist_ok=True,parents=True)
host = 'https://img-cdn.jg.jugem.jp/'
def read_rows(path):
    csv.field_size_limit(16_000_000)
    with open(path, encoding='utf-8-sig', newline='') as f:
        rows = {}
        for row in csv.DictReader(f):
            n = int(row['web_scraper_start_url'].split('eid=')[-1])
            if not row['data1'].strip():
                continue
            if n in rows:
                raise ValueError(n)
            rows[n] = row
    return dict(sorted(rows.items(), key=lambda item:(item[1]['date'][:10],item[0]), reverse=True))

def media_paths(rows):
    paths = set()
    for row in rows.values():
        paths.update(re.findall(r'img-cdn\.jg\.jugem\.jp/([^"\s]+)',row['data1']))
    return sorted(paths)

def filename(path):
    if not re.fullmatch(r'[\w./-]+\.(?:jpg|jpeg|png|gif)',path,re.I) or '..' in path:
        raise ValueError(path)
    return images/path.split('/')[-1]

def valid(data):
    return ((data.startswith(b'\xff\xd8') and b'\xff\xd9' in data[-256:]) or
            (data.startswith(b'GIF') and data.endswith(b';')) or
            (data.startswith(b'\x89PNG') and b'IEND' in data[-16:]))

def get(url):
    result = subprocess.run(['curl.exe','-s','--max-time','30','-A','KamikotokaiArchive',
                             '-w','%{http_code}',url],stdout=subprocess.PIPE)
    if result.returncode:
        return b'',0
    return result.stdout[:-3],int(result.stdout[-3:])

def download(rows):
    paths = media_paths(rows)
    names = [filename(p) for p in paths]
    if len(set(names)) != len(paths):
        raise ValueError('Conflicting names')
    pending = [p for p,f in zip(paths,names) if not f.exists() or not valid(f.read_bytes())]
    print('unique',len(paths),'pending',len(pending),flush=True)
    if not pending:
        return
    data,code = get(host+'robots.txt')
    if code not in (200,404):
        raise RuntimeError(code)
    rules=RobotFileParser()
    rules.parse(data.decode('utf8').splitlines() if code==200 else [])
    agent='KamikotokaiArchive'
    delay=max(0.5,rules.crawl_delay(agent) or 0)
    failures={}
    for attempt in range(3):
        for i,path in enumerate(pending):
            url=host+path
            if not rules.can_fetch(agent,url):
                raise RuntimeError(url)
            time.sleep(delay)
            data,code=get(url)
            if code==200 and valid(data):
                target=filename(path)
                tmp=target.with_suffix('.part')
                tmp.write_bytes(data)
                tmp.replace(target)
                failures.pop(path,None)
            else:
                failures[path]=code
                if code in (429,503):
                    time.sleep(60)
            if (i+1)%50==0:
                print(i+1,len(pending),'failed',len(failures),flush=True)
        (cache/'failed-images.json').write_text(json.dumps(failures,indent=2),'utf8')
        if not failures:
            break
        pending=list(failures)
        time.sleep(5)
    print('failures',len(failures))

if __name__=='__main__':
    rows=read_rows(sys.argv[1])
    download(dict(list(rows.items())[:int(sys.argv[2])]))
