"""Write the shared frame (top bar, frame styles, frame scripts) into every page of the library.
   python3 tools/frame.py DIR          # DIR holds index.html (interview) and the topic pages listed in frame/topics.json
The interview page gets the markers on first run; topic pages are built with them (tools/make_*.py)."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kblib
D = sys.argv[1]
for t in kblib.topics():
    p = os.path.join(D, t['file'])
    if not os.path.exists(p):
        print('missing', t['file']); continue
    s = open(p, encoding='utf-8').read()
    kind = 'interview' if t['id'] == 'interview' else 'doc'
    if '<!--kb:top-->' not in s:
        if kind != 'interview':
            sys.exit(t['file'] + ': no frame markers')
        if s.count('<body>') != 1 or s.count('</head>') != 1 or s.count('</body>') != 1:
            sys.exit('index.html: cannot place the frame markers')
        s = s.replace('</head>', '<!--kb:head-->\n<!--/kb:head-->\n</head>')
        s = s.replace('<body>', '<body>\n<!--kb:top-->\n<!--/kb:top-->')
        s = s.replace('</body>', '<!--kb:js-->\n<!--/kb:js-->\n</body>')
    s = kblib.put(s, 'head', kblib.frame_head(kind))
    s = kblib.put(s, 'top', kblib.topbar(t['id']))
    s = kblib.put(s, 'js', kblib.frame_js(kind))
    open(p, 'w', encoding='utf-8').write(s)
    print('framed', t['file'], len(s.encode()) // 1024, 'KB')
