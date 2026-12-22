"""Shared helpers of the library build: the frame (top bar, styles, scripts) and the page shell of a tutorial topic."""
import glob, html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, 'topics')      # topic sources, Chinese layer, review log
OUT = os.path.join(ROOT, 'source')     # the artifact's pages
FRAME = os.path.join(ROOT, 'frame')
SYS = '-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Noto Sans SC","Microsoft YaHei",sans-serif'
MONO = '"IBM Plex Mono",ui-monospace,SFMono-Regular,Menlo,monospace'
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
         '<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">')
VIEWPORT = '<meta name="viewport" content="width=device-width, initial-scale=1">'
EARLY = ('<script>try{document.documentElement.dataset.lang=localStorage.getItem("qa-lang")==="en"?"en":"zh"}'
         'catch(e){document.documentElement.dataset.lang="zh"}</script>')
MENU_SVG = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M3 5h14M3 10h14M3 15h14"/></svg>'


def rd(*p):
    return open(os.path.join(*p), encoding='utf-8').read()


def topics():
    return json.load(open(os.path.join(FRAME, 'topics.json'), encoding='utf-8'))


def topbar(current):
    out = ['<header class="kb-top" id="kb-top">',
           '<button type="button" class="kb-menu" id="kb-menu" aria-label="目录 / Contents">' + MENU_SVG + '</button>',
           '<a class="kb-brand" href="index.html">iMart <b>Library</b></a>',
           '<nav class="kb-topics" aria-label="Topics">']
    for t in topics():
        cur = ' aria-current="page"' if t['id'] == current else ''
        name = t['zh'] if t['zh'] == t['en'] else '<span class="zh">%s</span><span class="en">%s</span>' % (t['zh'], t['en'])
        out.append('<a href="%s" data-topic="%s"%s>%s<i>%s</i></a>' % (t['file'], t['id'], cur, name, t.get('count', '')))
    out += ['</nav>',
            '<div class="kb-lang" role="group" aria-label="Language"><button type="button" data-setlang="zh" aria-pressed="true">中文</button>'
            '<button type="button" data-setlang="en" aria-pressed="false">EN</button></div>',
            '</header>']
    return '\n'.join(out)


def frame_head(kind):
    css = rd(FRAME, 'kb.css') + (rd(FRAME, 'kb-interview.css') if kind == 'interview' else rd(FRAME, 'kb-doc.css'))
    return '<style id="kb-css">\n' + css + '</style>'


def frame_js(kind):
    js = rd(FRAME, 'kb-top.js') + ('' if kind == 'interview' else rd(FRAME, 'kb-doc.js'))
    return '<script id="kb-js">\n' + js + '</script>'


def put(page, name, content):
    """Replace what is between <!--kb:name--> and <!--/kb:name-->."""
    a, b = '<!--kb:%s-->' % name, '<!--/kb:%s-->' % name
    if page.count(a) != 1 or page.count(b) != 1:
        raise SystemExit('marker %s missing or repeated' % name)
    i, j = page.index(a) + len(a), page.index(b)
    return page[:i] + '\n' + content + '\n' + page[j:]


