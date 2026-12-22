"""Test the built library: every page, both languages, phone and desktop, then offline.  python3 tools/t_app.py [SHOTDIR]
Needs Playwright (pip install playwright)."""
import asyncio, functools, http.server, json, os, sys, threading
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SH = sys.argv[1] if len(sys.argv) > 1 else ''
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d/' % srv.server_port
T = json.load(open(os.path.join(ROOT, 'frame', 'topics.json'), encoding='utf-8'))

async def main():
    bad = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h, mob in ((390, 844, True), (1440, 900, False)):
            c = await b.new_context(viewport={'width': w, 'height': h}, has_touch=mob)
            pg = await c.new_page(); pg.on('pageerror', lambda e: bad.append(str(e)))
            pg.on('request', lambda r: bad.append('external ' + r.url) if not r.url.startswith((BASE, 'data:', 'blob:')) else None)
            await pg.goto(BASE)
            for t in T:
                if t['id'] != 'interview' or 'index' not in pg.url:
                    await pg.click('.kb-topics a[data-topic="%s"]' % t['id']); await pg.wait_for_load_state()
                await pg.wait_for_timeout(500)
                for lang in ('en', 'zh'):
                    await pg.click('.kb-lang [data-setlang="%s"]' % lang); await pg.wait_for_timeout(200)
                    r = await pg.evaluate("""() => ({lang:document.documentElement.dataset.lang, sw:document.documentElement.scrollWidth,
                       cur:document.querySelector('.kb-topics [aria-current]').dataset.topic, title:document.title})""")
                    print(w, t['id'], r)
                    if r['lang'] != lang or r['sw'] > w or r['cur'] != t['id']: bad.append((w, t['id'], r))
                rail = '.rail' if t['id'] == 'interview' else '.kb-rail'
                pos = "() => { const r = document.querySelector('%s').getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.right)] }" % rail
                a = await pg.evaluate(pos); await pg.click('#kb-menu'); await pg.wait_for_timeout(400); z = await pg.evaluate(pos)
                print('   menu', a, '->', z)
                if a == z: bad.append((w, t['id'], 'menu does nothing'))
                if SH: await pg.screenshot(path=os.path.join(SH, 'app-%s-%d.png' % (t['id'], w)))
                await pg.click('#kb-menu'); await pg.wait_for_timeout(400)
            if not mob:
                await pg.wait_for_function("navigator.serviceWorker.controller !== null || navigator.serviceWorker.ready.then(()=>true)")
                await pg.wait_for_timeout(1500); await c.set_offline(True)
                for t in T:
                    await pg.goto(BASE + t['file']); print('offline', t['id'], await pg.title(), await pg.evaluate("document.querySelectorAll('section').length"))
        await b.close()
    print('PROBLEMS', bad)
asyncio.run(main())
