const overview = document.querySelector('#overview');
const evidence = document.querySelector('#evidence');
const topic = evidence.querySelector('select');
const search = evidence.querySelector('input');
const previous = evidence.querySelector('#prev');
const next = evidence.querySelector('#next');
const rows = [...evidence.querySelectorAll('li')];
const pageSize = 10;
let page = 0;

function render(target) {
  const query = search.value.trim().toLowerCase();
  const matches = rows.filter(row =>
    (!topic.value || row.parentElement.dataset.topic === topic.value) &&
    (row.firstElementChild.textContent + ' ' + row.id).toLowerCase().includes(query));
  if (target) page = Math.floor(matches.indexOf(target) / pageSize);
  const start = page * pageSize;
  const visible = new Set(matches.slice(start, start + pageSize));
  for (const row of rows) row.hidden = !visible.has(row);
  previous.disabled = page === 0;
  next.disabled = start + pageSize >= matches.length;
  evidence.querySelector('output').textContent = matches.length
    ? `${start + 1}–${start + visible.size} of ${matches.length}` : 'No results';
}

function update(number) {
  page = number;
  const hash = topic.value ? '#evidence-' + topic.value : '#evidence';
  history.replaceState({ page, query: search.value }, '', hash);
  render();
}
search.oninput = topic.onchange = () => update(0);
previous.onclick = () => update(page - 1);
next.onclick = () => update(page + 1);

overview.addEventListener('click', event => {
  const link = event.target.closest('a[href^="#evidence"]');
  if (link) {
    const open = [...overview.querySelectorAll('details[open]')].map(item => item.id);
    history.replaceState({ open, from: link.hash }, '');
  }
});

function reveal() {
  const id = location.hash.slice(1);
  const target = document.getElementById(id);
  const check = target?.matches('li') ? target : null;
  const showing = check || id === 'evidence' || id.startsWith('evidence-');
  overview.hidden = Boolean(showing);
  evidence.hidden = !showing;
  if (showing) {
    topic.value = check ? check.parentElement.dataset.topic : id.slice('evidence-'.length);
    if (topic.selectedIndex < 0) topic.value = '';
    search.value = history.state?.query ?? '';
    page = history.state?.page ?? 0;
    render(check);
    if (check) {
      check.querySelector('a').focus();
      check.scrollIntoView({ block: 'center' });
    } else {
      search.focus({ preventScroll: true });
      scrollTo(0, 0);
    }
  } else {
    // Back from GitHub can recreate the document instead of restoring its DOM.
    for (const key of history.state?.open ?? []) document.getElementById(key).open = true;
    const returnLink = [...overview.querySelectorAll('a')].find(a => a.hash === history.state?.from);
    const milestone = target?.closest('details');
    if (milestone) milestone.open = true;
    if (milestone) milestone.scrollIntoView({ block: 'center' });
    else if (id === 'overview') scrollTo(0, 0);
    else if (returnLink) returnLink.focus();
  }
}
window.addEventListener('hashchange', reveal);
reveal();
