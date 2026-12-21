#!/usr/bin/env python3
"""Renumber "AI Agent 面试题库" and rebuild everything that is derived from the order of its chapters and questions.

Usage (from the repo root):  python3 tools/renumber.py            # rewrites source/index.html in place
                             python3 tools/renumber.py some.html  # another file

The page is the only source. To add, move or delete a question, edit the <article class="qa"> blocks in
source/index.html, then run this script, then tools/build.py. Never type a number by hand: this script writes

  * chapter numbers       <h2><span class="pt">…</span><span class="no">N</span>…   (.pt is the part, from data-part)
  * question numbers      <h3><span class="qn">N.M</span><span>title</span></h3>
  * the sidebar           everything inside <nav id="nav">…</nav>   (parts, chapters, questions, counts)
  * the parts overview    everything between <!--parts--> and <!--/parts-->
  * cross references      <a class="ref" href="#question-id">N.M</a>
                          <a class="ref" href="#s-chapter">第 N 章</a>      (add data-short for a bare "N")
  * chapter lists in SVG  <text data-chs="s-intro s-hr">第 2、19 章</text>   ("a..b" inside data-chs makes a range)
  * totals                <b data-count="q|fig|ch|new|part">…</b>

What it needs from the page:
  <section class="sec" id="s-…" data-nav="sidebar title" data-part="C|Agent 核心原理" [data-part-desc="one line"]>
      <h2><span class="no"></span>Chapter title</h2> … <article class="qa" id="…" data-lv="1|2|3" [data-new="2026-12"]>
  Consecutive sections with the same data-part form one part; data-part-desc is read from the first of them.
  data-lv: 1 必背, 2 常考, 3 拓展 (the sidebar filter and the tag after each title use it).

It stops with an error, and writes nothing, when an id is used twice or a link points at an id that is not on the page.
"""
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'source', 'index.html')

SEC_RE = re.compile(r'<section class="sec" id="([^"]+)"([^>]*)>')
ART_RE = re.compile(r'(<article class="qa" id="([^"]+)"([^>]*)><h3><span class="qn">)[^<]*(</span><span>)(.*?)(</span></h3>)', re.S)
H2_RE = re.compile(r'<h2>(?:<span class="pt">.*?</span>)?<span class="no">[^<]*</span>')


def attr(attrs, name):
    m = re.search(r'\b%s="([^"]*)"' % re.escape(name), attrs)
    return m.group(1) if m else None


