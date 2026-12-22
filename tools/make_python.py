"""Python topic: the ten pages of the artifact "Python for Agent Developers" -> one topic page (out/python.html)."""
import html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kblib
W = kblib.W
SRC = os.path.join(W, 'src', 'python')
ZH = json.load(open(os.path.join(W, 'zh', 'python.json'), encoding='utf-8')) if os.path.exists(os.path.join(W, 'zh', 'python.json')) else {}
ZP, ZC, ZL, ZG = ZH.get('parts', {}), ZH.get('ch', {}), ZH.get('h3', {}), ZH.get('guide', {})
ZT = ZH.get('tags', {})          # labels of the note boxes: English -> Chinese
FIX = ZH.get('fix', [])          # [[old, new, note], ...] review corrections applied to the text


def title(en_html, zh):
    if not zh:
        return '<span class="kb-tt">%s</span>' % en_html
    return '<span class="kb-tt"><span class="zh">%s</span><span class="en">%s</span></span><span class="kb-sub zh">%s</span>' % (zh, en_html, en_html)


def relink(s):
    s = re.sub(r'href="part-(\d)\.html#([^"]+)"', r'href="#py-\2"', s)
    s = re.sub(r'href="part-(\d)\.html"', r'href="#py-part-\1"', s)
    s = re.sub(r'href="index\.html"', 'href="#top"', s)
    s = re.sub(r'href="#(s\d[^"]*|summary|related)"', r'href="#py-\1"', s)
    return s


def reid(s):
    """Prefix ids outside svg."""
    out, pos = [], 0
    for m in re.finditer(r'<svg.*?</svg>', s, re.S):
        out.append(re.sub(r'\sid="([^"]+)"', r' id="py-\1"', s[pos:m.start()])); out.append(m.group(0)); pos = m.end()
    out.append(re.sub(r'\sid="([^"]+)"', r' id="py-\1"', s[pos:]))
    return ''.join(out)


