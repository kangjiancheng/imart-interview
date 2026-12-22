"""SQL topic: the Markdown tutorial (the complete version, Parts 0-27) -> one topic page (out/sql.html).
This is also the pattern for any topic written in Markdown: '## ' = chapter, '### ' = lesson."""
import html, json, os, re, sys
import markdown
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kblib
W = kblib.W
SRC = os.path.join(W, 'src', 'sql', 'tutorial.md')
ZH = json.load(open(os.path.join(W, 'zh', 'sql.json'), encoding='utf-8')) if os.path.exists(os.path.join(W, 'zh', 'sql.json')) else {}
ZC, ZL = ZH.get('ch', {}), ZH.get('h3', {})
md = kblib.rd(SRC)
for old, new, _ in ZH.get('fix', []):
    if old not in md:
        sys.exit('fix text not found: ' + old[:80])
    md = md.replace(old, new)

GROUPS = [('A', '速查', 'At a glance', ['glance']),
          ('B', 'SQL 基础', 'SQL basics', ['p%d' % i for i in range(0, 10)]),
          ('C', '进阶查询与性能', 'Going deeper', ['p%d' % i for i in range(10, 15)]),
          ('D', 'PostgreSQL 与 pgvector', 'PostgreSQL and pgvector', ['p15', 'p16', 'p17']),
          ('E', 'Agent 表设计', 'Designing agent tables', ['p%d' % i for i in range(18, 23)]),
          ('F', '上线之后', 'In production', ['p23', 'p24', 'p25']),
          ('G', '附录', 'Reference', ['p26', 'p27'])]
GROUP_OF = {c: g for g in GROUPS for c in g[3]}
FMT = HtmlFormatter(nowrap=True, classprefix='h-')
codes = []


def fence(m):
    lang, code = m.group(1), m.group(2)
    codes.append((lang, code))
    return '\n\nKBCODE%dX\n\n' % (len(codes) - 1)


def code_html(lang, code):
    if lang in ('sql', 'typescript', 'javascript', 'json', 'bash'):
        lx = get_lexer_by_name('postgresql' if lang == 'sql' else lang)
        return '<pre class="kb-code" data-lang="%s"><code>%s</code></pre>' % (lang, highlight(code, lx, FMT).rstrip('\n'))
    cls = 'kb-diagram' if re.search(r'[┌└│─▶▼◀╔║═]', code) else 'kb-out'
    return '<pre class="%s"><code>%s</code></pre>' % (cls, html.escape(code.rstrip('\n'), quote=False))


def slug(t):
    t = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', t)
    t = t.replace('`', '').lower()
    t = re.sub(r'[^\w\- ]', '', t, flags=re.U)
    return t.replace(' ', '-')


body = md[md.index('**For a developer who has never written SQL'):]
body = body.rstrip() + '\n'
body = re.sub(r'^> 📖.*?\n(?:>.*\n)*', '', body, flags=re.M)   # the "read online" pointer to the old page
body = re.sub(r'^```(\w*)[ \t]*\n(.*?)^```[ \t]*$', fence, body, flags=re.S | re.M)
chunks = re.split(r'^## (.+)$', body, flags=re.M)
intro_md, rest = chunks[0], chunks[1:]
MD = lambda t: markdown.markdown(t, extensions=['tables', 'sane_lists'])


def inline(t):
    """A heading's text: inline code, bold and emphasis only (a title such as "1. Pagination" must not become a list)."""
    t = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', t)
    out = []
    for p in re.split(r'(`[^`]*`)', t):
        if len(p) >= 2 and p.startswith('`') and p.endswith('`'):
            out.append('<code>%s</code>' % html.escape(p[1:-1], quote=False))
        else:
            p = html.escape(p, quote=False)
            p = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', p)
            out.append(re.sub(r'(?<!\*)\*(?!\*)(.+?)\*', r'<em>\1</em>', p))
    return ''.join(out)

