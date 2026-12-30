"""python -B scripts/verify_archive.py CSV [--pilot]"""
import sys
from pathlib import Path
from collections import Counter
from build_archive import read_rows, cache, sync_playwright

def verify_index(root, rows):
    expected = [f'articles/article-{n}.html' for n in rows]
    by_month = Counter(row['date'][:7].replace('.','-') for row in rows.values())
    periods = list(by_month)[:2]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge')
        for width in (320,390,1280):
            p = browser.new_page(offline=True,viewport=dict(width=width,height=800))
            errors = []
            p.on('pageerror', lambda err: errors.append(str(err)))
            p.on('requestfailed',lambda req: errors.append(req.url))
            p.set_default_timeout(8000)
            p.goto((root/'index.html').resolve().as_uri())
            def links():
                assert not errors, errors
                assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
                return p.locator('.archive a').evaluate_all("xs=>xs.map(x=>x.getAttribute('href'))")
            assert p.locator('#filters').is_visible()
            assert p.locator('#side li').count() == min(10,len(rows))
            assert links()==expected[:30]
            if len(rows)>30:
                p.locator('.pager button').last.click()
                assert links()==expected[30:60]
                p.locator('.archive a').first.click()
                p.go_back()
                assert links()==expected[30:60]
                last=(len(rows)+29)//30
                p.select_option('.pager select',str(last))
                assert links()==expected[(last-1)*30:]
            toggle = p.locator('#toggle-order')
            toggle.click()
            assert toggle.inner_text() == '↑ 古い順'
            assert links()==expected[::-1][:30]
            toggle.click()
            assert toggle.inner_text() == '↓ 新しい順'
            assert links()==expected[:30]
            toggle.click()
            p.click('#periods summary')
            for period in periods:
                p.check(f'input[value="{period}"]')
            filtered=[f'articles/article-{n}.html' for n,r in rows.items() if r['date'][:7].replace('.','-') in periods]
            assert links()==filtered[::-1][:30]
            p.reload()
            assert links()==filtered[::-1][:30]
            p.click('button[type=reset]')
            p.wait_for_timeout(200)
            assert links()==expected[:30]
            if 900 in rows:
                p.fill('[name=q]','カゴメ　まとめ６')
                p.wait_for_timeout(500)
                assert 'articles/article-900.html' in links()
            p.fill('[name=q]','zz-no-such-entry-000')
            p.wait_for_timeout(500)
            assert not links()
            print('index OK',width,len(rows),flush=True)
            p.close()
        browser.close()

if __name__=='__main__':
    rows=read_rows(sys.argv[1])
    pilot='--pilot' in sys.argv
    verify_index(cache/'preview' if pilot else Path('.'),dict(list(rows.items())[:50]) if pilot else rows)
