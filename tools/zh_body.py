#!/usr/bin/env python3
"""Write and check the Chinese text of lesson bodies (see tools/kbzh.py for the format).

  python3 tools/zh_body.py dump TOPIC [CHAPTER-ID ...]     # the English units of those chapters, numbered, to read
  python3 tools/zh_body.py todo TOPIC                      # chapters and how many units still have no Chinese
  python3 tools/zh_body.py import TOPIC FILE [FILE ...]    # add Chinese written against a dump
  python3 tools/zh_body.py shorts TOPIC                    # one-word table headers and labels ("Note", "Status"); give Chinese under
                                                           # a "#_short" heading in an import file, one "English = 中文" per line

Run tools/make_TOPIC.py first: dump and import read the unit list it leaves in topics/.cache/.
A FILE to import looks like this; the number is the unit's number in the dump of that chapter:

    #py-s20
    1| Python 的异步模型和 JavaScript 是同一个思路：……`asyncio.run(main())` 启动事件循环……
    2| ……

Markup inside a line: `code`, **bold**, *emphasis*, [link text](n) = the n-th link of the English unit.
Import refuses a number that does not exist and a link the English unit does not have, and lists units whose inline
code or numbers differ from the English (a likely slip: read them, they are not always wrong).
Rules for the Chinese itself are in README.md ("Both languages, each written naturally").
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kbzh

cmd, topic = sys.argv[1], sys.argv[2]
cache = json.load(open(os.path.join(kbzh.CACHE, topic + '.units.json'), encoding='utf-8'))
path = os.path.join(kbzh.BODY, topic + '.json')
store = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
have = {}
for sid, sec in store.items():
    if not sid.startswith('_'):
        have.update(sec)

if cmd == 'todo':
    for sid, rows in cache.items():
        n = sum(1 for r in rows if r['key'] in have)
        print('%-14s %3d / %3d  %s' % (sid, n, len(rows), '' if n == len(rows) else ('words to do: %d' % sum(len(r['md'].split()) for r in rows if r['key'] not in have))))
elif cmd == 'shorts':                           # one-word table headers and labels: English, count, Chinese if any
    seen = json.load(open(os.path.join(kbzh.CACHE, topic + '.short.json'), encoding='utf-8'))
    sh = store.get('_short', {})
    for k, n in sorted(seen.items(), key=lambda x: -x[1]):
        print('%s = %s%s' % (k, sh.get(k, ''), '' if n == 1 else '    (%d)' % n))
elif cmd == 'dump':
    for sid in sys.argv[3:] or list(cache):
        rows = cache[sid]
        print('#%s  (%d units)' % (sid, len(rows)))
        for r in rows:
            for c in r['ctx']:
                print('   ~ ' + c)
            print('%d|%s %s' % (r['n'], '' if r['tag'] == 'p' else r['tag'] + ':', r['md']))
elif cmd == 'import':
    warn = 0
    for f in sys.argv[3:]:
        sid = None
        for ln in open(f, encoding='utf-8').read().split('\n'):
            if not ln.strip():
                continue
            if ln.startswith('#'):
                sid = ln[1:].split()[0]
                if sid == '_short':
                    continue
                if sid not in cache:
                    sys.exit('%s: unknown chapter %s' % (f, sid))
                continue
            if sid == '_short':                 # "English = 中文" lines
                en, _, zh = ln.partition(' = ')
                if zh.strip():
                    store.setdefault('_short', {})[en.strip()] = zh.strip()
                continue
            m = re.match(r'(\d+)\|\s?(.*)$', ln)
            if not m or sid is None:
                sys.exit('%s: cannot read line: %s' % (f, ln[:80]))
            n, zh = int(m.group(1)), m.group(2).strip()
            rows = cache[sid]
            if not 1 <= n <= len(rows):
                sys.exit('%s: %s has no unit %d' % (f, sid, n))
            r = rows[n - 1]
            links = [''] * len(re.findall(r'\]\(\d+\)', r['md']))
            try:
                kbzh.to_html(zh, links)
            except ValueError as e:
                sys.exit('%s %s unit %d: %s' % (f, sid, n, e))
            if len(re.findall(r'\]\(\d+\)', zh)) != len(links):
                print('  links differ  %s %d: en %d, zh %d' % (sid, n, len(links), len(re.findall(r'\]\(\d+\)', zh)))); warn += 1
            ce = set(re.findall(r'``.+?``|`[^`]+`', r['md'])); cz = set(re.findall(r'``.+?``|`[^`]+`', zh))
            if cz - ce:
                print('  code only in zh  %s %d: %s' % (sid, n, ' '.join(sorted(cz - ce))[:160])); warn += 1
            strip = lambda t: re.sub(r'``.+?``|`[^`]+`|\]\(\d+\)', ' ', t)
            ne = set(re.findall(r'\d[\d,.]*\d|\d', strip(r['md']))); nz = set(re.findall(r'\d[\d,.]*\d|\d', strip(zh)))
            if ne - nz:
                print('  number missing in zh  %s %d: %s' % (sid, n, ' '.join(sorted(ne - nz))[:120])); warn += 1
            store.setdefault(sid, {})[r['key']] = zh
    # keep the file in document order
    order = {}
    for sid, rows in cache.items():
        sec = store.get(sid, {})
        keep = {r['key']: sec[r['key']] for r in rows if r['key'] in sec}
        if keep:
            order[sid] = keep
    if store.get('_short'):
        order['_short'] = store['_short']
    for sid, sec in store.items():            # Chinese whose English is gone or changed: kept apart, never shown
        if sid == '_short':
            continue
        old = {k: v for k, v in sec.items() if k not in order.get(sid, {})}
        if old:
            order.setdefault('_unmatched', {}).update(old)
    os.makedirs(kbzh.BODY, exist_ok=True)
    json.dump(order, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('%s: %d units have Chinese (%d warnings to read)' % (topic, sum(len(v) for k, v in order.items() if not k.startswith('_')), warn))
else:
    sys.exit(__doc__)
