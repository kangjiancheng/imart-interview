/* AI Agent 面试题库 offline app service worker: keeps the page, fonts and icons so it opens with no connection. */
const V = "iv-shell-6b3c1f69e538";
const SHELL = ["./", "index.html", "manifest.webmanifest", "icon-180.png", "icon-192.png", "icon-512.png", "fonts/fonts.css", "fonts/ibm-plex-mono-latin-400-normal.woff2", "fonts/ibm-plex-mono-latin-500-normal.woff2"];
self.addEventListener("install", e => { e.waitUntil(caches.open(V).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())) });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith("iv-shell-") && k !== V).map(k => caches.delete(k)))).then(() => self.clients.claim())) });
const page = req => new Promise(res => {
  let done = false; const fin = r => { if (!done && r) { done = true; res(r) } };
  const cached = () => caches.match("index.html", { ignoreSearch: true });
  /* network first (new versions show up), but never wait more than 3 s: then the kept copy */
  const t = setTimeout(() => cached().then(fin), 3000);
  fetch(req).then(r => {
    if (r && r.ok && r.type === "basic") { const c = r.clone(); caches.open(V).then(x => x.put("index.html", c)); clearTimeout(t); fin(r) }
    else cached().then(k => fin(k || r))
  }).catch(() => cached().then(k => fin(k || Response.error())));
});
self.addEventListener("fetch", e => {
  const req = e.request; if (req.method !== "GET") return;
  const u = new URL(req.url); if (u.origin !== location.origin) return;
  if (req.mode === "navigate" || /\/(index\.html)?$/.test(u.pathname)) { e.respondWith(page(req)); return }
  const name = u.pathname.split("/").pop();
  if (SHELL.some(p => p.split("/").pop() === name)) {
    e.respondWith(caches.match(req, { ignoreSearch: true }).then(r => r || fetch(req)));
  }
});
