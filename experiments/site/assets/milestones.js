const sections = [...document.querySelectorAll('details')];
const control = document.querySelector('.heading button');
const allOpen = () => sections.every(section => section.open);
function sync() {
  control.textContent = allOpen() ? 'Collapse all' : 'Expand all';
}
control.addEventListener('click', () => {
  const expand = !allOpen();
  for (const section of sections) section.open = expand;
  sync();
});
for (const section of sections) {
  const summary = section.querySelector('summary');
  section.addEventListener('toggle', sync);
  new ResizeObserver(() => {
    section.style.setProperty('--offset', (summary.offsetHeight + 8) + 'px');
    summary.style.position = summary.offsetHeight > innerHeight / 2 ? 'static' : '';
  }).observe(summary);
  summary.addEventListener('click', () => {
    if (section.open && section.getBoundingClientRect().top < 0) section.scrollIntoView();
  });
}
function reveal() {
  const check = document.getElementById(location.hash.slice(1));
  if (check?.matches('li')) {
    check.closest('details').open = true;
    requestAnimationFrame(() => check.scrollIntoView({ block: 'center' }));
  }
}
window.addEventListener('hashchange', reveal);
reveal();
sync();
control.hidden = false;
