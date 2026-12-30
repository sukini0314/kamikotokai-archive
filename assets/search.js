(() => {
  const form = document.querySelector('#filters');
  const list = document.querySelector('.archive');
  const {q} = form.elements;
  const order = document.querySelector('#toggle-order');
  const saved = new URLSearchParams(location.hash.slice(1));
  let ascending = saved.get('order') === 'asc';
  order.onclick = () => {
    ascending = !ascending;
    page = 1;
    render();
  };
  const initial = new Set(saved.getAll('period'));
  const pageSize = 30;
  let page = Number.parseInt(saved.get('page'),10) || 1;
  const pager = document.createElement('nav');
  pager.className = 'pager';
  pager.setAttribute('aria-label','記事一覧のページ');
  list.after(pager);
  function changePage(number) {
    page = number;
    render();
    form.scrollIntoView({block:'start'});
    list.querySelector('a')?.focus({preventScroll:true});
  }
  function showPager(pages) {
    pager.replaceChildren();
    pager.hidden = pages < 2;
    if (pager.hidden) return;
    const previous = document.createElement('button');
    previous.textContent = '← 前へ';
    previous.disabled = page === 1;
    previous.onclick = () => changePage(page-1);
    const next = document.createElement('button');
    next.textContent = '次へ →';
    next.disabled = page === pages;
    next.onclick = () => changePage(page+1);
    const jump = document.createElement('select');
    jump.setAttribute('aria-label','ページを選択');
    for (let i=1; i<=pages; i++) jump.add(new Option(i+' / '+pages,i));
    jump.value = page;
    jump.onchange = () => changePage(Number(jump.value));
    pager.append(previous,jump,next);
  }
  const normalize = s => s.normalize('NFKC').toLowerCase();
  const dates = new Map();
  function count(map, key) {
    map.set(key, (map.get(key) || 0) + 1);
  }
  const posts = [...list.children].map(li => {
    const link = li.querySelector('a');
    const date = li.querySelector('time').dateTime;
    const path = link.getAttribute('href');
    const title = normalize(link.textContent);
    count(dates, date.slice(0,4));
    count(dates, date.slice(0,7));
    return {li, date, title, path, body: ''};
  }).sort((a,b) => b.date.localeCompare(a.date));
  const groups = [];
  function checkbox(parent, key, text) {
    const label = document.createElement('label');
    const input = document.createElement('input');
    input.type = 'checkbox';
    input.value = key;
    label.append(input, text+'（'+dates.get(key)+'件）');
    parent.append(label);
    return input;
  }
  for (const year of [...dates.keys()].filter(k => k.length === 4).sort().reverse()) {
    const section = document.createElement('section');
    const all = checkbox(section, year, year+'年');
    const row = document.createElement('div');
    const months = [];
    for (const key of [...dates.keys()].filter(k => k.startsWith(year+'-')).sort().reverse()) {
      const month = checkbox(row, key, Number(key.slice(5))+'月');
      month.name = 'period';
      month.setAttribute('aria-label',year+'年'+Number(key.slice(5))+'月');
      month.checked = initial.has(year) || initial.has(key);
      months.push(month);
    }
    all.oninput = () => months.forEach(m => m.checked = all.checked);
    section.append(row);
    document.querySelector('#years').append(section);
    groups.push({all,months});
  }
  document.querySelector('#clear-periods').onclick = () => {
    for (const {months} of groups) months.forEach(m => m.checked = false);
    page = 1;
    render();
  };
  const status = document.querySelector('#search-status');
  let fullText = 'loading';
  function render() {
    const selected = new Set();
    const labels = [];
    for (const {all,months} of groups) {
      const active = months.filter(m => m.checked);
      all.checked = active.length === months.length;
      all.indeterminate = active.length > 0 && !all.checked;
      for (const m of active) {
        selected.add(m.value);
        labels.push(m.getAttribute('aria-label'));
      }
    }
    document.querySelector('#selected-periods').textContent = labels.length > 3
      ? labels.length+'か月を選択中' : labels.join('、') || 'すべての年月';
    const words = normalize(q.value).split(/\s+/).filter(Boolean);
    status.hidden = fullText === 'ready' || (!words.length && fullText === 'loading');
    status.textContent = fullText === 'loading'
      ? '本文データを読み込み中です。先にタイトルの検索結果を表示しています。'
      : '本文データを読み込めませんでした。タイトルのみ検索できます。';
    const matches = posts.filter(({date,title,body}) =>
      (!selected.size || selected.has(date.slice(0,7))) &&
      words.every(w => title.includes(w) || body.includes(w)));
    order.textContent = ascending ? '↑ 古い順' : '↓ 新しい順';
    order.title = ascending ? '新しい順に切り替える' : '古い順に切り替える';
    if (ascending) matches.reverse();
    const n = matches.length;
    const pages = Math.ceil(n/pageSize);
    const pending = words.length && fullText === 'loading';
    if (!pending) page = Math.max(1,Math.min(pages,page));
    const visiblePage = pending ? 1 : page;
    const fragment = document.createDocumentFragment();
    for (const {li,body} of matches.slice((visiblePage-1)*pageSize,visiblePage*pageSize)) {
      li.querySelector('p')?.remove();
      const word = words.find(w => body.includes(w));
      if (word) {
        const i = body.indexOf(word), end = i + word.length;
        const p = document.createElement('p'), mark = document.createElement('mark');
        mark.textContent = word;
        p.append((i>25?'…':'')+body.slice(Math.max(0,i-25),i), mark,
          body.slice(end,end+45)+(end+45<body.length?'…':''));
        li.append(p);
      }
      fragment.append(li);
    }
    list.replaceChildren(fragment);
    showPager(pending ? 0 : pages);
    document.querySelector('#hits').textContent = n ? n+'件 / 全'+posts.length+'件' : '該当する記事がありません';
    const params = new URLSearchParams(new FormData(form));
    if (page > 1) params.set('page',page);
    if (ascending) params.set('order','asc');
    for (const key of ['q','period']) if (!params.get(key)) params.delete(key);
    const hash = params.toString();
    history.replaceState(null,'',location.href.split('#')[0]+(hash?'#'+hash:''));
  }
  q.value = saved.get('q') || '';
  let timer;
  form.oninput = event => {
    page = 1;
    clearTimeout(timer);
    if (event.target === q) timer = setTimeout(render,120);
    else render();
  };
  form.onsubmit = e => {e.preventDefault();render()};
  form.onreset = () => {ascending = false; page = 1; setTimeout(render,0)};
  render();
  // Keep date filters and sorting independent of the large full-text file.
  const data = document.createElement('script');
  data.src = 'assets/search-data.js?v=20261230-2';
  data.onload = data.onerror = () => {
    const index = typeof archiveData === 'object' && archiveData;
    if (index && posts.every(post => typeof index[post.path] === 'string')) {
      for (const post of posts) post.body = normalize(index[post.path]);
      fullText = 'ready';
    } else {
      fullText = 'failed';
    }
    render();
  };
  document.head.append(data);
})();
