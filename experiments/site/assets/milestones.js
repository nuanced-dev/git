for (const section of document.querySelectorAll("details")) {
  const summary = section.querySelector('summary');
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
