"""Test a tutorial topic page and take screenshots.  python3 tools/t_kb.py PAGE OUTDIR [hash-to-show]"""
import asyncio, json, os, sys
from playwright.async_api import async_playwright
PAGE, OUT = sys.argv[1], sys.argv[2]
TARGET = sys.argv[3] if len(sys.argv) > 3 else ''
name = os.path.basename(PAGE).replace('.html', '')
os.makedirs(OUT, exist_ok=True)

async def run():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        errs = []
        ctx = await b.new_context(viewport={'width': 1440, 'height': 900})
        pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        await pg.goto('file://' + PAGE); await pg.wait_for_timeout(900)
        info = await pg.evaluate("""() => ({
          chapters: document.querySelectorAll('section.kb-ch').length, navSecs: document.querySelectorAll('#kb-nav .kb-sec').length,
          navItems: document.querySelectorAll('#kb-nav li').length, h3: document.querySelectorAll('h3.kb-h3').length,
          figs: document.querySelectorAll('figure').length, dl: document.querySelectorAll('.fig-dl').length, pre: document.querySelectorAll('pre').length,
          copy: document.querySelectorAll('.kb-copy').length, lang: document.documentElement.dataset.lang,
          sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
          dupIds: (() => { const s = {}, d = []; document.querySelectorAll('[id]').forEach(e => { if (s[e.id]) d.push(e.id); s[e.id] = 1 }); return d.slice(0, 12) })(),
          dead: [...document.querySelectorAll('a[href^="#"]')].filter(a => a.getAttribute('href').length > 1 && !document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)))).map(a => a.getAttribute('href')).slice(0, 15),
          deadN: [...document.querySelectorAll('a[href^="#"]')].filter(a => a.getAttribute('href').length > 1 && !document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)))).length,
          rel: [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href')).filter(h => !/^(#|https?:|mailto:)/.test(h) && !/^(index|python|sql|dsh)\\.html$/.test(h)).slice(0, 10),
          title: document.title })""")
        print(json.dumps(info, ensure_ascii=False))
        await pg.screenshot(path=f'{OUT}/{name}-zh-top.png')
        if TARGET:
            await pg.evaluate("id => document.getElementById(id).scrollIntoView()", TARGET); await pg.wait_for_timeout(500)
            await pg.screenshot(path=f'{OUT}/{name}-zh-target.png')
        await pg.click('[data-setlang="en"]'); await pg.wait_for_timeout(300)
        if TARGET:
            await pg.evaluate("id => document.getElementById(id).scrollIntoView()", TARGET); await pg.wait_for_timeout(400)
        await pg.screenshot(path=f'{OUT}/{name}-en-target.png')
        await pg.fill('#kb-q', 'index'); await pg.wait_for_timeout(300)
        print('search:', await pg.evaluate("document.getElementById('kb-hits').textContent"), '| title:', await pg.title())
        await pg.fill('#kb-q', ''); await pg.click('[data-setlang="zh"]')
        await ctx.close()
        for dark in (False, True):
            ctx = await b.new_context(viewport={'width': 390, 'height': 800}, device_scale_factor=2, is_mobile=True, has_touch=True, color_scheme='dark' if dark else 'light')
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
            await pg.goto('file://' + PAGE + ('#' + TARGET if TARGET else '')); await pg.wait_for_timeout(900)
            over = await pg.evaluate("""() => { const cw = document.documentElement.clientWidth, out = [];
              for (const e of document.querySelectorAll('.kb-main *, .kb-top *')) { if (e.closest('.fig,pre,table,.tbl,.tblw,.scroller,.tw,.kb-topics,svg,.kb-scroll')) continue; const r = e.getBoundingClientRect(); if (r.width && r.right > cw + 1) out.push(e.tagName + '.' + e.className + ' ' + Math.round(r.right)) }
              return {sw: document.documentElement.scrollWidth, cw, n: out.length, out: out.slice(0, 8)} }""")
            print('mobile', 'dark' if dark else 'light', json.dumps(over, ensure_ascii=False))
            await pg.screenshot(path=f'{OUT}/{name}-m-{"dark" if dark else "light"}.png')
            if not dark:
                await pg.click('#kb-menu'); await pg.wait_for_timeout(400)
                await pg.screenshot(path=f'{OUT}/{name}-m-rail.png')
            await ctx.close()
        print('errors:', errs[:5])
        await b.close()
asyncio.run(run())