def scope_css(css, prefix='.kb-main'):
    """Prefix every selector of a document's stylesheet so it only styles the reading column.
    :root rules (tokens) are kept; html/body rules are dropped (the frame owns the page)."""
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)

    def split_top(s):
        parts, depth, cur = [], 0, ''
        for ch in s:
            if ch in '([':
                depth += 1
            elif ch in ')]':
                depth -= 1
            if ch == ',' and depth == 0:
                parts.append(cur); cur = ''
            else:
                cur += ch
        parts.append(cur)
        return [p.strip() for p in parts if p.strip()]

    def walk(block):
        out, i, n = [], 0, len(block)
        while i < n:
            j = block.find('{', i)
            if j < 0:
                break
            sel = block[i:j].strip()
            depth, k = 1, j + 1
            while k < n and depth:
                if block[k] == '{':
                    depth += 1
                elif block[k] == '}':
                    depth -= 1
                k += 1
            body = block[j + 1:k - 1]
            i = k
            if sel.startswith('@media') or sel.startswith('@supports'):
                inner = walk(body)
                if inner.strip():
                    out.append('%s{%s}' % (sel, inner))
            elif sel.startswith('@'):
                out.append('%s{%s}' % (sel, body))
            else:
                sels = []
                for s in split_top(sel):
                    if s.startswith(':root'):
                        sels.append(s)
                    elif re.match(r'^(html|body)\b', s):
                        continue
                    elif s == '*':
                        sels.append(prefix + ' *')
                    else:
                        sels.append(prefix + ' ' + s)
                if sels:
                    out.append('%s{%s}' % (','.join(sels), re.sub(r'\s+', ' ', body).strip()))
        return '\n'.join(out)
    return walk(css)


def unify_fonts(css):
    css = re.sub(r'"(Public Sans|Archivo|Fraunces)"\s*,\s*', '', css)
    css = re.sub(r'"(Public Sans|Archivo|Fraunces)"', SYS, css)
    return css


def page(topic, title_zh, title_en, hero, chapters, doc_css='', doc_js='', rail_title=''):
    """The whole page of a tutorial topic. hero and chapters are html; doc_css is already scoped."""
    import kbzh
    both, st = kbzh.apply('<section class="kb-ch" id="%s-hero" data-hero>%s</section>\x04%s' % (topic, hero, chapters), topic)   # Chinese lesson text
    hero, chapters = both.split('\x04', 1)
    hero = re.sub(r'^<section class="kb-ch[^"]*" id="[^"]+" data-hero>|</section>$', '', hero)
    st['chapters'].pop(topic + '-hero', None)
    full = sum(1 for a, b in st['chapters'].values() if b and a == b)
    print('  zh body: %d of %d text blocks; %d of %d chapters complete%s' % (st['zh'], st['units'], full, len(st['chapters']),
          ('; %d Chinese blocks no longer match the English (see _unmatched after the next import)' % len(st['stale'])) if st['stale'] else ''))
    return '\n'.join([
        '<!doctype html>', '<html lang="zh-CN" data-lang="zh">', '<head>', '<meta charset="utf-8">', VIEWPORT,
        '<title>%s</title>' % html.escape(title_zh), FONTS, EARLY,
        '<style id="doc-css">\n' + doc_css + '\n</style>',
        '<!--kb:head-->', frame_head('doc'), '<!--/kb:head-->', '</head>',
        '<body data-topic="%s" data-title-zh="%s" data-title-en="%s">' % (topic, html.escape(title_zh, True), html.escape(title_en, True)),
        '<!--kb:top-->', topbar(topic), '<!--/kb:top-->',
        '<div class="kb-app">',
        '<aside class="kb-rail" id="kb-rail" aria-label="Contents">',
        '<div class="kb-rtitle">%s<small id="kb-prog"></small></div>' % rail_title,
        '<div class="kb-find"><input id="kb-q" type="search" autocomplete="off" aria-label="Search"></div>',
        '<span class="kb-hits" id="kb-hits" aria-live="polite"></span>',
        '<label class="kb-bisw" id="kb-bi" hidden><input type="checkbox"><span class="zh">中英对照（英文在上，中文在下）</span><span class="en">Show Chinese under the English</span></label>',
        '<a class="kb-resume" id="kb-resume" href="#"></a>',
        '<nav id="kb-nav"></nav>', '</aside>',
        '<main class="kb-main doc-%s" id="main">' % topic, hero, chapters, '</main>', '</div>',
        doc_js,
        '<!--kb:js-->', frame_js('doc'), '<!--/kb:js-->', '</body>', '</html>', ''])


def chart_assets():
    return rd(FRAME, 'chart-kit.css'), rd(FRAME, 'chart-download.js')
