#!/usr/bin/env python3
"""Line the DeepSeek Harness manual up with a checkout of its repository.

  python3 tools/dsh_align.py REPO_DIR [OLD_TAG]        # REPO_DIR = full checkout of deepseek-ai/deepseek-harness at the tag to compare with
  -> topics/dsh_align.json   (read by tools/make_dsh.py: the "files that moved" list in each chapter, and the totals)

What it checks, per chapter of topics/src/dsh/index.html, using only the text inside <code>…</code> outside <pre>:
  * every repository path the chapter cites: is it still at that path? If not, is there exactly one file of the
    same name elsewhere (then that is given as the new place)?
  * every camelCase / CONSTANT_CASE / snake_case name: does the name still occur anywhere in the repository?
    Names that are the manual's own examples, and names it lists as "not used", are in EXAMPLES / NEGATIVE below.
It cannot tell whether a sentence is still true: a file that still exists can have changed. Say so when you report it.
"""
import collections, html, json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = sys.argv[1]
OLD_TAG = sys.argv[2] if len(sys.argv) > 2 else 'dsh-v0.2.1-alpha.4'
EXT = ('.ts', '.tsx', '.js', '.mjs', '.cjs', '.json', '.yml', '.yaml', '.md', '.py', '.sh', '.rs', '.swift', '.css', '.html', '.toml', '.txt',
       '.c', '.cc', '.h', '.mm', '.m', '.kt', '.cs', '.go', '.sql')
# the manual's own example names (its labs and recipes), and names of other tools
EXAMPLES = set('turn-counter turnCounter house-rules dsh-house-rules release-notes deploy_preview turn-badge wrong-key lapsang-7f3a build_report '
               'DATABASE_URL SSH_AUTH_SOCK SyncHook AsyncParallelHook AsyncSeriesBailHook SyncBailHook mcp__reference_memory__search_nodes '
               'delete_entities EXPLICIT_TOKEN BACKEND_WARMING'.split())
# names the manual says the code does NOT use; still absent = the sentence still holds
NEGATIVE = set('stepLimit safeStorage crashReporter setLoginItemSettings globalShortcut'.split())

T = re.compile(rb'[A-Za-z_$][A-Za-z0-9_$]{2,}')
tok, paths = set(), set()
for d, ds, fs in os.walk(REPO):
    if '.git' in ds: ds.remove('.git')
    for f in fs:
        p = os.path.join(d, f); paths.add(os.path.relpath(p, REPO))
        if '.' in f and not f.endswith(EXT): continue
        try: b = open(p, 'rb').read()
        except OSError: continue
        if len(b) <= 3_000_000: tok.update(T.findall(b))
tok = {t.decode('utf-8', 'ignore') for t in tok}
suffix = set()          # the manual often writes a family once (FS_*, DSH_DESKTOP_*) and then only the endings
for t in tok:
    if t.isupper() and '_' in t:
        parts = t.lstrip('$').split('_')
        for i in range(1, len(parts)): suffix.add('_'.join(parts[i:]))
P = sorted(paths); byname = collections.defaultdict(list); dirs = set()
for p in P:
    byname[p.rsplit('/', 1)[-1]].append(p)
    parts = p.split('/')
    for i in range(1, len(parts)): dirs.add('/'.join(parts[:i]))
git = lambda *a: subprocess.run(['git', '-C', REPO, *a], capture_output=True, text=True).stdout
OLD = set(git('ls-tree', '-r', '--name-only', OLD_TAG).split('\n')) - {''}
head = git('describe', '--tags', '--always').strip()

s = open(os.path.join(ROOT, 'topics', 'src', 'dsh', 'index.html'), encoding='utf-8').read()
main = s[s.index('<main>'):s.index('</main>')]
out = {'old_tag': OLD_TAG, 'new_tag': head, 'old_files': len(OLD), 'new_files': len(paths), 'chapters': {}}
allfiles, goneall, allid, goneid, negative_ok = set(), {}, set(), set(), []
for sid, body in re.findall(r'<section class="ch" id="([^"]+)">(.*?)</section>', main, re.S):
    flat = re.sub(r'<pre.*?</pre>', '', re.sub(r'<svg.*?</svg>', '', body, flags=re.S), flags=re.S)
    files, idents = collections.OrderedDict(), []
    for m in re.finditer(r'<code[^>]*>(.*?)</code>', flat, re.S):
        c = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip().strip('`\'"').rstrip('.,;')
        c = re.sub(r':[\d,\-–]+$', '', re.sub(r'\(.*\)$', '', c))
        if not c or len(c) > 100 or c in EXAMPLES: continue
        if re.search(r'^(packages|docs|apps|scripts|\.agents)/', c) or (re.search(r'/src/|/tests/', c) and re.search(r'\.\w+$', c)):
            if re.search(r'[*<>{}…$~ ]|/lib/|/dist/|\.desktop-build', c): continue
            cc = c.rstrip('/')
            hit = [p for p in P if p == cc or p.endswith('/' + cc)] or ([cc] if cc in dirs or any(d.endswith('/' + cc) for d in dirs) else [])
            old = [p for p in OLD if p == cc or p.endswith('/' + cc)]
            key = old[0] if len(old) == 1 else cc
            allfiles.add(key)
            if not hit:
                new = byname.get(cc.rsplit('/', 1)[-1], [])
                files[key] = new[0] if len(new) == 1 else ''
        elif re.fullmatch(r'[A-Za-z_$][A-Za-z0-9_$]{4,}', c) and (re.search(r'[a-z][A-Z]', c) or (c.isupper() and '_' in c) or re.fullmatch(r'[a-z]+(_[a-z]+)+', c)):
            allid.add(c)
            if c in NEGATIVE:
                if c not in tok and c not in negative_ok: negative_ok.append(c)
            elif c not in tok and c.lstrip('$') not in tok and not (c.isupper() and c in suffix) and c not in idents: idents.append(c)
    goneall.update(files); goneid.update(idents)
    out['chapters'][sid] = {'files': [[k, v] for k, v in files.items()], 'names': idents}
out.update(files_cited=len(allfiles), files_gone=len(goneall), files_rehomed=sum(1 for v in goneall.values() if v),
           names_cited=len(allid), names_gone=sorted(goneid), negative_still_absent=negative_ok)
json.dump(out, open(os.path.join(ROOT, 'topics', 'dsh_align.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print({k: v for k, v in out.items() if k != 'chapters'})
