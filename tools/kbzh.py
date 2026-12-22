"""Chinese text for lesson bodies, block by block (used by kblib.page and tools/zh_body.py).

A "unit" is one block of prose inside a chapter: a paragraph, a list item, a table cell, a caption, a definition.
Code blocks, charts and the frame's own boxes are never units. Every unit gets a key = hash of its English text
(inline code as `code`, bold as **bold**, links as [text](n)). topics/zh/body/TOPIC.json maps key -> Chinese, written
in the same light markup. The page then carries both:

    <p class="en kb-e">English</p><p class="zh kb-z">中文</p>          (paragraphs)
    <li><span class="en kb-e">English</span><span class="zh kb-z">中文</span></li>   (list items, cells, captions …)

A unit without Chinese is left as it is, so it shows in both languages. When the English changes, its key changes,
the old Chinese no longer matches, and the build reports the unit as untranslated: nothing stale is ever shown.
"""
import hashlib, html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BODY = os.path.join(ROOT, 'topics', 'zh', 'body')
CACHE = os.path.join(ROOT, 'topics', '.cache')

SECTION = re.compile(r'<section class="kb-ch[^"]*" id="([^"]+)"[^>]*>(.*?)</section>', re.S)
MASKS = [('fig', re.compile(r'<svg\b.*?</svg>', re.S)), ('code', re.compile(r'<pre\b.*?</pre>', re.S)),
         ('x', re.compile(r'<script\b.*?</script>|<style\b.*?</style>|<nav\b.*?</nav>', re.S)),
         ('x', re.compile(r'<div class="kb-(?:guide|upd)"[^>]*>.*?</div>|<div class="kb-panel zh">.*?</div>|<div class="kb-pills">.*?</div>', re.S)),
         ('x', re.compile(r'<span class="kb-pt">.*?</span>\s*<div class="kb-chhead">.*?</div>', re.S)),
         ('h', re.compile(r'<h3\b[^>]*>.*?</h3>', re.S))]
SRC = re.compile(r'(<details class="src"[^>]*>\s*<summary\b[^>]*>\s*Sources for this (?:chapter|appendix|reference)\s*</summary>)(.*?)(</details>)', re.S)
OPEN = re.compile(r'<(p|li|td|th|figcaption|dt|dd|h4|summary)\b([^>]*)>|<(div) (class="key")>')
BLOCK_INSIDE = re.compile(r'<(?:p|div|ul|ol|table|pre|figure|h[1-6]|section|blockquote|details|dl|li|td|th|tr|dt|dd)\b|\x00')
PASS = r'</?(?:span|kbd|sup|sub|wbr|br|small|mark)\b[^>]*>'


def to_md(inner):
    """English inner html -> the light markup that is hashed, dumped and imitated by the Chinese. Returns (md, links)."""
    links = []

    def code(m):
        t = html.unescape(re.sub(r'<[^>]+>', '', m.group(1)))
        return ('``%s``' if '`' in t else '`%s`') % t

    def link(m):
        links.append(m.group(1))
        return '[%s](%d)' % (m.group(2), len(links))
    s = re.sub(r'<code\b[^>]*>(.*?)</code>', lambda m: '\x01%s\x01' % code(m).replace('<', '\x02').replace('&', '\x03'), inner, flags=re.S)
    s = re.sub(r'<a\b([^>]*)>(.*?)</a>', link, s, flags=re.S)
    s = re.sub(r'</?(?:strong|b)\b[^>]*>', '**', s)
    s = re.sub(r'</?(?:em|i)\b[^>]*>', '*', s)
    s = re.sub(r'<br\s*/?>', '⏎', s)
    s = html.unescape(s).replace('\xa0', ' ')
    s = s.replace('\x01', '').replace('\x02', '<').replace('\x03', '&')
    return re.sub(r'\s+', ' ', s).strip(), links


def is_prose(md):
    t = re.sub(r'``.+?``|`[^`]*`', ' ', md)
    t = re.sub(PASS, ' ', t)
    t = re.sub(r'\b[A-Za-z0-9]+(?:_[A-Za-z0-9]+)+\b', ' ', t)          # snake_case names are not prose
    return len(re.findall(r'[A-Za-z]{2,}', t)) >= 2


def key_of(md):
    return hashlib.sha1(md.encode('utf-8')).hexdigest()[:10]


