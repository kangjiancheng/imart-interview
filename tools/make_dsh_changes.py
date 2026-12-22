"""First chapter of the DeepSeek Harness topic: what changed in the repository after edition 6 -> zh/dsh_changes.html
Reads dsh_guides.json (the repository's own upgrade guides: version, slug, English/Chinese title) and dsh_gone.txt."""
import html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kblib
W = kblib.W
G = json.load(open(os.path.join(W, 'dsh_guides.json'), encoding='utf-8'))
ALIGN = json.load(open(os.path.join(W, 'dsh_align.json'), encoding='utf-8'))
GONE = {}
for c in ALIGN['chapters'].values():
    for old, new in c['files']: GONE[old] = new
TAG = 'dsh-v0.3.0-rc.4'
BASE = 'https://github.com/deepseek-ai/deepseek-harness/blob/%s/docs/upgrade-guide' % TAG
b = lambda zh, en: '<span class="zh">%s</span><span class="en">%s</span>' % (zh, en)
code = lambda t: re.sub(r'`([^`]+)`', r'<code>\1</code>', html.escape(t, quote=False))
def h3(i, zh, en):
    return '<h3 id="dsh-changes-%s" class="kb-h3"><span class="kb-tt">%s</span></h3>' % (i, b(zh, en))
def ul(rows):
    return '<ul>%s</ul>' % ''.join('<li>%s</li>' % b(z, e) for z, e in rows)

same = [
 ('压缩触发点', 'Compaction trigger', '<code>min(0.8 × W, W − R − 65,536)</code> = 678,464', 'packages/compaction/compaction-basic/src/config.ts'),
 ('DeepSeek 默认窗口与输出上限', 'DeepSeek default window and output cap', '1,000,000 / 256,000', 'packages/llm/llm-deepseek/src/defaults.ts'),
 ('工具结果裁剪', 'Tool-result pruning', '8,192 → 4,096 + 1,024', 'packages/compaction, packages/spill'),
 ('每步最多重试次数', 'Retries per step', '5', 'packages/llm/llm/src/retry-policy.ts'),
 ('一轮的日志事件', 'Log events of a turn', '<code>turn/start</code> <code>request/header</code> <code>assistant/message</code> <code>tool/call</code> <code>tool/result</code> <code>step/end</code> <code>turn/end</code>', 'packages/session, packages/core'),
 ('两个收件箱队列', 'The two inbox queues', '<code>next-turn</code>, <code>next-step</code>', 'packages/core'),
 ('并发工具调用上限', 'Parallel tool calls', '10（<code>maxParallelToolCalls</code>）', 'packages/core/tools/src/batch.ts'),
 ('步数上限', 'Step limit', '没有 / none', 'packages/core/agent-loop'),
]
o = ['<section class="kb-ch" id="dsh-changes" data-part="0|版本对齐" data-part-en="0|Staying current">'
     '<span class="kb-pt">%s</span><div class="kb-chhead"><h2 class="kb-h2"><span class="kb-no">0</span><span class="kb-tt">%s</span></h2><button type="button" class="kb-done"></button></div>'
     % (b('版本对齐 · 先读这一章', 'Staying current · read this first'), b('从 0.2.1-alpha.4 到 0.3.0-rc.4：哪些没变，哪些变了', 'From 0.2.1-alpha.4 to 0.3.0-rc.4: what held, what changed'))]
o.append('<p>%s</p>' % b('手册第 6 版对照的是 2026-10-15 的 <code>dsh-v0.2.1-alpha.4</code>。这一章把它和 2026-12-17 的仓库（master，刚过 <code>%s</code>）对齐。结论：<b>核心机制（循环、日志、压缩、重试）没变；工具执行、会话存储、子 agent、桌面端和插件接口变了很多。</b>' % TAG,
   'Edition 6 of the manual was checked against <code>dsh-v0.2.1-alpha.4</code> (2026-10-15). This chapter lines it up with the repository of 2026-12-17 (master, just after <code>%s</code>). In short: <b>the core mechanisms (loop, log, compaction, retries) held; tool execution, session storage, subagents, the desktop app and the plugin APIs changed a lot.</b>' % TAG))
o.append(h3('same', '没变的：在最新源码里逐个核对过', 'What held: checked one by one in the latest source'))
o.append('<div class="tblw"><table><thead><tr><th>%s</th><th>%s</th><th>%s</th></tr></thead><tbody>%s</tbody></table></div>' % (
   b('机制', 'Mechanism'), b('值', 'Value'), b('在哪里', 'Where'), ''.join('<tr><td>%s</td><td>%s</td><td><code>%s</code></td></tr>' % (b(z, e), v, p) for z, e, v, p in same)))
