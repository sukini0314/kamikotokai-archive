"""記事追加後に python scripts/build_search.py で再生成。依存は beautifulsoup4。"""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / '.archive-tools'))
from bs4 import BeautifulSoup

index = BeautifulSoup((root / 'index.html').read_bytes(), 'html.parser', from_encoding='utf8')
records = {}
for link in index.select('.archive a'):
    file = link['href']
    page = BeautifulSoup((root / file).read_text('utf8'), 'html.parser')
    title = page.select_one('h2').get_text(strip=True)
    if title != link.get_text(strip=True):
        raise ValueError(file)
    text = '\n'.join(''.join(str(s) for s in e.find_all(string=True)).strip()
                     for e in page.select('.entry')).strip()
    if not text:
        raise ValueError(file)
    records[file] = text

data = json.dumps(records, ensure_ascii=False, indent=2)
(root / 'assets/search-data.js').write_text('const archiveData = ' + data + ';\n', 'utf8')
print(len(records))