parts, chapters, nfig, nh3, npre = [], [], 0, 0, 0
for i in range(10):
    s = kblib.rd(SRC, 'part-%d.html' % i)
    for old, new, _ in FIX:
        s = s.replace(old, new)
    main = s[s.index('<main'):s.index('</main>')]
    eyebrow = re.search(r'<div class="eyebrow">(.*?)</div>', main, re.S).group(1).strip()
    h1 = re.search(r'<h1>(.*?)</h1>', main, re.S).group(1).strip()
    lede = re.search(r'<p class="lede">(.*?)</p>', main, re.S).group(1).strip()
    pz = ZP.get(str(i), {})
    parts.append({'n': i, 'en': h1, 'zh': pz.get('t', ''), 'eyebrow': eyebrow, 'lede': lede, 'ledez': pz.get('d', '')})
    secs = re.findall(r'<section id="([^"]+)">(.*?)</section>', main, re.S)
    assert len(secs) == main.count('<section'), 'nested or unparsed sections in part %d' % i
    first = True
    for sid, body in secs:
        m = re.search(r'<h2>\s*(?:<span class="num">(.*?)</span>)?(.*?)</h2>', body, re.S)
        num, ten = (m.group(1) or '').strip(), m.group(2).strip()
        body = body[:m.start()] + body[m.end():]
        cz = ZC.get(sid, {})
        if cz.get('en'):
            ten = cz['en']
        body = re.sub(r'<h3 id="related">.*?(?=<div class="keys">)', '', body, flags=re.S)   # links into the private notes repo
        # lessons
        ll, kk = cz.get('l', []), [0]

        def h3(mm):
            global nh3
            nh3 += 1
            hid = re.search(r'id="([^"]+)"', mm.group(1)).group(1)
            zt = ll[kk[0]] if kk[0] < len(ll) else ZL.get(hid, '')
            kk[0] += 1
            return '<h3 id="%s" class="kb-h3">%s</h3>' % (hid, title(mm.group(2).strip(), zt))
        body = re.sub(r'<h3([^>]*)>(.*?)</h3>', h3, body, flags=re.S)
        if ll and len(ll) != kk[0]:
            print('  %s: %d zh lesson titles for %d lessons' % (sid, len(ll), kk[0]))
        def fig(mm):
            global nfig
            nfig += 1
            return '<figure id="fig-%d">' % nfig if 'id=' not in mm.group(0) else mm.group(0)
        body = re.sub(r'<figure[^>]*>', fig, body)
        npre += body.count('<pre')
        body = reid(relink(body))
        body = re.sub(r'<span class="tag">([^<]+)</span>', lambda t: ('<span class="tag"><span class="zh">%s</span><span class="en">%s</span></span>' % (ZT[t.group(1)], t.group(1))) if t.group(1) in ZT else t.group(0), body)
        pe = 'Part %d · %s' % (i, h1)
        pzh = ('第 %d 部分 · %s' % (i, pz['t'])) if pz.get('t') else pe
        guide = ''
        if cz.get('g'):
            guide = '<div class="kb-guide"><p><span class="kb-gl">本章要点</span>%s</p><ul>%s</ul></div>' % (cz.get('s', ''), ''.join('<li>%s</li>' % g for g in cz['g']))
        intro = ''
        if first:
            first = False
            intro = ('<div class="kb-partintro" id="py-part-%d"><p class="kb-pin"><span class="zh">%s</span><span class="en">%s</span></p>'
                     '<p class="kb-pit">%s</p>%s<p%s>%s</p></div>') % (
                i, ('第 %d 部分 · %s' % (i, eyebrow.split('·')[-1].strip())) if pz.get('t') else eyebrow, eyebrow,
                title(h1, pz.get('t', '')) if False else ('<span class="zh">%s</span><span class="en">%s</span>' % (pz['t'], h1) if pz.get('t') else h1),
                ('<p class="zh">%s</p>' % pz['d']) if pz.get('d') else '', ' class="en"' if pz.get('d') else '', lede)
        chapters.append(intro + (
            '<section class="kb-ch" id="py-%s" data-part="%d|%s" data-part-en="%d|%s">'
            '<span class="kb-pt"><span class="zh">%s</span><span class="en">%s</span></span>'
            '<div class="kb-chhead"><h2 class="kb-h2"><span class="kb-no">%s</span>%s</h2><button type="button" class="kb-done"></button></div>'
            '%s%s</section>') % (sid, i, pz.get('t') or h1, i, h1, pzh, pe, num, title(ten, cz.get('t', '')), guide, body))

# hero: from the landing page
idx = kblib.rd(SRC, 'index.html')
im = idx[idx.index('<main'):idx.index('</main>')]
figs = re.findall(r'(<h2[^>]*><span class="num">(MAP|WHERE)</span>(.*?)</h2>\s*<div class="read"><p>(.*?)</p></div>\s*(<figure>.*?</figure>))', im, re.S)
legend = re.search(r'<div class="legend">.*?</div>', im, re.S).group(0)
start = re.search(r'<h2><span class="num">START</span>.*?(<div class="tbl">.*?</div>)', im, re.S).group(1)
hz = ZH.get('hero', {})
hero = ['<div class="kb-hero" id="top">',
        '<h1><span class="zh">%s</span><span class="en">Python for Agent Developers</span></h1>' % hz.get('h1', 'Python for Agent Developers'),
        '<p class="kb-lede"><span class="zh">%s</span><span class="en">Everything a JS/TS developer needs to build a Python agent backend: the language, typing, async, errors, security, performance, and the 2026 agent patterns. Each idea is shown in Python next to its JS equivalent, with a diagram wherever the mechanism is easier to see than to read.</span></p>' % hz.get('lede', ''),
        '<div class="kb-pills"><span><b>10</b><span class="zh">部分</span><span class="en">parts</span></span><span><b>%d</b><span class="zh">章</span><span class="en">chapters</span></span><span><b>%d</b><span class="zh">小节</span><span class="en">lessons</span></span><span><b>%d</b><span class="zh">张图</span><span class="en">charts</span></span><span><b>%d</b><span class="zh">段代码</span><span class="en">code samples</span></span></div>' % (len(chapters), nh3, nfig + 2, npre)]
