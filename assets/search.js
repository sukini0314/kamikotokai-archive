(() => {
  const form = document.querySelector('#filters');
  const list = document.querySelector('.archive');
  const {q, order} = form.elements;
  const saved = new URLSearchParams(location.hash.slice(1));
  const initial = new Set(saved.getAll('period'));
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
    render();
  };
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
    const fragment = document.createDocumentFragment();
    for (const post of order.value === 'asc' ? [...posts].reverse() : posts) {
      const {li,date,title,body} = post;
      if (selected.size && !selected.has(date.slice(0,7))) continue;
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
  for (const field of [q,order]) {
    field.value = saved.get(field.name) || '';
    if (field.selectedIndex === -1) field.selectedIndex = 0;
  }
  let timer;
  form.oninput = event => {
    clearTimeout(timer);
    if (event.target === q) timer = setTimeout(render,120);
    else render();
  };
  form.onsubmit = e => {e.preventDefault();render()};
  form.onreset = () => setTimeout(render,0);
  form.hidden = false;
  render();
})();
