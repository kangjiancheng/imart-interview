#!/usr/bin/env python3
"""Build the offline app of "AI Agent 面试题库" (claude.ai artifact c9323029-3939-4faf-9c5b-b5d0f5494cb3) for GitHub Pages.

Usage (from the repo root):  python3 tools/build.py
  Reads  source/index.html  (the artifact's page, copied as is)
  Writes index.html, sw.js, manifest.webmanifest, icon-180/192/512.png, .nojekyll  (fonts/ is kept in the repo)

To update the app after the artifact changed: replace source/index.html with the artifact's current index.html,
run this script, commit, push main. GitHub Pages publishes it in a few minutes; the app picks it up on the next open.

What changes against the artifact page:
  * Google Fonts link -> fonts/fonts.css (IBM Plex Mono, local), so nothing is loaded from the internet.
  * Home-screen app: manifest, icons, apple-mobile-web-app tags, theme colour = page colour.
  * sw.js keeps the page, fonts and icons, so the app opens with no connection (network first, 3 s timeout).
  * Installed app (standalone): viewport-fit=cover so the page reaches the top of the screen, a band in the page
    colour under the status bar (iPadOS then paints the status bar solid instead of blurring the page), and the
    top bar / sidebar moved down by the safe area.
The chart "PNG" buttons already work outside claude.ai (they fall back to a normal download).
"""
import hashlib, json, os, re, struct, sys, zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLOR = (52, 84, 209)   # icon blue
FONTS_RE = re.compile(r'<link rel="preconnect" href="https://fonts.googleapis.com">\s*'
                      r'<link href="https://fonts.googleapis.com/css2[^"]*" rel="stylesheet">')


def png(size, path):
    """Blue rounded square with a white speech bubble holding a question mark-ish bar, drawn without any library."""
    W = size; r = W * 0.22
    rows = []
    for y in range(W):
        row = bytearray([0])
        for x in range(W):
            dx = max(r - x, 0, x - (W - 1 - r)); dy = max(r - y, 0, y - (W - 1 - r))
            inside = dx * dx + dy * dy <= r * r
            u, v = x / W, y / W
            # bubble: rounded rect 0.2-0.8 x 0.24-0.66, tail at the lower left
            bx = max(0.3 - u, 0, u - 0.7); by = max(0.34 - v, 0, v - 0.56)
            bubble = bx * bx + by * by <= 0.1 * 0.1 or (0.3 <= u <= 0.42 and 0.6 <= v <= 0.78 - (u - 0.3) * 1.5)
            text = bubble and ((0.37 < v < 0.41 and 0.32 < u < 0.68) or (0.49 < v < 0.53 and 0.32 < u < 0.58))
            if not inside:
                row += bytes((0, 0, 0, 0))
            elif bubble and not text:
                row += b'\xff\xff\xff\xff'
            else:
                row += bytes(COLOR) + b'\xff'
        rows.append(bytes(row))
    raw = zlib.compress(b''.join(rows), 9)
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', W, W, 8, 6, 0, 0, 0))
                            + chunk(b'IDAT', raw) + chunk(b'IEND', b''))


SW = r"""/* AI Agent 面试题库 offline app service worker: keeps the page, fonts and icons so it opens with no connection. */
const V = "iv-shell-__VER__";
const SHELL = __SHELL__;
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
"""

HEAD = (
    '<style>#appband{display:none}'
    'html.app #appband{display:block;position:fixed;top:0;left:0;right:0;height:env(safe-area-inset-top,0px);'
    'background:var(--rail);z-index:40;pointer-events:none}'
    'html.app body{padding-top:env(safe-area-inset-top,0px)}'
    'html.app .topbar{top:env(safe-area-inset-top,0px)}'
    'html.app .rail{top:env(safe-area-inset-top,0px);height:calc(100vh - env(safe-area-inset-top,0px))}'
    'html.app .openrail{top:calc(14px + env(safe-area-inset-top,0px))}'
    '@media (max-width:900px){html.app .rail{top:0;height:100vh;padding-top:calc(22px + env(safe-area-inset-top,0px))}}'
    '</style>'
    '<script>(function(){try{var n=navigator;if(n.standalone===true||(window.matchMedia&&matchMedia("(display-mode: standalone)").matches))'
    'document.documentElement.classList.add("app")}catch(e){}})()</script>'
    '<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes">'
    '<meta name="apple-mobile-web-app-title" content="面试题库"><meta name="apple-mobile-web-app-status-bar-style" content="default">'
    '<meta name="theme-color" content="#F8F8FB" media="(prefers-color-scheme: light)">'
    '<meta name="theme-color" content="#15141C" media="(prefers-color-scheme: dark)">'
    '<link rel="manifest" href="manifest.webmanifest"><link rel="apple-touch-icon" href="icon-180.png"><link rel="icon" href="icon-192.png">'
    '<script>if("serviceWorker" in navigator&&(location.protocol==="https:"||location.hostname==="localhost"||location.hostname==="127.0.0.1"))'
    'addEventListener("load",()=>navigator.serviceWorker.register("sw.js").catch(()=>{}))</script>')


def main():
    html = open(os.path.join(ROOT, 'source', 'index.html'), encoding='utf-8').read()
    m = FONTS_RE.search(html)
    if not m:
        sys.exit('Google Fonts link not found: check source/index.html and FONTS_RE')
    html = html.replace(m.group(0), '<link rel="stylesheet" href="fonts/fonts.css">')
    vp = '<meta name="viewport" content="width=device-width, initial-scale=1">'
    if html.count(vp) != 1:
        sys.exit('viewport meta not found')
    html = html.replace(vp, '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">')
    if html.count('<body>') != 1:
        sys.exit('<body> not found')
    html = html.replace('<body>', '<body><div id="appband" aria-hidden="true"></div>')
    i = html.index('</head>')
    html = html[:i] + HEAD + html[i:]
    for n in (180, 192, 512):
        png(n, os.path.join(ROOT, f'icon-{n}.png'))
    json.dump({'name': 'AI Agent 面试题库', 'short_name': '面试题库', 'start_url': './', 'scope': './', 'display': 'standalone',
               'background_color': '#F8F8FB', 'theme_color': '#F8F8FB',
               'icons': [{'src': f'icon-{n}.png', 'sizes': f'{n}x{n}', 'type': 'image/png'} for n in (192, 512)]},
              open(os.path.join(ROOT, 'manifest.webmanifest'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    shell = ['./', 'index.html', 'manifest.webmanifest', 'icon-180.png', 'icon-192.png', 'icon-512.png', 'fonts/fonts.css'] + \
            ['fonts/' + f for f in sorted(os.listdir(os.path.join(ROOT, 'fonts'))) if f.endswith('.woff2')]
    ver = hashlib.sha256(html.encode() + json.dumps(shell).encode()).hexdigest()[:12]
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html + f'\n<!-- shell {ver} -->\n')
    open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(SW.replace('__VER__', ver).replace('__SHELL__', json.dumps(shell)))
    open(os.path.join(ROOT, '.nojekyll'), 'w').write('')
    print(f'built: index.html {len(html.encode())//1024} KB, shell {ver}')


main()