chapters, slugs, nh3, order = [], {}, 0, []
for k in range(0, len(rest), 2):
    title, text = rest[k].strip(), rest[k + 1]
    if title == 'Table of contents':
        continue
    m = re.match(r'Part (\d+) — (.+)$', title)
    cid = 'p%s' % m.group(1) if m else 'glance'
    num = m.group(1) if m else '—'
    ten = m.group(2) if m else title
    slugs[slug(title)] = 'sql-' + cid
    parts = re.split(r'^### (.+)$', text, flags=re.M)
    out = [MD(parts[0])]
    for j in range(1, len(parts), 2):
        nh3 += 1
        hid = 'sql-%s-%d' % (cid, (j + 1) // 2)
        ht = parts[j].strip()
        slugs.setdefault(slug(ht), hid)
        t_html = inline(ht)
        ll = ZC.get(cid, {}).get('l', [])
        zh = ll[(j + 1) // 2 - 1] if (j + 1) // 2 - 1 < len(ll) else ZL.get(hid, '')
        tt = ('<span class="kb-tt"><span class="zh">%s</span><span class="en">%s</span></span><span class="kb-sub zh">%s</span>' % (zh, t_html, t_html)) if zh else '<span class="kb-tt">%s</span>' % t_html
        # "A · Reading rows → Part 3": keep the pointer as a line under the heading
        ptr = re.findall(r'\[([^\]]*)\]\(([^)]*)\)', ht)
        out.append('<h3 id="%s" class="kb-h3">%s</h3>' % (hid, tt))
        if ptr:
            out.append('<p class="kb-ptr">→ ' + ' · '.join('<a href="%s">%s</a>' % (u, html.escape(x)) for x, u in ptr) + '</p>')
        out.append(MD(parts[j + 1]))
    if ZC.get(cid, {}).get('l') and len(ZC[cid]['l']) != (len(parts) - 1) // 2:
        print('  %s: %d zh lesson titles for %d lessons' % (cid, len(ZC[cid]['l']), (len(parts) - 1) // 2))
    order.append(cid)
    chapters.append((cid, num, ten, ''.join(out)))


def finish(h):
    h = re.sub(r'<p>KBCODE(\d+)X</p>', lambda m: code_html(*codes[int(m.group(1))]), h)
    h = re.sub(r'KBCODE(\d+)X', lambda m: code_html(*codes[int(m.group(1))]), h)
    h = re.sub(r'<table>(.*?)</table>', r'<div class="kb-scroll"><table>\1</table></div>', h, flags=re.S)
    h = re.sub(r'<li>\[ \] ', '<li class="kb-task">', h)

    def link(m):
        s = m.group(1)
        if s in slugs:
            return 'href="#%s"' % slugs[s]
        missing.add(s)
        return m.group(0)
    return re.sub(r'href="#([^"]+)"', link, h)


missing = set()
secs = []
for cid, num, ten, h in chapters:
    g = GROUP_OF[cid]
    cz = ZC.get(cid, {})
    t_html = inline(ten)
    tt = ('<span class="kb-tt"><span class="zh">%s</span><span class="en">%s</span></span><span class="kb-sub zh">%s</span>' % (cz['t'], t_html, t_html)) if cz.get('t') else '<span class="kb-tt">%s</span>' % t_html
    guide = ''
    if cz.get('g'):
        guide = '<div class="kb-guide"><p><span class="kb-gl">本章要点</span>%s</p><ul>%s</ul></div>' % (cz.get('s', ''), ''.join('<li>%s</li>' % x for x in cz['g']))
    secs.append('<section class="kb-ch" id="sql-%s" data-part="%s|%s" data-part-en="%s|%s">'
                '<span class="kb-pt"><span class="zh">%s · %s</span><span class="en">%s · %s</span></span>'
                '<div class="kb-chhead"><h2 class="kb-h2"><span class="kb-no">%s</span>%s</h2><button type="button" class="kb-done"></button></div>%s%s</section>' % (
                    cid, g[0], g[1], g[0], g[2], g[0], g[1], g[0], g[2], num, tt, guide, finish(h)))
hz = ZH.get('hero', {})
npre = len(codes)
hero = ['<div class="kb-hero" id="top">',
        '<h1><span class="zh">%s</span><span class="en">SQL, PostgreSQL and pgvector</span></h1>' % hz.get('h1', 'SQL, PostgreSQL and pgvector'),
        '<p class="kb-lede"><span class="zh">%s</span><span class="en">For a developer who has never written SQL and is building an AI agent product. One tiny dataset, every query shown with its result, every write shown before and after.</span></p>' % hz.get('lede', ''),
        '<div class="kb-pills"><span><b>%d</b><span class="zh">章</span><span class="en">chapters</span></span><span><b>%d</b><span class="zh">小节</span><span class="en">lessons</span></span><span><b>%d</b><span class="zh">段代码与结果</span><span class="en">code and result blocks</span></span><span><b>6</b><span class="zh">张表贯穿全篇</span><span class="en">tables, used throughout</span></span></div>' % (len(secs), nh3, npre)]
if hz.get('how'):
    hero.append('<div class="kb-panel zh"><h4>怎么读这一份</h4>%s</div>' % hz['how'])
hero.append('<div class="kb-panel"><h4><span class="zh">七个部分</span><span class="en">Seven parts</span></h4><div class="kb-partsgrid">%s</div></div>' % ''.join(
    '<a href="#sql-%s"><b>%s</b><span class="zh">%s</span><span class="en">%s</span><small>%s</small></a>' % (
        g[3][0], g[0], g[1], g[2], ('Part %s–%s' % (g[3][0][1:], g[3][-1][1:]) if len(g[3]) > 1 else ('Part ' + g[3][0][1:] if g[3][0] != 'glance' else 'cheat sheet'))) for g in GROUPS))
hero.append('<div class="kb-intro">%s</div>' % finish(MD(intro_md)))
hero.append('</div>')
kit_css, _ = kblib.chart_assets()
tok = re.findall(r'(?:@media[^{]*\{\s*)?:root[^{]*\{[^}]*\}\s*\}?', kit_css)   # only the colour tokens of the chart kit
css = '\n'.join(tok) + '\n' + kblib.rd(kblib.FRAME, 'kb-prose.css')
foot = ('<footer class="kb-foot"><span class="zh">来源：Jace 的笔记《SQL / PostgreSQL / pgvector 完全教程》（Part 0–22 原文，Part 23–25 为 2026-08-10 补写；2026-12-21 在 PostgreSQL 16 上逐条复核并并入知识库）。2026-12-22 第二次复核，并写了完整的中文正文；SQL 语句和查询结果保留原样。</span>'
        '<span class="en">Source: Jace\'s note "SQL, PostgreSQL, and pgvector: A Complete Tutorial" (Parts 0–22 original, Parts 23–25 added 2026-08-10; re-checked on PostgreSQL 16 and brought into the library on 2026-12-21; reviewed again, with a full Chinese text, on 2026-12-22).</span></footer>')
page = kblib.page('sql', 'SQL · PostgreSQL · pgvector', 'SQL, PostgreSQL and pgvector', '\n'.join(hero), '\n'.join(secs) + foot, css, '',
                  '<span class="zh">SQL · PostgreSQL · pgvector</span><span class="en">SQL, PostgreSQL, pgvector</span>')
page = page.replace('<main class="kb-main doc-sql"', '<main class="kb-main kb-prose doc-sql"')
left = len(re.findall(r'KBCODE\d+X', page))
open(os.path.join(kblib.OUT, 'sql.html'), 'w', encoding='utf-8').write(page)
print('sql.html %d KB: %d chapters, %d lessons, %d code blocks (%d placeholders left), unresolved links: %s' % (
    len(page.encode()) // 1024, len(secs), nh3, npre, left, sorted(missing)[:8]))
