"""Run the SQL tutorial's queries on a real PostgreSQL and compare each printed result with what the server returns.
   python3 tools/verify_sql.py            (server: socket /tmp/pgd, port 5544, user postgres)
Loads the six tables printed in Part 1, then runs every read-only query that is followed by a "Result" table."""
import decimal, re, subprocess, sys, json
import os
TOP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'topics')
MD = open(os.path.join(TOP, 'src', 'sql', 'tutorial.md'), encoding='utf-8').read()
for _old, _new, *_ in json.load(open(os.path.join(TOP, 'zh', 'sql.json'), encoding='utf-8')).get('fix', []):   # check the corrected text
    MD = MD.replace(_old, _new)
PSQL = ['psql', '-h', '/tmp/pgd', '-p', '5544', '-U', 'postgres', '-X', '-q', '-v', 'ON_ERROR_STOP=1']


def psql(sql, db='tut', fmt=True):
    args = PSQL + ['-d', db] + (['-A', '-F', '\x1f', '-P', 'null=\x1eNULL', '-P', 'footer=off'] if fmt else [])
    r = subprocess.run(args, input=sql, capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def cell(c):
    c = c.strip()
    c = re.sub(r'^\*\*(.*)\*\*$', r'\1', c)
    c = re.sub(r'^`(.*)`$', r'\1', c)
    c = c.replace('\\|', '|')
    return c


def table(lines):
    rows = [[cell(c) for c in re.split(r'(?<!\\)\|', l.strip().strip('|'))] for l in lines]
    return rows[0], rows[2:]


def md_tables(text):
    """yield (start_line, header, rows) for every markdown table in text"""
    ls = text.split('\n'); i = 0
    while i < len(ls):
        if ls[i].startswith('|') and i + 1 < len(ls) and re.match(r'^\|[\s:|-]+\|\s*$', ls[i + 1]):
            j = i
            while j < len(ls) and ls[j].startswith('|'):
                j += 1
            yield i, table(ls[i:j]); i = j
        else:
            i += 1


# ---- 1. dataset from Part 1 ----
p1 = MD[MD.index('## Part 1 — The dataset'):MD.index('## Part 2 ')]
ddl = ['DROP SCHEMA public CASCADE; CREATE SCHEMA public;']
order = ['roles', 'sessions', 'turns', 'messages', 'tool_calls', 'memories']
tabs = {}
for m in re.finditer(r'^### Table: `(\w+)`\n(.*?)(?=^### )', p1, re.S | re.M):
    name = m.group(1)
    head, rows = next(md_tables(m.group(2)))[1]
    tabs[name] = (head, rows)
    cols = []
    for k, h in enumerate(head):
        vals = [r[k] for r in rows if r[k] not in ('NULL', '')]
        if all(re.fullmatch(r'-?\d+', v) for v in vals):
            t = 'bigint' if (h == 'id' or h.endswith('_id')) else 'integer'
        elif all(re.fullmatch(r'-?\d+\.\d+', v) for v in vals):
            t = 'numeric(12,6)'
        elif all(re.fullmatch(r'\d{4}-\d\d-\d\d( \d\d:\d\d)?', v) for v in vals):
            t = 'timestamptz'
        elif all(v in ('true', 'false') for v in vals):
            t = 'boolean'
        else:
            t = 'text'
        cols.append((h, t))
    ddl.append('CREATE TABLE %s (%s);' % (name, ', '.join('%s %s%s' % (c, t, ' PRIMARY KEY' if c == 'id' else '') for c, t in cols)))
    for r in rows:
        vs = []
        for (c, t), v in zip(cols, r):
            if v == 'NULL':
                vs.append('NULL')
            elif v == '*(empty)*':
                vs.append("''")
            else:
                vs.append("'" + v.replace("'", "''") + "'")
        ddl.append('INSERT INTO %s VALUES (%s);' % (name, ', '.join(vs)))
subprocess.run(PSQL + ['-d', 'postgres', '-c', 'DROP DATABASE IF EXISTS tut'], capture_output=True)
subprocess.run(PSQL + ['-d', 'postgres', '-c', "CREATE DATABASE tut"], capture_output=True)
rc, out, err = psql("SET timezone='UTC';\n" + '\n'.join(ddl), fmt=False)
if rc:
    sys.exit('dataset load failed: ' + err[:600])
print('dataset loaded:', ', '.join('%s %d' % (n, len(tabs[n][1])) for n in order if n in tabs))

# ---- 2. query + result pairs ----
ls = MD.split('\n'); i = 0; chap = ''; h3 = ''; pairs = []
while i < len(ls):
    l = ls[i]
    if l.startswith('## '):
        chap = l[3:]
    elif l.startswith('### '):
        h3 = l[4:]
    if l.startswith('```sql'):
        j = i + 1
        while not ls[j].startswith('```'):
            j += 1
        code = '\n'.join(ls[i + 1:j])
        # look ahead for a result table before the next code block / heading
        k = j + 1; res = None; note = ''
        while k < len(ls) and k < j + 14:
            if ls[k].startswith('```') or ls[k].startswith('#'):
                break
            if ls[k].startswith('|') and k + 1 < len(ls) and re.match(r'^\|[\s:|-]+\|\s*$', ls[k + 1]):
                e = k
                while e < len(ls) and ls[e].startswith('|'):
                    e += 1
                res = table(ls[k:e]); break
            if ls[k].strip():
                note += ls[k].strip() + ' '
            k += 1
        pairs.append({'line': i + 1, 'chap': chap, 'h3': h3, 'code': code, 'res': res, 'note': note})
        i = j
    i += 1


def norm(v):
    if v is None:
        return None
    v = v.strip()
    if v in ('t', 'true'):
        return 'true'
    if v in ('f', 'false'):
        return 'false'
    v = re.sub(r'^(\d{4}-\d\d-\d\d \d\d:\d\d)(:00)?(\+00)?$', r'\1', v)
    v = re.sub(r'^(\d{4}-\d\d-\d\d) 00:00$', r'\1', v)
    try:
        d = decimal.Decimal(v.replace(',', ''))
        return str(d.normalize() if d != 0 else decimal.Decimal(0))
    except Exception:
        return v


stats = {'pass': 0, 'mismatch': 0, 'error': 0, 'skipped_write': 0, 'no_result_table': 0}
report = []
for p in pairs:
    code = p['code'].strip()
    body = re.sub(r'--[^\n]*', '', code).strip()
    first = body.split(None, 1)[0].upper() if body else ''
    stmts = [s for s in re.split(r';\s*(?:\n|$)', body) if s.strip()]
    if p['res'] is None:
        stats['no_result_table'] += 1; continue
    if first not in ('SELECT', 'WITH', 'VALUES', 'TABLE') or len(stmts) != 1 or re.search(r'\b(INSERT|UPDATE|DELETE|CREATE|ALTER|DROP)\b', body):
        stats['skipped_write'] += 1; continue
    rc, out, err = psql("SET timezone='UTC'; BEGIN READ ONLY;\n" + stmts[0] + ';\nROLLBACK;')
    head, rows = p['res']
    if rc:
        stats['error'] += 1
        report.append({'kind': 'error', 'line': p['line'], 'chap': p['chap'], 'h3': p['h3'], 'msg': err.strip().split('\n')[0][:200], 'code': code[:300]})
        continue
    got = [l.split('\x1f') for l in out.rstrip('\n').split('\n')] if out.strip() else [[]]
    ghead, grows = got[0], [[None if c == '\x1eNULL' else c for c in r] for r in got[1:]]
    exp = [[None if c == 'NULL' else ('' if c == '*(empty)*' else c) for c in r] for r in rows]
    exp = [r for r in exp if not all((c or '') in ('…', '...', '') for c in r)]
    a = [[norm(c) for c in r] for r in grows]
    b = [[norm(c) for c in r] for r in exp]
    ordered = bool(re.search(r'\bORDER BY\b', body, re.I))
    same = (a == b) if ordered else (sorted(map(str, a)) == sorted(map(str, b)))
    hsame = [h.lower() for h in ghead] == [h.lower() for h in head]
    if same and hsame:
        stats['pass'] += 1
    else:
        stats['mismatch'] += 1
        report.append({'kind': 'mismatch', 'line': p['line'], 'chap': p['chap'], 'h3': p['h3'], 'code': code[:500],
                       'expected_head': head, 'got_head': ghead, 'expected': exp[:12], 'got': grows[:12], 'rows': [len(exp), len(grows)], 'headers_same': hsame, 'rows_same': same})
print(json.dumps(stats))
json.dump(report, open(os.path.join(TOP, 'review', 'sql_verify.json'), 'w'), ensure_ascii=False, indent=1)
for r in report:
    if r['kind'] == 'error':
        print('ERR  L%d %s | %s | %s' % (r['line'], r['chap'][:28], r['h3'][:40], r['msg'][:120]))
for r in report:
    if r['kind'] == 'mismatch':
        print('DIFF L%d %s | %s | rows exp/got %s headers_same=%s rows_same=%s' % (r['line'], r['chap'][:28], r['h3'][:40], r['rows'], r['headers_same'], r['rows_same']))

# ---- second pass (2026-12-22): every block that was not compared above is run inside a transaction that is rolled back,
#      to catch statements PostgreSQL rejects. Blocks that need columns or extensions the six Part 1 tables do not have
#      (jsonb content, embeddings, RLS policies …) are counted as "needs the full schema", not as errors.
ran = collections = None
import collections
kinds = collections.Counter(); problems = []
for p in pairs:
    code = p['code'].strip()
    body = re.sub(r'--[^\n]*', '', code).strip()
    first = body.split(None, 1)[0].upper() if body else ''
    stmts = [s for s in re.split(r';\s*(?:\n|$)', body) if s.strip()]
    compared = p['res'] is not None and first in ('SELECT', 'WITH', 'VALUES', 'TABLE') and len(stmts) == 1 and not re.search(r'\b(INSERT|UPDATE|DELETE|CREATE|ALTER|DROP)\b', body)
    if compared or not body:
        continue
    if re.search(r'\.\.\.|…|\$\d|<[a-z_ ]+>|:\w+\b(?<!::\w)', body) and not re.search(r'::', body) or re.search(r'\$\d|\.\.\.|…', body):
        kinds['has placeholders ($1, …): not runnable as written'] += 1; continue
    if re.search(r'\b(VACUUM|CREATE DATABASE|DROP DATABASE|CONCURRENTLY|REINDEX|pg_terminate|ALTER SYSTEM|COMMIT|BEGIN|ROLLBACK|SAVEPOINT)\b', body, re.I):
        kinds['transaction or maintenance command: not run'] += 1; continue
    rc, out, err = psql("SET timezone='UTC'; BEGIN;\n" + code + '\n;ROLLBACK;', fmt=False)
    if rc == 0:
        kinds['ran without error'] += 1; continue
    msg = err.strip().split('\n')[0]
    if re.search(r'does not exist|extension|type "vector"|not available', msg):
        kinds['needs the full schema or an extension'] += 1
    elif 'syntax error' in msg:
        kinds['syntax error'] += 1; problems.append((p['line'], p['chap'][:28], p['h3'][:40], msg[:120], code[:160].replace('\n', ' ⏎ ')))
    else:
        kinds['other error'] += 1; problems.append((p['line'], p['chap'][:28], p['h3'][:40], msg[:120], code[:160].replace('\n', ' ⏎ ')))
print('second pass:', dict(kinds))
for x in problems:
    print('  L%d %s | %s | %s\n     %s' % x)
