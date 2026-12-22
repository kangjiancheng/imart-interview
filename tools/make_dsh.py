"""DeepSeek Harness topic: the artifact "DeepSeek Harness Field Manual" (edition 6) -> one topic page (out/dsh.html),
plus what the repository changed after that edition (zh/dsh.json + zh/dsh_changes.html)."""
import html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kblib
W = kblib.W
s = kblib.rd(W, 'src', 'dsh', 'index.html')
ZH = json.load(open(os.path.join(W, 'zh', 'dsh.json'), encoding='utf-8')) if os.path.exists(os.path.join(W, 'zh', 'dsh.json')) else {}
ZP, ZC, ZL = ZH.get('parts', {}), ZH.get('ch', {}), ZH.get('h3', {})
CHG = kblib.rd(W, 'zh', 'dsh_changes.html') if os.path.exists(os.path.join(W, 'zh', 'dsh_changes.html')) else ''
UPD = ZH.get('upd', {})
ALIGN = json.load(open(os.path.join(W, 'dsh_align.json'), encoding='utf-8')) if os.path.exists(os.path.join(W, 'dsh_align.json')) else {'chapters': {}}


def moved(sid):
    """<details> listing the source files this chapter cites that are no longer at that path (tools/dsh_align.py)."""
    c = ALIGN['chapters'].get(sid, {})
    fs, ns = c.get('files', []), c.get('names', [])
    if not fs and not ns:
        return ''
    li = []
    for old, new in fs:
        li.append('<li><code>%s</code> %s</li>' % (html.escape(old), ('→ <code>%s</code>' % html.escape(new)) if new else
                  '<span class="zh">已不在这个路径（移走、改名或删除）</span><span class="en">no longer at this path (moved, renamed or removed)</span>'))
    for n in ns:
        li.append('<li><code>%s</code> <span class="zh">这个名字在最新源码里已经找不到</span><span class="en">this name no longer occurs in the source</span></li>' % html.escape(n))
    return ('<details class="kb-moved"><summary><span class="zh">本章引用的源码里，%d 处已经对不上最新仓库</span><span class="en">%d source references in this chapter no longer match the repository</span></summary><ul>%s</ul></details>'
            % (len(li), len(li), ''.join(li)))
          # chapter id -> [html item, ...] : what changed after edition 6 that touches this chapter

main = s[s.index('<main>') + 6:s.index('</main>')]
rail = s[s.index('<nav class="rail"'):]
rail = rail[:rail.index('</nav>')]
part_of, part = {}, None
PN = 0
for m in re.finditer(r'<div class="part">(.*?)</div>|<a href="#([^"]+)">', rail):
    if m.group(1):
        t = html.unescape(m.group(1)).strip()
        k, _, name = t.partition(' · ')
        if not name:
            k, name = ('R' if t.startswith('Ref') else 'A'), t
        part = (k.strip(), name.strip())
    elif part:
        part_of[m.group(2)] = part


def title(en_html, zh):
    if not zh:
        return '<span class="kb-tt">%s</span>' % en_html
    return '<span class="kb-tt"><span class="zh">%s</span><span class="en">%s</span></span><span class="kb-sub zh">%s</span>' % (zh, en_html, en_html)


hero_src = re.search(r'<header class="hero">(.*?)</header>', main, re.S).group(1)
eyebrow = re.search(r'<div class="eyebrow">(.*?)</div>', hero_src, re.S).group(1)
lede = re.search(r'<p class="lede">(.*?)</p>', hero_src, re.S).group(1)
hero_rest = hero_src[hero_src.index('</p>', hero_src.index('<p class="lede">')) + 4:]
secs = re.findall(r'<section class="ch" id="([^"]+)">(.*?)</section>', main, re.S)
assert len(secs) == main.count('<section'), 'unparsed sections'
chapters, nh3, lastpart = [], 0, None
for sid, body in secs:
    m = re.search(r'<div class="chno">\s*<span class="num">(.*?)</span>(.*?)</div>\s*<h2>(.*?)</h2>', body, re.S)
    num, chips, ten = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
    body = body[:m.start()] + body[m.end():]
    k = [0]

    def h3(mm):
        global nh3
        nh3 += 1; k[0] += 1
        im = re.search(r'id="([^"]+)"', mm.group(1))
        hid = im.group(1) if im else '%s-h%d' % (sid, k[0])
        return '<h3 id="%s" class="kb-h3">%s</h3>' % (hid, title(mm.group(2).strip(), ZL.get(hid, '')))
    body = re.sub(r'<h3([^>]*)>(.*?)</h3>', h3, body, flags=re.S)
    pk, pe = part_of.get(sid, ('', ''))
    pz = ZP.get(pk, pe)
    cz = ZC.get(sid, {})
    guide = ''
    if cz.get('g'):
        guide = '<div class="kb-guide"><p><span class="kb-gl">本章要点</span>%s</p><ul>%s</ul></div>' % (cz.get('s', ''), ''.join('<li>%s</li>' % g for g in cz['g']))
    upd = ''
    mv = moved(sid)
    if UPD.get(sid) or mv:
        upd = ('<div class="kb-upd"><p><b class="kb-ul"><span class="zh">第 6 版之后的变化（对照 2026-12-17 的仓库）</span><span class="en">Changed after edition 6 (checked against the repository of 2026-12-17)</span></b></p>%s%s'
               '<p><a href="#dsh-changes"><span class="zh">全部变化见「版本对齐」一章</span><span class="en">All changes: see "Staying current"</span></a></p></div>') % (
                   ('<ul>%s</ul>' % ''.join('<li>%s</li>' % x for x in UPD[sid])) if UPD.get(sid) else '', mv)
    chapters.append(
        '<section class="kb-ch ch" id="%s" data-part="%s|%s" data-part-en="%s|%s">'
        '<span class="kb-pt"><span class="zh">%s · %s</span><span class="en">%s · %s</span>%s</span>'
        '<div class="kb-chhead"><h2 class="kb-h2"><span class="kb-no">%s</span>%s</h2><button type="button" class="kb-done"></button></div>%s%s%s</section>' % (
            sid, pk, pz, pk, pe, pk, pz, pk, pe, (' ' + chips) if chips else '', num, title(ten, cz.get('t', '')), guide, upd, body))

