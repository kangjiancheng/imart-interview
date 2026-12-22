"""Merge zh/parts/<topic>_*.py (each defines D = {...}) into zh/<topic>.json (the parts are the only source).  python3 tools/zh_merge.py python|sql|dsh"""
import glob, json, os, sys
W = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'topics')
t = sys.argv[1]
p = os.path.join(W, 'zh', t + '.json')
out = {'fix': []}
for f in sorted(glob.glob(os.path.join(W, 'zh', 'parts', t + '_*.py'))):
    ns = {}
    exec(open(f, encoding='utf-8').read(), ns)
    for k, v in ns['D'].items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k].update(v)
        elif isinstance(v, list) and isinstance(out.get(k), list):
            out[k] += v
        else:
            out[k] = v
json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(t, {k: (len(v) if hasattr(v, '__len__') else v) for k, v in out.items()})