TOKEN = re.compile(r'(``.+?``|`[^`]+`)|\[((?:`[^`]*`|[^\]])+?)\]\((\d+)\)|\*\*(.+?)\*\*|(?<![A-Za-z0-9_*])\*(?=\S)(.+?)(?<=\S)\*(?![A-Za-z0-9_*])')


def to_html(z, links):
    """Chinese light markup -> html. links = the <a> attribute strings of the English unit, used by [text](n)."""
    out, pos = [], 0

    def plain(t):
        t = html.escape(t, quote=False).replace('⏎', '<br>')
        return re.sub(r'&lt;(/?(?:span|kbd|sup|sub|wbr|br|small|mark)\b[^&]*?)&gt;', lambda m: '<%s>' % html.unescape(m.group(1)), t)
    for m in TOKEN.finditer(z):
        out.append(plain(z[pos:m.start()])); pos = m.end()
        if m.group(1):
            c = m.group(1)
            c = c[2:-2] if c.startswith('``') else c[1:-1]
            out.append('<code>%s</code>' % html.escape(c, quote=False))
        elif m.group(2):
            k = int(m.group(3))
            if not 1 <= k <= len(links):
                raise ValueError('link (%d) does not exist in the English unit: %s' % (k, z[:60]))
            out.append('<a%s>%s</a>' % (links[k - 1], to_html(m.group(2), links)))
        elif m.group(4):
            out.append('<b>%s</b>' % to_html(m.group(4), links))
        else:
            out.append('<em>%s</em>' % to_html(m.group(5), links))
    out.append(plain(z[pos:]))
    return ''.join(out)


def scan(sec):
    """One chapter's html -> (masked html, masks, units, context). units: dicts with start/end/tag/attrs/inner/md/links/key."""
    masks = []

    def mask(kind):
        def f(m):
            masks.append((kind, m.group(0)))
            return '\x00%d\x00' % (len(masks) - 1)
        return f
    s = sec

    def src(m):                                     # per-chapter source lists are file paths: never translated
        masks.append(('x', m.group(2)))
        return m.group(1) + '\x00%d\x00' % (len(masks) - 1) + m.group(3)
    s = SRC.sub(src, s)
    for kind, rx in MASKS:
        s = rx.sub(mask(kind), s)

    def data_table(m):                      # a query result: every header is a column name (lower-case identifier)
        ths = [html.unescape(re.sub(r'<[^>]+>', '', t)).strip() for t in re.findall(r'<th\b[^>]*>(.*?)</th>', m.group(0), re.S)]
        if any(ths) and all(re.fullmatch(r'|[a-z_?][a-z0-9_?.]*(\([^)]*\))?|\?column\?|…|\.\.\.', t) for t in ths):
            masks.append(('data', m.group(0)))
            return '\x00%d\x00' % (len(masks) - 1)
        return m.group(0)
    s = re.sub(r'<table\b.*?</table>', data_table, s, flags=re.S)
    units, shorts, pos = [], [], 0
    while True:
        m = OPEN.search(s, pos)
        if not m:
            break
        tag, attrs = (m.group(1), m.group(2)) if m.group(1) else ('div', ' ' + m.group(4))
        close = s.find('</%s>' % tag, m.end())
        if close < 0:
            pos = m.end(); continue
        inner = s[m.end():close]
        if BLOCK_INSIDE.search(inner):
            pos = m.end(); continue
        if re.search(r'class="(?:[^"]* )?(?:zh|en)(?: [^"]*)?"', attrs):      # already written in one language by hand
            pos = close + len(tag) + 3; continue
        if re.search(r'class="(?:zh|en)"', inner):                    # already holds both languages
            pos = close + len(tag) + 3; continue
        md, links = to_md(inner)
        if not is_prose(md) and (tag in ('th', 'td', 'dt') or (tag == 'p' and re.fullmatch(r'\*\*[^*]{1,30}\*\*', md))) and 0 < len(md) <= 40 and '`' not in md and re.search(r'[A-Za-z]{2,}', md):
            shorts.append({'start': m.start(), 'end': close + len(tag) + 3, 'tag': tag, 'attrs': attrs, 'inner': inner, 'md': md, 'links': links})
        if is_prose(md):
            units.append({'start': m.start(), 'end': close + len(tag) + 3, 'tag': tag, 'attrs': attrs, 'inner': inner, 'md': md, 'links': links, 'key': key_of(md)})
        pos = close + len(tag) + 3
    return s, masks, units, shorts


