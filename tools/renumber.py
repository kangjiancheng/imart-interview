#!/usr/bin/env python3
"""Renumber "AI Agent 面试题库" and rebuild everything that is derived from the order of its chapters and questions.

Usage (from the repo root):  python3 tools/renumber.py            # rewrites source/index.html in place
                             python3 tools/renumber.py some.html  # another file

The page is the only source, and it is bilingual (Chinese + English, since 2026-12-21). To add, move or delete a
question, edit the <article class="qa"> blocks in source/index.html, then run this script, then tools/build.py.
Never type a number by hand: this script writes

  * chapter numbers       <h2><span class="pt">…</span><span class="no">N</span>…   (.pt is the part, both languages)
  * question numbers      <h3><span class="qn">N.M</span><span class="tt"><span class="zh">…</span><span class="en">…</span></span></h3>
  * the sidebar           everything inside <nav id="nav">…</nav>   (parts, chapters, questions, counts; both languages)
  * the parts overview    everything between <!--parts--> and <!--/parts-->
  * cross references      <a class="ref" href="#question-id"></a>  → N.M
                          <a class="ref" href="#s-chapter"></a>    → 第 N 章, or "Chapter N" inside an English answer
                          (<div class="ans-en">) or with data-en; add data-short for a bare "N"
  * chapter lists in SVG  <text data-chs="s-intro s-hr">…</text>   → 第 2、19 章, or "Ch. 2, 19" inside an English answer
                          ("a..b" inside data-chs makes a range)
  * totals                <b data-count="q|fig|ch|new|part">…</b>   (fig counts Chinese figures only, not the "-en" copies)

What it needs from the page:
  <section class="sec" id="s-…" data-nav="中文目录名" data-nav-en="English nav title"
           data-part="C|中文部分名" data-part-en="C|English part name" [data-part-desc="…" data-part-desc-en="…"]>
      <h2><span class="no"></span><span class="zh">…</span><span class="en">…</span></h2> …
      <article class="qa" id="…" data-lv="1|2|3" [data-new="2026-12"]> h3 as above, then
          <div class="ans">Chinese answer</div><div class="ans-en" lang="en">English answer</div>
  Consecutive sections with the same data-part form one part; the descriptions are read from the first of them.
  data-lv: 1 必背 / Must-know, 2 常考 / Common, 3 拓展 / Extra.

It stops with an error, and writes nothing, when an id is used twice, a link points at an id that is not on the page,
or a question has no English answer.
"""
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'source', 'index.html')

SEC_RE = re.compile(r'<section class="sec" id="([^"]+)"([^>]*)>')
ART_RE = re.compile(r'(<article class="qa" id="([^"]+)"([^>]*)><h3><span class="qn">)[^<]*'
                    r'(</span><span class="tt"><span class="zh">)(.*?)(</span><span class="en">)(.*?)(</span></span></h3>)', re.S)
H2_RE = re.compile(r'<h2>(?:<span class="pt">.*?</span>)?<span class="no">[^<]*</span>')


def attr(attrs, name):
    m = re.search(r'\b%s="([^"]*)"' % re.escape(name), attrs)
    return html.unescape(m.group(1)) if m else None


