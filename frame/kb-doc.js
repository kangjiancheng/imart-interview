/* kb frame for tutorial topics: language, rail built from the page, search, progress, copy buttons.
   The page gives: <section class="kb-ch" id data-part="N|中文" data-part-en="N|English"> with <h2 class="kb-h2"> and <h3 class="kb-h3" id>. */
(() => {
  const root = document.documentElement, body = document.body;
  const topic = body.dataset.topic || 'topic';
  const store = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v) } catch (e) { return null } };
  let lang = store('qa-lang') === 'en' ? 'en' : 'zh';
  const T = (zh, en) => (lang === 'en' ? en : zh);
  const $ = (id) => document.getElementById(id);
  const chapters = [...document.querySelectorAll('section.kb-ch')];
  const nav = $('kb-nav'), q = $('kb-q'), hits = $('kb-hits'), menu = $('kb-menu'), resume = $('kb-resume');
  const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
  const both = (el) => {            /* a heading's title in both languages, as html */
    const zh = el.querySelector(':scope > .zh, :scope > .kb-tt > .zh'), en = el.querySelector(':scope > .en, :scope > .kb-tt > .en');
    const tz = el.querySelector('.kb-tz');
    if (zh && en) return '<span class="zh">' + zh.innerHTML + '</span><span class="en">' + en.innerHTML + '</span>';
    if (tz) { const c = el.cloneNode(true); c.querySelectorAll('.kb-tz,.kb-no,.anchor').forEach((x) => x.remove()); return '<span class="zh">' + tz.innerHTML + '</span><span class="en">' + c.innerHTML + '</span>' }
    const c = el.cloneNode(true); c.querySelectorAll('.kb-no,.anchor').forEach((x) => x.remove()); return c.innerHTML;
  };
  /* ---- done marks ---- */
  let done = {}; try { done = JSON.parse(store('kb-done-' + topic) || '{}') || {} } catch (e) { done = {} }
  /* ---- rail ---- */
  let html = '', lastPart = null; const items = [];
  chapters.forEach((ch) => {
    const h2 = ch.querySelector('h2.kb-h2'); if (!h2) return;
    const part = ch.dataset.part || '';
    if (part && part !== lastPart) {
      lastPart = part; const [pk, pz] = part.split('|'); const pe = (ch.dataset.partEn || part).split('|')[1] || pz;
      html += '<div class="kb-part"><b>' + esc(pk) + '</b><span class="zh">' + esc(pz) + '</span><span class="en">' + esc(pe) + '</span></div>';
    }
    const no = (h2.querySelector('.kb-no') || {}).textContent || '';
    const h3s = [...ch.querySelectorAll('h3.kb-h3[id]')];
    html += '<div class="kb-sec" data-ch="' + ch.id + '"><a class="kb-nh" href="#' + ch.id + '"><b>' + esc(no) + '</b><span>' + both(h2) + '</span><i>' + (h3s.length || '') + '</i></a>';
    if (h3s.length) html += '<ol>' + h3s.map((h) => '<li><a href="#' + h.id + '">' + both(h) + '</a></li>').join('') + '</ol>';
    html += '</div>';
    items.push({ el: ch, id: ch.id, ch: ch.id }); h3s.forEach((h) => items.push({ el: h, id: h.id, ch: ch.id }));
  });
  nav.innerHTML = html;
  const secOf = {}, linkOf = {};
  nav.querySelectorAll('.kb-sec').forEach((s) => { secOf[s.dataset.ch] = s });
  nav.querySelectorAll('a[href^="#"]').forEach((a) => { linkOf[a.getAttribute('href').slice(1)] = a });
  /* ---- done buttons ---- */
  const paintDone = () => {
    let n = 0;
    chapters.forEach((ch) => {
      const on = !!done[ch.id]; if (on) n++;
      const b = ch.querySelector('.kb-done'); if (b) { b.setAttribute('aria-pressed', String(on)); b.textContent = on ? T('✓ 已学', '✓ Done') : T('标记已学', 'Mark done') }
      const s = secOf[ch.id]; if (s) { s.classList.toggle('done', on); const i = s.querySelector('.kb-nh i'); if (i) i.textContent = on ? '✓' : (s.querySelectorAll('li').length || '') }
    });
    const p = $('kb-prog'); if (p) p.textContent = T('已学 ' + n + ' / ' + chapters.length + ' 章', n + ' of ' + chapters.length + ' chapters done');
  };
  chapters.forEach((ch) => { const b = ch.querySelector('.kb-done'); if (b) b.addEventListener('click', () => { if (done[ch.id]) delete done[ch.id]; else done[ch.id] = 1; store('kb-done-' + topic, JSON.stringify(done)); paintDone() }) });
  /* ---- language ---- */
  const setLang = (l, save) => {
    lang = l; root.dataset.lang = l; root.lang = l === 'en' ? 'en' : 'zh-CN'; if (save) store('qa-lang', l);
    document.querySelectorAll('[data-setlang]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.setlang === l)));
    if (q) q.placeholder = T('搜索本主题…', 'Search this topic…');
    document.title = body.dataset['title' + (l === 'en' ? 'En' : 'Zh')] || document.title;
    paintDone(); if (q && q.value) search(); paintResume();
  };
  document.querySelectorAll('[data-setlang]').forEach((b) => b.addEventListener('click', () => setLang(b.dataset.setlang, true)));
  /* ---- scroll spy ---- */
  let cur = null, tick = false;
  const spy = () => {
    tick = false; const y = scrollY + Math.max(150, innerHeight * 0.3); let best = null;
    for (const it of items) { if (it.el.getBoundingClientRect().top + scrollY <= y) best = it; else break }
    if (!best || best === cur) return; cur = best;
    nav.querySelectorAll('.cur').forEach((a) => a.classList.remove('cur'));
    nav.querySelectorAll('.kb-sec.on').forEach((s) => s.classList.remove('on'));
    const s = secOf[best.ch]; if (s) s.classList.add('on');
    const a = linkOf[best.id]; if (a && a.closest('li')) a.classList.add('cur');
    const t = a || (s && s.firstElementChild);
    if (t && !body.classList.contains('kb-searching')) { const r = t.getBoundingClientRect(), n = nav.parentElement.getBoundingClientRect(); if (r.top < n.top + 60 || r.bottom > n.bottom - 40) nav.parentElement.scrollTop += r.top - n.top - n.height / 2 }
    if (scrollY > 400) store('kb-pos-' + topic, best.id);
  };
  addEventListener('scroll', () => { if (!tick) { tick = true; requestAnimationFrame(spy) } }, { passive: true });
  /* ---- resume ---- */
  function paintResume() {
    if (!resume) return; const id = store('kb-pos-' + topic); const a = id && linkOf[id];
    if (!a || location.hash) { resume.style.display = 'none'; return }
    resume.href = '#' + id; resume.innerHTML = '<b>' + T('继续上次', 'Continue') + '</b> · ' + a.textContent.trim().slice(0, 60); resume.style.display = 'block';
  }
  /* ---- both languages: the Chinese of each block under its English (only when the page has Chinese lesson text) ---- */
  const bi = $('kb-bi');
  if (bi && document.querySelector('.kb-z')) {
    const cb = bi.querySelector('input'); bi.hidden = false; cb.checked = store('kb-bi') === '1';
    const paintBi = () => root.classList.toggle('kb-bi', cb.checked); paintBi();
    cb.addEventListener('change', () => { store('kb-bi', cb.checked ? '1' : '0'); paintBi() });
  }
  /* ---- search: titles and the text under each heading ---- */
  let texts = null;
  const index = () => {
    texts = {};
    chapters.forEach((ch) => {
      let key = ch.id, buf = [];
      const walk = (node) => {
        for (const c of node.children) {
          if (c.matches('h3.kb-h3[id]')) { texts[key] = (texts[key] || '') + ' ' + buf.join(' '); buf = []; key = c.id; buf.push(c.textContent) }
          else if (c.querySelector && c.querySelector('h3.kb-h3[id]')) walk(c);
          else if (!c.matches('svg,script,style')) buf.push(c.textContent);
        }
      };
      walk(ch); texts[key] = ((texts[key] || '') + ' ' + buf.join(' '));
    });
    for (const k in texts) texts[k] = texts[k].toLowerCase();
  };
  function search() {
    const v = q.value.trim().toLowerCase();
    body.classList.toggle('kb-searching', !!v);
    if (!v) { nav.querySelectorAll('.kb-hide').forEach((e) => e.classList.remove('kb-hide')); hits.textContent = ''; return }
    if (!texts) index();
    let n = 0;
    nav.querySelectorAll('.kb-sec').forEach((s) => {
      let any = (texts[s.dataset.ch] || '').includes(v);
      s.querySelectorAll('li').forEach((li) => { const id = li.firstElementChild.getAttribute('href').slice(1); const ok = (texts[id] || '').includes(v); li.classList.toggle('kb-hide', !ok); if (ok) { any = true; n++ } });
      if ((texts[s.dataset.ch] || '').includes(v)) n++;
      s.classList.toggle('kb-hide', !any);
    });
    nav.querySelectorAll('.kb-part').forEach((p) => { let e = p.nextElementSibling, any = false; while (e && !e.classList.contains('kb-part')) { if (!e.classList.contains('kb-hide')) any = true; e = e.nextElementSibling } p.classList.toggle('kb-hide', !any) });
    hits.textContent = T('找到 ' + n + ' 处', n + (n === 1 ? ' match' : ' matches'));
  }
  if (q) q.addEventListener('input', search);
  /* ---- rail open / close ---- */
  const narrow = () => matchMedia('(max-width:900px)').matches;
  if (store('kb-collapsed') === '1') body.classList.add('kb-collapsed');
  if (menu) menu.addEventListener('click', () => {
    if (narrow()) body.classList.toggle('kb-open');
    else { const on = body.classList.toggle('kb-collapsed'); store('kb-collapsed', on ? '1' : '0') }
  });
  nav.addEventListener('click', (e) => { if (e.target.closest('a') && narrow()) body.classList.remove('kb-open') });
  if (resume) resume.addEventListener('click', () => body.classList.remove('kb-open'));
  document.addEventListener('click', (e) => { if (body.classList.contains('kb-open') && !e.target.closest('.kb-rail') && !e.target.closest('#kb-menu')) body.classList.remove('kb-open') });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') body.classList.remove('kb-open') });
  /* ---- copy buttons on code ---- */
  document.querySelectorAll('.kb-main pre').forEach((pre) => {
    if (pre.closest('.kb-nocopy') || pre.textContent.length < 12) return;
    const box = document.createElement('div'); box.className = 'kb-codebox'; pre.parentNode.insertBefore(box, pre); box.appendChild(pre);
    const b = document.createElement('button'); b.type = 'button'; b.className = 'kb-copy'; b.textContent = 'Copy';
    b.addEventListener('click', () => { const t = pre.innerText; (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(() => { b.textContent = 'Copied'; setTimeout(() => { b.textContent = 'Copy' }, 1200) }).catch(() => { b.textContent = 'Select + copy'; setTimeout(() => { b.textContent = 'Copy' }, 1500) }) });
    box.appendChild(b);
  });
  setLang(lang, false); spy();
})();