def add_class(attrs, cls):
    if 'class="' in attrs:
        return attrs.replace('class="', 'class="%s ' % cls, 1)
    return attrs + ' class="%s"' % cls


def load(topic):
    p = os.path.join(BODY, topic + '.json')
    z, short = {}, {}
    if os.path.exists(p):
        for sid, sec in json.load(open(p, encoding='utf-8')).items():
            if sid == '_short':
                short = sec
            elif sid != '_unmatched':
                z.update(sec)
    return z, short


def apply(chapters, topic):
    """Add the Chinese of every unit that has one. Returns (html, stats); writes the unit cache that zh_body.py reads."""
    z, short = load(topic)
    cache, stats, used, seen_short = {}, {}, set(), {}

    def one(m):
        sid, sec = m.group(1), m.group(2)
        s, masks, units, shorts = scan(sec)
        for u in shorts:                       # one-word headers and labels: translated from the topic's _short list
            seen_short[u['md']] = seen_short.get(u['md'], 0) + 1
            u['short'] = True
        todo = sorted(units + [u for u in shorts if u['md'] in short], key=lambda u: u['start'])
        out, pos, done, rows, n = [], 0, 0, [], 0
        for u in todo:
            if u.get('short'):
                out.append(s[pos:u['start']])
                out.append('<%s%s><span class="en kb-e">%s</span><span class="zh kb-z">%s</span></%s>' % (u['tag'], u['attrs'], u['inner'], to_html(short[u['md']], u['links']), u['tag']))
                pos = u['end']; continue
            n += 1
            ctx = []
            for k in re.findall(r'\x00(\d+)\x00', s[pos:u['start']]):
                kind, raw = masks[int(k)]
                if kind == 'code':
                    t = html.unescape(re.sub(r'<[^>]+>', '', raw)).strip().split('\n')
                    ctx.append('code: ' + ' ⏎ '.join(x.strip()[:90] for x in [l for l in t if l.strip()][:2]))
                elif kind == 'fig':
                    a = re.search(r'aria-label="([^"]*)"', raw)
                    ctx.append('figure: ' + (html.unescape(a.group(1))[:110] if a else ''))
                elif kind == 'h':
                    ctx.append('## ' + re.sub(r'\s+', ' ', html.unescape(re.sub(r'<span class="kb-sub zh">.*?</span>|<span class="zh">.*?</span>|<[^>]+>', '', raw))).strip())
            rows.append({'n': n, 'tag': u['tag'], 'md': u['md'], 'key': u['key'], 'ctx': ctx})
            out.append(s[pos:u['start']])
            zh = z.get(u['key'])
            if zh is None:
                out.append(s[u['start']:u['end']])
            else:
                used.add(u['key']); done += 1
                zh_html = to_html(zh, u['links'])
                if u['tag'] == 'p':
                    out.append('<p%s>%s</p><p%s>%s</p>' % (add_class(u['attrs'], 'en kb-e'), u['inner'],
                                                           add_class(re.sub(r'\sid="[^"]*"', '', u['attrs']), 'zh kb-z'), zh_html))
                else:
                    out.append('<%s%s><span class="en kb-e">%s</span><span class="zh kb-z">%s</span></%s>' % (u['tag'], u['attrs'], u['inner'], zh_html, u['tag']))
            pos = u['end']
        out.append(s[pos:])
        body = re.sub(r'\x00(\d+)\x00', lambda k: masks[int(k.group(1))][1], ''.join(out))
        cache[sid] = rows
        stats[sid] = (done, len(units))
        cls = ' kb-haszh' if units and done == len(units) else (' kb-partzh' if done else '')
        head = m.group(0)[:m.start(2) - m.start(0)]
        if cls:
            head = head.replace('class="kb-ch', 'class="kb-ch' + cls, 1)
        return head + body + '</section>'
    res = SECTION.sub(one, chapters)
    os.makedirs(CACHE, exist_ok=True)
    json.dump(cache, open(os.path.join(CACHE, topic + '.units.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump(seen_short, open(os.path.join(CACHE, topic + '.short.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    stale = sorted(set(z) - used)
    return res, {'chapters': stats, 'units': sum(b for a, b in stats.values()), 'zh': sum(a for a, b in stats.values()), 'stale': stale}
