(() => {
  const form = document.querySelector('#filters');
  const list = document.querySelector('.archive');
  const {q, period, order} = form.elements;
  const normalize = s => s.normalize('NFKC').toLowerCase();
  const dates = new Map();
  function count(map, key) {
    map.set(key, (map.get(key) || 0) + 1);
  }
  const posts = [...list.children].map(li => {
    const link = li.querySelector('a');
    const date = li.querySelector('time').dateTime;
    const body = archiveData[link.getAttribute('href')];
    const title = normalize(link.textContent);
    count(dates, date.slice(0,4));
    count(dates, date.slice(0,7));
    return {li, date, title, body: normalize(body)};
  }).sort((a,b) => b.date.localeCompare(a.date));
  for (const year of [...dates.keys()].filter(k => k.length === 4).sort().reverse()) {
    period.add(new Option(year+'年（'+dates.get(year)+'件）', year));
    for (const key of [...dates.keys()].filter(k => k.startsWith(year+'-')).sort().reverse()) {
      period.add(new Option(year+'年'+Number(key.slice(5))+'月（'+dates.get(key)+'件）', key));
    }
  }
  function render() {
    const words = normalize(q.value).split(/\s+/).filter(Boolean);
    const fragment = document.createDocumentFragment();
    for (const post of order.value === 'asc' ? [...posts].reverse() : posts) {
      const {li,date,title,body} = post;
      if (!date.startsWith(period.value)) continue;
      if (!words.every(w => title.includes(w) || body.includes(w))) continue;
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
    const n = fragment.childElementCount;
    list.replaceChildren(fragment);
    document.querySelector('#hits').textContent = n ? n+'件 / 全'+posts.length+'件' : '該当する記事がありません';
    const params = new URLSearchParams(new FormData(form));
    for (const key of ['q','period','order']) if (!params.get(key)) params.delete(key);
    const hash = params.toString();
    history.replaceState(null,'',location.href.split('#')[0]+(hash?'#'+hash:''));
  }
  const saved = new URLSearchParams(location.hash.slice(1));
  for (const field of [q,period,order]) {
    field.value = saved.get(field.name) || '';
    if (field.selectedIndex === -1) field.selectedIndex = 0;
  }
  let timer;
  form.oninput = () => {clearTimeout(timer); timer=setTimeout(render,120)};
  form.onsubmit = e => {e.preventDefault();render()};
  form.onreset = () => setTimeout(render,0);
  form.hidden = false;
  render();
})();