hz = ZH.get('hero', {})
figs = main.count('<figure')
hero = ['<div class="kb-hero" id="top">',
        '<div class="eyebrow">%s</div>' % eyebrow,
        '<h1><span class="zh">%s</span><span class="en">DeepSeek Harness Field Manual</span></h1>' % hz.get('h1', 'DeepSeek Harness Field Manual'),
        '<p class="kb-lede"><span class="zh">%s</span><span class="en">%s</span></p>' % (hz.get('lede', ''), lede),
        '<div class="kb-pills"><span><b>%d</b><span class="zh">章（含 6 个参考附录）</span><span class="en">chapters (6 are reference appendices)</span></span><span><b>%d</b><span class="zh">小节</span><span class="en">lessons</span></span><span><b>%d</b><span class="zh">张图</span><span class="en">charts</span></span></div>' % (len(chapters) + (1 if CHG else 0), nh3, figs)]
if hz.get('status'):
    hero.append(hz['status'])
if hz.get('how'):
    hero.append('<div class="kb-panel zh"><h4>怎么读这一份</h4>%s</div>' % hz['how'])
hero.append('<div class="hero">%s</div>' % hero_rest)
hero.append('</div>')

kit_css, dl_js = kblib.chart_assets()
doc_css = '\n'.join(re.findall(r'<style[^>]*>(.*?)</style>', s, re.S))
doc_css = re.sub(r'/\*\s*chart-download.*', '', doc_css, flags=re.S) if False else doc_css
css = kblib.scope_css(kit_css) + '\n' + kblib.unify_fonts(kblib.scope_css(doc_css))
css += ('\n:root{--code-bg:var(--sunk)}\n.kb-main{font-size:15.5px}\n.kb-main .page{display:block;max-width:none;margin:0;padding:0}'
        '\n.kb-main .hero{padding:0;border:0}\n.kb-main .kb-pt .chip{margin-left:8px;vertical-align:1px}\n.kb-main .kb-hero .eyebrow{margin-bottom:8px}')
scripts = re.findall(r'<script[^>]*>(.*?)</script>', s, re.S)
keep = [x for x in scripts if 'beforeprint' in x]
js = ''.join('<script>%s</script>\n' % x for x in keep) + '<script id="chart-dl">\n' + dl_js + '\n</script>'
foot = ('<footer class="kb-foot"><span class="zh">来源：Jace 的 artifact「DeepSeek Harness Field Manual」第 6 版（对照 dsh-v0.2.1-alpha.4，2026-10-15）。2026-12-21 对照仓库最新版 dsh-v0.3.0-rc.4 做了版本对齐并并入知识库。DeepSeek Harness 为 MIT 许可的开源项目（© 2026 DeepSeek）。</span>'
        '<span class="en">Source: Jace\'s artifact "DeepSeek Harness Field Manual", edition 6 (checked against dsh-v0.2.1-alpha.4, 2026-10-15). Aligned with the repository at dsh-v0.3.0-rc.4 and brought into the library on 2026-12-21. DeepSeek Harness is open source under the MIT License (© 2026 DeepSeek).</span></footer>')
page = kblib.page('dsh', 'DeepSeek Harness 实战手册', 'DeepSeek Harness Field Manual', '\n'.join(hero), CHG + '\n'.join(chapters) + foot, css, js,
                  '<span class="zh">DeepSeek Harness 实战手册</span><span class="en">DeepSeek Harness Field Manual</span>')
open(os.path.join(kblib.OUT, 'dsh.html'), 'w', encoding='utf-8').write(page)
print('dsh.html %d KB: %d chapters, %d lessons, %d figures; zh: %d chapter titles, %d guides, %d update boxes; changes chapter: %s' % (
    len(page.encode()) // 1024, len(chapters), nh3, figs, sum(1 for c in ZC.values() if c.get('t')), sum(1 for c in ZC.values() if c.get('g')), len(UPD), bool(CHG)))