o.append(h3('ten', '最值得记住的十个变化', 'The ten changes worth remembering'))
o.append(ul([
 ('<b>Node.js 要求提高</b>：24.x 需要 24.22.3 以上，或用 26.13.1 以上；Node 22 不再支持。', '<b>Newer Node.js</b>: 24.22.3 or later on 24.x, or 26.13.1 or later. Node 22 is out.'),
 ('<b>工具执行变成插件</b>：执行模式由 executor 插件决定，<code>ctx.tools</code> 把调用路由到根工具注册表。', '<b>Tool execution became a plugin</b>: executor plugins own the mode, and <code>ctx.tools</code> routes calls to root tool registries.'),
 ('<b>改文件前不再强制先读</b>：<code>fs-observation-policy</code> 默认关闭；<code>apply_patch</code> 默认提供。', '<b>No forced read before an edit</b>: <code>fs-observation-policy</code> is off by default, and <code>apply_patch</code> is offered by default.'),
 ('<b>只剩 TypeScript PTC</b>：Python 版移除；Node 版默认是常驻内存的 scoped REPL。', '<b>PTC is TypeScript only</b>: the Python version is gone, and the Node one defaults to a persistent, scoped REPL.'),
 ('<b>子 agent 按名字寻址</b>，Agent Teams 用同一套标准工具；<code>interrupt_agent</code> 默认关闭。', '<b>Subagents are addressed by name</b>, Agent Teams uses the same standard tools, and <code>interrupt_agent</code> is off by default.'),
 ('<b>会话数据有了自己的包</b>：创建、恢复、读取、分叉都走 <code>ctx.sessionData</code>；<code>session/page</code> 换成 <code>session/events</code>。', '<b>Session data has its own package</b>: create, resume, read and fork through <code>ctx.sessionData</code>; <code>session/page</code> gave way to <code>session/events</code>.'),
 ('<b>workflow 和 Ralph 工具移除</b>。', '<b>The workflow and Ralph tools were removed.</b>'),
 ('<b>错误码更细</b>：<code>INVALID_TOOL_ARGUMENTS</code> 和 <code>CONTENT_REFUSED</code> 从 <code>MALFORMED_RESPONSE</code> 里拆了出来。', '<b>Finer error codes</b>: <code>INVALID_TOOL_ARGUMENTS</code> and <code>CONTENT_REFUSED</code> split off from <code>MALFORMED_RESPONSE</code>.'),
 ('<b>Web 路由默认要认证</b>；同时 HTTP 抓取不再拒绝内网地址，要自己在部署层防 SSRF。', '<b>Web routes require authentication by default</b>; at the same time HTTP fetch no longer refuses private addresses, so SSRF protection is up to your deployment.'),
 ('<b>桌面端</b>：客户端升到 React 19，更新分三个通道，Computer use 在 macOS 和 Windows 默认加载。', '<b>Desktop</b>: the client is on React 19, updates come in three channels, and computer use loads by default on macOS and Windows.'),
]))
o.append(h3('scope', '这次对齐做了什么，没做什么', 'What this check covers, and what it does not'))
o.append(ul([
 ('做了：用脚本检查手册引用的 903 个源码路径和 816 个名字（<code>tools/dsh_align.py</code>，以后每次升级重跑一遍即可）；核对上表的默认值；每条变化说明都对照了升级指南全文；读完 248 篇升级指南的标题和摘要，把影响正文的写进对应章节的变化框。', 'Done: a script checked the 903 source paths and 816 names the manual cites (<code>tools/dsh_align.py</code>; rerun it at each upgrade); the defaults in the table above were checked; every change note was checked against the full text of its upgrade guide; read the title and summary of all 248 upgrade guides and added those that affect the text to a box in the matching chapter.'),
 ('没做：没有逐句重新核对 34 章，没有重跑手册里的实验，也没有通读每篇升级指南全文。正文与变化框冲突时，以变化框为准；要写代码时，以升级指南和源码为准。', 'Not done: the 34 chapters were not re-verified sentence by sentence, the labs were not run again, and the upgrade guides were not all read in full. Where the text and a change box disagree, trust the box; before you write code, trust the guide and the source.'),
]))
o.append('<details><summary>%s</summary><ul>%s</ul></details>' % (b('手册引用、但最新仓库里已不在原路径的 %d 个文件或目录（→ 后面是新位置）' % len(GONE), 'The %d cited files and folders that are no longer at their path (→ shows the new place)' % len(GONE)), ''.join('<li><code>%s</code>%s</li>' % (html.escape(k), (' → <code>%s</code>' % html.escape(v)) if v else '') for k, v in sorted(GONE.items()))))
o.append(h3('all', '全部 %d 篇升级指南，按版本' % len(G), 'All %d upgrade guides, by version' % len(G)))
o.append('<p>%s</p>' % b('标题来自仓库自带的中英文升级指南（MIT 许可，© 2026 DeepSeek），点开看原文。', 'Titles come from the repository\'s own upgrade guides (MIT License, © 2026 DeepSeek). Each links to the original.'))
vs = []
for g in G:
    if g['v'] not in vs: vs.append(g['v'])
def key(v):
    m = re.match(r'v(\d+)\.(\d+)\.(\d+)-(\w+)\.(\d+)', v); return (int(m[1]), int(m[2]), int(m[3]), m[4], int(m[5]))
for v in sorted(vs, key=key, reverse=True):
    gs = [g for g in G if g['v'] == v]
    li = ''.join('<li><a class="zh" href="%s/%s/%s/guide.zh.md">%s</a><a class="en" href="%s/%s/%s/guide.md">%s</a></li>' % (
        BASE, v, g['slug'], code(g['zh'] or g['en']), BASE, v, g['slug'], code(g['en'])) for g in gs)
    o.append('<details><summary><code>%s</code> · %d</summary><ul>%s</ul></details>' % (v[1:], len(gs), li))
o.append('</section>')
open(os.path.join(W, 'zh', 'dsh_changes.html'), 'w', encoding='utf-8').write('\n'.join(o))
print('dsh_changes.html: %d guides in %d versions, %d moved files' % (len(G), len(vs), len(GONE)))