if hz.get('how'):
    hero.append('<div class="kb-panel zh"><h4>怎么读这一份</h4>%s</div>' % hz['how'])
hero.append('<div class="kb-panel"><h4><span class="zh">十个部分</span><span class="en">Ten parts, one path</span></h4><div class="kb-partsgrid">%s</div></div>' % ''.join(
    '<a href="#py-part-%d"><b>%d</b>%s<small>%s</small></a>' % (p['n'], p['n'], ('<span class="zh">%s</span><span class="en">%s</span>' % (p['zh'], p['en'])) if p['zh'] else p['en'],
        (lambda e: '<span class="zh">%s</span><span class="en">%s</span>' % (re.sub(r'Sections? (\S+)', r'第 \1 节', e), e))(p['eyebrow'].split('·')[-1].strip())) for p in parts))
for whole, key, t, para, figure in figs:
    fid = 'fig-map' if key == 'MAP' else 'fig-where'
    tz = {'MAP': '十个部分，一条路线', 'WHERE': '服务的每一块在哪一部分讲'}[key]
    hero.append('<h3 class="kb-hh"><span class="zh">%s</span><span class="en">%s</span></h3><p>%s</p>%s' % (tz, t.strip(), para, relink(figure).replace('<figure>', '<figure id="%s">' % fid)))
hero.append(legend)
hero.append('<h3 class="kb-hh"><span class="zh">从哪里开始</span><span class="en">Where to start</span></h3>' + relink(start))
hero.append('</div>')

kit_css, dl_js = kblib.chart_assets()
css = kblib.unify_fonts(kblib.scope_css(kblib.rd(SRC, 'style.css')))
css += ('\n:root{--f-body:%s;--f-display:%s;--f-mono:%s;--accent:var(--acc);--code-bg:var(--sunk);--code-ink:var(--ink)}\n'
        '.kb-main .page{max-width:none;margin:0;padding:0}.kb-main .kb-hh{margin:26px 0 6px;font-size:17px}.kb-main .read{max-width:820px}'
        '.kb-main p,.kb-main li{max-width:84ch}.kb-main{font-size:15.5px}') % (kblib.SYS, kblib.SYS, kblib.MONO)
css = kblib.scope_css(kit_css) + '\n' + css
foot = ('<footer class="kb-foot"><span class="zh">来源：Jace 的 artifact「Python for Agent Developers」（2026-08 写成，2026-12-21 复核并并入知识库）。2026-12-22 第二次复核，并写了完整的中文正文；图里的文字仍是英文。</span>'
        '<span class="en">Source: Jace\'s artifact "Python for Agent Developers" (written August 2026; reviewed and brought into the library on 2026-12-21; reviewed again, with a full Chinese text, on 2026-12-22).</span></footer>')
js = '<script id="doc-hl">\n' + kblib.rd(SRC, 'hl.js') + '\n</script>\n<script id="chart-dl">\n' + dl_js + '\n</script>'
out = kblib.page('python', 'Python · 写给 Agent 开发者', 'Python for Agent Developers', '\n'.join(hero), '\n'.join(chapters) + foot, css, js,
                 '<span class="zh">Python · 写给 Agent 开发者</span><span class="en">Python for Agent Developers</span>')
open(os.path.join(kblib.OUT, 'python.html'), 'w', encoding='utf-8').write(out)
print('python.html %d KB: %d parts, %d chapters, %d lessons, %d figures (+2 in hero), %d code blocks; zh titles: %d chapters, %d lessons, %d guides' % (
    len(out.encode()) // 1024, len(parts), len(chapters), nh3, nfig, npre, len(ZC), len(ZL), sum(1 for c in ZC.values() if c.get('g'))))
