/* kb top bar on the interview page: the menu button drives the page's own rail */
(() => {
  const cur = document.querySelector('.kb-topics [aria-current="page"]');   /* phone: show the current topic's pill */
  if (cur) { const box = cur.parentNode; box.scrollLeft = cur.offsetLeft - box.offsetLeft - (box.clientWidth - cur.offsetWidth) / 2 }
  const m = document.getElementById('kb-menu');
  if (!m || document.querySelector('.kb-app')) return;
  const $ = (id) => document.getElementById(id);
  m.addEventListener('click', () => {
    if (matchMedia('(max-width:900px)').matches) { const b = $('navbtn'); if (b) b.click(); return }
    const b = document.body.classList.contains('collapsed') ? $('showrail') : $('hiderail'); if (b) b.click();
  });
})();
