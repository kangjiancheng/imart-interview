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
- **The page is bilingual (since 2026-12-21).** `html[data-lang=zh|en]` picks the language (the 中文 / EN switch; kept in
  localStorage `qa-lang`). Every title, intro and answer exists twice: `<span class="zh">…</span><span class="en">…</span>`
  for short text, `<div class="ans">` (Chinese) + `<div class="ans-en" lang="en">` (English) for answers. The script
  refuses to write if a question has no English answer or a chart has no English copy.
- **The English answer is written, not translated.** Interview pattern: `Short answer` (`l-k`) → 3–5 bullets →
  `From my project` (`l-p`) → `Follow-ups` / `Watch out` / `Be honest` (`l-f`) → DeepSeek note (`.dsh`, `l-d`).
  STAR for behavioural questions; clarify → design → trade-offs for system design. About half the Chinese length,
  short sentences that can be said aloud. When a Chinese answer changes, change the English one in the same edit.
- **The first block of every answer has `class="k1"`** in both languages: it is the short answer that Quick review
  (速览) shows alone. Keep it to one or two sentences that answer the title.
- **A chapter** is `<section class="sec" id="s-…" data-nav="中文目录名" data-nav-en="English nav title"
  data-part="C|Agent 核心原理" data-part-en="C|Agent fundamentals">` with
  `<h2><span class="no"></span><span class="zh">…</span><span class="en">…</span></h2>` and a bilingual `<p class="intro">`.
  Sections that share a `data-part` form one part (A–G); the first also carries `data-part-desc` and `data-part-desc-en`.
- **A question** is `<article class="qa" id="…" data-lv="1|2|3"><h3><span class="qn"></span><span class="tt"><span class="zh">中文题目</span><span class="en">English title</span></span></h3><div class="ans">…</div><div class="ans-en" lang="en">…</div></article>`.
  `data-lv`: 1 必背 / Must-know, 2 常考 / Common, 3 拓展 / Extra. Add `data-new="YYYY-MM"` to a new question; when a
  later round adds questions, remove `data-new` from the older ones. Keep 必背 at about a third of the bank.
  The row of buttons under a title (中文 / EN peek, ▶ Listen, Full answer) is added by the page's script.
- **Cross references** are `<a class="ref" href="#question-id"></a>` or `<a class="ref" href="#s-chapter"></a>` with
  empty text; the script fills in `6.3`, `第 6 章`, or `Chapter 6` inside an English answer. Ids never change when a question moves.
- **Answer blocks:** `<p><span class="lbl l-k">一句话</span>…</p>`, lists, `<div class="tw"><table class="cmp">`, and the
  labels `l-p` 结合项目, `l-f` 可能追问 / 注意 / 诚实表达. A DeepSeek note is
  `<div class="dsh"><p><span class="lbl l-d">DeepSeek Harness</span>…</p></div>` (or `DeepSeek` for the model and API);
  put it last in the answer and point it at the matching question in chapter `s-dsh`.
- **Project facts** (Soulog, earlier jobs, numbers) come only from Jace: reuse what the page already states, never
  invent a detail. General knowledge that depends on a version (models, MCP, frameworks) says when it was checked.
- **Charts** follow Jace's chart-style skill (hand-drawn SVG on the 1000-wide grid, in a `<figure id="fig-…">`); run its
  `check_svg.py` and look at a render before publishing. Each chart has an English copy `<figure id="fig-…-en">` inside
  the English answer: same geometry, every label, the `aria-label` and the caption rewritten in English, and every id
  inside it suffixed `-en`. Change both when a chart changes. Code samples go in `<pre><code>` with `<`, `>`, `&`
  escaped; the English answer carries its own copy with English comments.
- **Sources for the DeepSeek chapter:** the DeepSeek API docs and Jace's artifact "DeepSeek Harness Field Manual".

Layout in Dec 2026: 7 parts, 19 chapters, 225 questions, 31 charts, all in Chinese and English.
A 开场与定位 / Getting started (1–2) · B 我的项目 / My projects (3–4) · C Agent 核心原理 / Agent fundamentals (5–11) ·
D DeepSeek 专题 / DeepSeek deep dive (12) · E 全栈工程 / Full-stack engineering (13–15) ·
F 设计、代码与工程方法 / Design, coding and engineering (16–18) · G 行为面与收尾 / Behavioral and wrap-up (19).
