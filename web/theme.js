// Runs before the page is drawn, so the wrong theme never flashes.
(() => {
  let theme = null;
  try { theme = localStorage.getItem('theme'); } catch { /* storage may be blocked */ }
  if (theme !== 'dark' && theme !== 'light') theme = matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  document.documentElement.dataset.theme = theme;
})();
