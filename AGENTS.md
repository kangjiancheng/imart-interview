# AI Agent 面试题库 · offline app

Open <https://kangjiancheng.github.io/imart-interview/> in Safari → Share → **Add to Home Screen**.
After the first open it works with no connection; when online it picks up a new version on the next open.

Built from the claude.ai artifact "AI Agent 面试题库" (`c9323029-3939-4faf-9c5b-b5d0f5494cb3`).

## Updating (for Jace and for Claude sessions)
Every change to the artifact goes here too, in the same turn:
1. Replace `source/index.html` with the artifact's current `index.html` (unchanged).
2. `python3 tools/build.py` (local fonts, home-screen app, offline service worker; see the script's notes).
3. Commit and push `main`. GitHub Pages publishes it in a few minutes.

Files: `index.html`, `sw.js`, `manifest.webmanifest`, `icon-*.png` are built — don't edit them by hand.
`fonts/` holds IBM Plex Mono (SIL Open Font License 1.1, from @fontsource/ibm-plex-mono).

## Adding, moving or deleting questions (since the Dec 2026 restructure)
`source/index.html` is the only source: one file, no fragments and no generator. Edit it, then run
`python3 tools/renumber.py`, then `python3 tools/build.py`, and publish the same `source/index.html` to the artifact.

- **Never type a number.** `tools/renumber.py` writes the chapter and question numbers, the whole sidebar
  (`<nav id="nav">`), the parts overview (between `<!--parts-->` and `<!--/parts-->`), the text of every
  cross reference and the totals (`<b data-count="q|new|fig|ch|part">`). Its header comment lists all of it.
  It writes nothing and names the problem if an id is used twice or a link points at a missing id.
- **A chapter** is `<section class="sec" id="s-…" data-nav="sidebar title" data-part="C|Agent 核心原理">` with
  `<h2><span class="no"></span>Title</h2>` and a `<p class="intro">`. Sections that share a `data-part` form one part
  (A–G); the first section of a part also carries `data-part-desc`.
- **A question** is `<article class="qa" id="…" data-lv="1|2|3"><h3><span class="qn"></span><span>Title</span></h3><div class="ans">…</div></article>`.
  `data-lv`: 1 必背, 2 常考, 3 拓展 (sidebar filter and the tag after the title). Add `data-new="YYYY-MM"` to a new
  question; when a later round adds questions, remove `data-new` from the older ones so 新增 means the latest round.
  Keep 必背 at about a third of the bank.
- **Cross references** are `<a class="ref" href="#question-id"></a>` or `<a class="ref" href="#s-chapter"></a>` with
  empty text; the script fills in `6.3` or `第 6 章`. Ids never change when a question moves.
- **Answer blocks:** `<p><span class="lbl l-k">一句话</span>…</p>`, lists, `<div class="tw"><table class="cmp">`, and the
  labels `l-p` 结合项目, `l-f` 可能追问 / 注意 / 诚实表达. A DeepSeek note is
  `<div class="dsh"><p><span class="lbl l-d">DeepSeek Harness</span>…</p></div>` (or `DeepSeek` for the model and API);
  put it last in the answer and point it at the matching question in chapter `s-dsh`.
- **Project facts** (Soulog, earlier jobs, numbers) come only from Jace: reuse what the page already states, never
  invent a detail. General knowledge that depends on a version (models, MCP, frameworks) says when it was checked.
- **Charts** follow Jace's chart-style skill (hand-drawn SVG on the 1000-wide grid, in a `<figure id="fig-…">`); run its
  `check_svg.py` and look at a render before publishing. Code samples go in `<pre><code>` with `<`, `>`, `&` escaped.
- **Sources for the DeepSeek chapter:** the DeepSeek API docs and Jace's artifact "DeepSeek Harness Field Manual".

Layout in Dec 2026: 7 parts, 19 chapters, 223 questions, 31 charts. A 开场与定位 (1–2) · B 我的项目 (3–4) ·
C Agent 核心原理 (5–11) · D DeepSeek 专题 (12) · E 全栈工程 (13–15) · F 设计、代码与工程方法 (16–18) · G 行为面与收尾 (19).