def plain(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', s)).strip()


def main():
    s = open(PATH, encoding='utf-8').read()
    errors = []

    # ---- 1. chapters and questions, in page order
    secs = []
    marks = list(SEC_RE.finditer(s))
    end_all = s.index('<footer>') if '<footer>' in s else len(s)
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else end_all
        part = attr(m.group(2), 'data-part') or '|'
        letter, _, pname = part.partition('|')
        arts = [(a.group(2), a.group(3), plain(a.group(5))) for a in ART_RE.finditer(s, m.end(), end)]
        n_articles = len(re.findall(r'<article class="qa"', s[m.end():end]))
        if n_articles != len(arts):
            errors.append('chapter %s: %d <article class="qa"> blocks but %d have the expected <h3><span class="qn">…'
                          % (m.group(1), n_articles, len(arts)))
        secs.append({'id': m.group(1), 'nav': attr(m.group(2), 'data-nav') or m.group(1), 'letter': letter, 'part': pname,
                     'desc': attr(m.group(2), 'data-part-desc') or '', 'start': m.start(), 'end': end, 'arts': arts})
    if not secs:
        sys.exit('no <section class="sec"> found in ' + PATH)

    num = {}       # question id -> "N.M"
    chap = {}      # chapter id -> N
    for n, sec in enumerate(secs, 1):
        sec['n'] = n
        chap[sec['id']] = n
        for k, (aid, _, _) in enumerate(sec['arts'], 1):
            if aid in num:
                errors.append('question id used twice: ' + aid)
            num[aid] = '%d.%d' % (n, k)

    # ---- 2. numbers in headings (work from the end so offsets stay valid)
    for sec in reversed(secs):
        body = s[sec['start']:sec['end']]
        body = ART_RE.sub(lambda a: a.group(1) + num[a.group(2)] + a.group(4) + a.group(5) + a.group(6), body)
        label = ('%s · %s' % (sec['letter'], sec['part'])) if sec['part'] else ''
        head = ('<h2><span class="pt">%s</span>' % html.escape(label, quote=False) if label else '<h2>') + '<span class="no">%d</span>' % sec['n']
        body, k = H2_RE.subn(lambda _: head, body, count=1)
        if k != 1:
            errors.append('chapter %s has no <h2><span class="no">…' % sec['id'])
        s = s[:sec['start']] + body + s[sec['end']:]

    # ---- 3. cross references
    def ref(m):
        attrs, target = m.group(1), m.group(2)
        if target in num:
            text = num[target]
        elif target in chap:
            text = str(chap[target]) if 'data-short' in attrs else '第 %d 章' % chap[target]
        else:
            errors.append('<a class="ref"> points at an unknown id: #' + target)
            text = m.group(3)
        return '<a class="ref"%s href="#%s">%s</a>' % (attrs, target, text)
    s = re.sub(r'<a class="ref"((?: data-short)?) href="#([^"]+)">([^<]*)</a>', ref, s)

    def chs(m):
        out = []
        for tok in m.group(2).split():
            a, dots, b = tok.partition('..')
            for t in (a, b) if dots else (a,):
                if t not in chap:
                    errors.append('data-chs names an unknown chapter: ' + t)
            if any(t not in chap for t in ((a, b) if dots else (a,))):
                continue
            out.append('%d–%d' % (chap[a], chap[b]) if dots else str(chap[a]))
        return m.group(1) + '第 ' + '、'.join(out) + ' 章' + m.group(3)
    s = re.sub(r'(<text\b[^>]*\bdata-chs="([^"]+)"[^>]*>)[^<]*(</text>)', chs, s)

    # ---- 4. sidebar and parts overview
    nav, parts, last = [], [], None
    for sec in secs:
        if (sec['letter'], sec['part']) != last and sec['part']:
            last = (sec['letter'], sec['part'])
            nav.append('<div class="nav-part" data-part="%s"><b>%s</b>%s</div>' % (sec['letter'], sec['letter'], html.escape(sec['part'], quote=False)))
            parts.append({'letter': sec['letter'], 'name': sec['part'], 'desc': sec['desc'], 'secs': []})
        if parts:
            parts[-1]['secs'].append(sec)
        items = ''.join('<li data-lv="%s"%s><a href="#%s"><span>%s</span>%s</a></li>'
                        % (attr(a, 'data-lv') or '2', ' data-new' if 'data-new' in a else '', aid, num[aid], html.escape(html.unescape(title), quote=False))
                        for aid, a, title in sec['arts'])
        nav.append('<div class="nav-sec" data-for="%s" data-part="%s"><a class="nav-h" href="#%s"><b>%d</b>%s<i>%d</i></a><ol>%s</ol></div>'
                   % (sec['id'], sec['letter'], sec['id'], sec['n'], html.escape(sec['nav'], quote=False), len(sec['arts']), items))
    s, k = re.subn(r'(<nav id="nav">).*?(</nav>)', lambda m: m.group(1) + '\n' + '\n'.join(nav) + '\n' + m.group(2), s, count=1, flags=re.S)
    if k != 1:
        errors.append('<nav id="nav">…</nav> not found')

    cards = []
    for p in parts:
        rows = ''.join('<a href="#%s"><span>%d</span>%s<i>%d 题</i></a>' % (x['id'], x['n'], html.escape(x['nav'], quote=False), len(x['arts'])) for x in p['secs'])
        cards.append('<div class="part"><h5><b>%s</b>%s</h5><p>%s</p>%s</div>' % (p['letter'], html.escape(p['name'], quote=False), html.escape(p['desc'], quote=False), rows))
    if '<!--parts-->' in s:
        s = re.sub(r'<!--parts-->.*?<!--/parts-->', lambda _: '<!--parts-->\n' + '\n'.join(cards) + '\n<!--/parts-->', s, count=1, flags=re.S)

    # ---- 5. totals
    counts = {'q': len(num), 'ch': len(secs), 'part': len(parts),
              'fig': len(re.findall(r'<figure\b[^>]*>\s*<div class="fig">', s)),
              'new': sum(1 for sec in secs for _, a, _ in sec['arts'] if 'data-new' in a)}
    s = re.sub(r'(<b data-count="(\w+)">)[^<]*(</b>)',
               lambda m: m.group(1) + str(counts[m.group(2)]) + m.group(3) if m.group(2) in counts else m.group(0), s)

    # ---- 6. checks
    ids = re.findall(r'\sid="([^"]+)"', s)
    seen = set()
    for i in ids:
        if i in seen:
            errors.append('id used twice on the page: ' + i)
        seen.add(i)
    for target in set(re.findall(r'href="#([^"]+)"', s)):
        if target not in seen:
            errors.append('link to an id that is not on the page: #' + target)

    if errors:
        sys.exit('renumber: nothing written.\n  ' + '\n  '.join(sorted(set(errors))))
    open(PATH, 'w', encoding='utf-8').write(s)
    print('renumbered %s: %d parts, %d chapters, %d questions (%d new), %d figures'
          % (os.path.relpath(PATH), counts['part'], counts['ch'], counts['q'], counts['new'], counts['fig']))


main()