def plain(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', s)).strip()


def esc(t):
    return html.escape(t, quote=False)


def bi(zh, en, tag='span'):
    return '<{0} class="zh">{1}</{0}><{0} class="en">{2}</{0}>'.format(tag, esc(zh), esc(en))


def main():
    s = open(PATH, encoding='utf-8').read()
    errors = []

    # ---- 1. chapters and questions, in page order
    secs = []
    marks = list(SEC_RE.finditer(s))
    end_all = s.index('<footer>') if '<footer>' in s else len(s)
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else end_all
        a = m.group(2)
        letter, _, pname = (attr(a, 'data-part') or '|').partition('|')
        _, _, pname_en = (attr(a, 'data-part-en') or '|').partition('|')
        arts = [(x.group(2), x.group(3), plain(x.group(5)), plain(x.group(7))) for x in ART_RE.finditer(s, m.end(), end)]
        body = s[m.end():end]
        n_articles = len(re.findall(r'<article class="qa"', body))
        if n_articles != len(arts):
            errors.append('chapter %s: %d <article class="qa"> blocks but %d have the expected bilingual <h3>' % (m.group(1), n_articles, len(arts)))
        if body.count('<div class="ans-en"') != n_articles:
            errors.append('chapter %s: %d questions but %d English answers' % (m.group(1), n_articles, body.count('<div class="ans-en"')))
        secs.append({'id': m.group(1), 'nav': attr(a, 'data-nav') or m.group(1), 'nav_en': attr(a, 'data-nav-en') or attr(a, 'data-nav') or m.group(1),
                     'letter': letter, 'part': pname, 'part_en': pname_en or pname,
                     'desc': attr(a, 'data-part-desc') or '', 'desc_en': attr(a, 'data-part-desc-en') or '',
                     'start': m.start(), 'end': end, 'arts': arts})
    if not secs:
        sys.exit('no <section class="sec"> found in ' + PATH)

    num, chap = {}, {}
    for n, sec in enumerate(secs, 1):
        sec['n'] = n
        chap[sec['id']] = n
        for k, art in enumerate(sec['arts'], 1):
            if art[0] in num:
                errors.append('question id used twice: ' + art[0])
            num[art[0]] = '%d.%d' % (n, k)

    # ---- 2. numbers in headings (from the end so offsets stay valid)
    for sec in reversed(secs):
        body = s[sec['start']:sec['end']]
        body = ART_RE.sub(lambda a: a.group(1) + num[a.group(2)] + ''.join(a.group(g) for g in range(4, 9)), body)
        if sec['part']:
            pt = '<span class="pt">%s</span>' % bi('%s · %s' % (sec['letter'], sec['part']), '%s · %s' % (sec['letter'], sec['part_en']))
        else:
            pt = ''
        head = '<h2>' + pt + '<span class="no">%d</span>' % sec['n']
        body, k = H2_RE.subn(lambda _: head, body, count=1)
        if k != 1:
            errors.append('chapter %s has no <h2><span class="no">…' % sec['id'])
        s = s[:sec['start']] + body + s[sec['end']:]

    # ---- 3. cross references (English inside <div class="ans-en"> or with data-en)
    en_spans = []
    for m in re.finditer(r'<div class="ans-en"', s):
        depth, i = 0, m.start()
        for t in re.finditer(r'<(/?)div\b', s[m.start():]):
            depth += -1 if t.group(1) else 1
            if depth == 0:
                en_spans.append((m.start(), m.start() + t.end()))
                break
    starts = [a for a, _ in en_spans]
    import bisect

    def in_en(pos):
        k = bisect.bisect_right(starts, pos) - 1
        return k >= 0 and en_spans[k][0] <= pos < en_spans[k][1]

    def ref(m):
        attrs, target = m.group(1), m.group(2)
        if target in num:
            text = num[target]
        elif target in chap:
            english = 'data-en' in attrs or in_en(m.start())
            text = str(chap[target]) if 'data-short' in attrs else ('Chapter %d' % chap[target] if english else '第 %d 章' % chap[target])
        else:
            errors.append('<a class="ref"> points at an unknown id: #' + target)
            text = m.group(3)
        return '<a class="ref"%s href="#%s">%s</a>' % (attrs, target, text)
    s = re.sub(r'<a class="ref"((?: data-(?:short|en))*) href="#([^"]+)">([^<]*)</a>', ref, s)

    def chs(m):
        out = []
        for tok in m.group(2).split():
            a, dots, b = tok.partition('..')
            bad = [t for t in ((a, b) if dots else (a,)) if t not in chap]
            for t in bad:
                errors.append('data-chs names an unknown chapter: ' + t)
            if bad:
                continue
            out.append('%d–%d' % (chap[a], chap[b]) if dots else str(chap[a]))
        if in_en(m.start()):
            return m.group(1) + ('Ch. ' if len(out) == 1 and '–' not in out[0] else 'Ch. ') + ', '.join(out) + m.group(3)
        return m.group(1) + '第 ' + '、'.join(out) + ' 章' + m.group(3)
    s = re.sub(r'(<text\b[^>]*\bdata-chs="([^"]+)"[^>]*>)[^<]*(</text>)', chs, s)

    # ---- 4. sidebar and parts overview
    nav, parts, last = [], [], None
    for sec in secs:
        if (sec['letter'], sec['part']) != last and sec['part']:
            last = (sec['letter'], sec['part'])
            nav.append('<div class="nav-part" data-part="%s"><b>%s</b>%s</div>' % (sec['letter'], sec['letter'], bi(sec['part'], sec['part_en'])))
            parts.append({'letter': sec['letter'], 'name': sec['part'], 'name_en': sec['part_en'], 'desc': sec['desc'], 'desc_en': sec['desc_en'], 'secs': []})
        if parts:
            parts[-1]['secs'].append(sec)
        items = ''.join('<li data-lv="%s"%s><a href="#%s"><span class="n">%s</span>%s</a></li>'
                        % (attr(a, 'data-lv') or '2', ' data-new' if 'data-new' in a else '', aid, num[aid], bi(html.unescape(t), html.unescape(t_en)))
                        for aid, a, t, t_en in sec['arts'])
        nav.append('<div class="nav-sec" data-for="%s" data-part="%s"><a class="nav-h" href="#%s"><b>%d</b>%s<i>%d</i></a><ol>%s</ol></div>'
                   % (sec['id'], sec['letter'], sec['id'], sec['n'], bi(sec['nav'], sec['nav_en']), len(sec['arts']), items))
    s, k = re.subn(r'(<nav id="nav">).*?(</nav>)', lambda m: m.group(1) + '\n' + '\n'.join(nav) + '\n' + m.group(2), s, count=1, flags=re.S)
    if k != 1:
        errors.append('<nav id="nav">…</nav> not found')

    cards = []
    for p in parts:
        rows = ''.join('<a href="#%s"><span class="n">%d</span>%s<i>%s</i></a>'
                       % (x['id'], x['n'], bi(x['nav'], x['nav_en']), bi('%d 题' % len(x['arts']), '%d Qs' % len(x['arts']))) for x in p['secs'])
        cards.append('<div class="part"><h5><b>%s</b>%s</h5><p>%s</p>%s</div>' % (p['letter'], bi(p['name'], p['name_en']), bi(p['desc'], p['desc_en']), rows))
    if '<!--parts-->' in s:
        s = re.sub(r'<!--parts-->.*?<!--/parts-->', lambda _: '<!--parts-->\n' + '\n'.join(cards) + '\n<!--/parts-->', s, count=1, flags=re.S)

    # ---- 5. totals
    figs = [f for f in re.findall(r'<figure\b[^>]*\bid="([^"]+)"[^>]*>\s*<div class="fig">', s) if not f.endswith('-en')]
    counts = {'q': len(num), 'ch': len(secs), 'part': len(parts), 'fig': len(figs),
              'new': sum(1 for sec in secs for _, a, _, _ in sec['arts'] if 'data-new' in a)}
    s = re.sub(r'(<b data-count="(\w+)">)[^<]*(</b>)',
               lambda m: m.group(1) + str(counts[m.group(2)]) + m.group(3) if m.group(2) in counts else m.group(0), s)

    # ---- 6. checks
    seen = set()
    for i in re.findall(r'\sid="([^"]+)"', s):
        if i in seen:
            errors.append('id used twice on the page: ' + i)
        seen.add(i)
    for target in set(re.findall(r'href="#([^"]+)"', s)):
        if target not in seen:
            errors.append('link to an id that is not on the page: #' + target)
    for f in figs:
        if f + '-en' not in seen:
            errors.append('figure %s has no English copy (%s-en)' % (f, f))

    if errors:
        sys.exit('renumber: nothing written.\n  ' + '\n  '.join(sorted(set(errors))))
    open(PATH, 'w', encoding='utf-8').write(s)
    print('renumbered %s: %d parts, %d chapters, %d questions (%d new), %d figures (+ English copies)'
          % (os.path.relpath(PATH), counts['part'], counts['ch'], counts['q'], counts['new'], counts['fig']))


main()
