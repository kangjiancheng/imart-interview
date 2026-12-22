# iMart Library · Jace's interview and engineering knowledge library

Read it: <https://kangjiancheng.github.io/imart-interview/>. In Safari: Share → **Add to Home Screen**; after the first
open it works with no connection.

| Topic | Page | What is inside | Chinese / English |
|---|---|---|---|
| Interview · 面试题库 | `index.html` | 7 parts, 19 chapters, 225 questions, 31 charts | complete in both |
| Python | `python.html` | 10 parts, 36 chapters: the language, asyncio, typing, LLM APIs, agent patterns, serving | complete in both (965 text blocks); chart labels are English |
| SQL | `sql.html` | 29 chapters: SQL from zero, PostgreSQL, pgvector, tables for agents, operations | complete in both (1,215 text blocks); SQL and result tables are not translated |
| DeepSeek Harness | `dsh.html` | 35 chapters: how the harness works; chapter 0 and a box in each chapter say what changed in the repository since the manual was written | Chinese chapter titles, section titles, key points, change notes and the whole body (10,259 text blocks); figures and code stay English, and glossary term names, package names, paths and error codes are left as they are. `python3 tools/zh_body.py todo dsh` lists any block a later edit leaves without Chinese. Source file lists at the end of each chapter are paths and are not translated |

Every page has the same frame: **top bar = topics**, **left sidebar = parts → chapters → lessons**, search,
"mark done" progress, 中文 / EN switch (remembered across pages). Where a lesson has Chinese text, the sidebar also offers
"中英对照": the Chinese of each paragraph under its English.

## Folders
- `source/` the pages of the claude.ai artifact `c9323029-3939-4faf-9c5b-b5d0f5494cb3`, exactly as uploaded there.
- `topics/` what the Python, SQL and DeepSeek Harness pages are built from: `src/` (English originals), `zh/parts/*.py`
  (Chinese titles, key points and the corrections), `zh/body/TOPIC.json` (Chinese lesson text, one entry per paragraph),
  `review/REVIEW.md` (what was checked, how, and every correction), `dsh_align.json` (the manual checked against its repo).
- `frame/` the shared look: `topics.json` (the top bar), `kb.css`, `kb-doc.css`, `kb-doc.js`, and the chart kit.
- `tools/` the scripts below. `fonts/` IBM Plex Mono (SIL Open Font License 1.1, from @fontsource/ibm-plex-mono).
- At the root: built files (`*.html`, `sw.js`, `manifest.webmanifest`, `icon-*.png`). Never edit them by hand.

## Updating (for Jace and for Claude sessions)
Every change to the artifact goes here too, in the same turn, and the other way round:
1. Edit. Interview: `source/index.html`, then `python3 tools/renumber.py`. Other topics: `topics/…`, then
   `python3 tools/zh_merge.py TOPIC` and `python3 tools/make_TOPIC.py` (DeepSeek Harness: `make_dsh_changes.py` first).
   Never edit `source/python.html`, `sql.html` or `dsh.html` directly: they are generated.
   Chinese lesson text: `python3 tools/zh_body.py dump TOPIC CHAPTER` prints the English paragraphs with numbers; write the
   Chinese against those numbers in a text file; `zh_body.py import TOPIC FILE`; build again. `zh_body.py todo TOPIC` lists
   what is missing. The header of `tools/zh_body.py` shows the file format.
2. `python3 tools/frame.py source` puts the current top bar and frame into every page.
3. `python3 tools/build.py` writes the offline app. `python3 tools/t_app.py` tests it (phone, desktop, both languages, offline).
4. Update the artifact with all files of `source/`, commit, push `main`.

Python packages for the builds: `markdown`, `pygments`; for the tests: `playwright`.

## Adding a topic (Java, backend, agents …)
1. Add a line to `frame/topics.json`: `{"id", "file", "zh", "en", "count"}`. The top bar on every page follows it.
2. Write `tools/make_ID.py`: turn the source into `<section class="kb-ch" id data-part="K|中文" data-part-en="K|English">` blocks
   and call `kblib.page(...)`. `make_sql.py` is the example for one Markdown file, `make_python.py` for HTML pages.
   The sidebar, search, progress, language switch and phone menu then come from the frame.
3. Put the source in `topics/src/ID/`, the Chinese layer in `topics/zh/parts/ID_*.py`.
4. Follow the rules below, then steps 2–4 above.

Rules for every topic:
- **Review before integrating.** Read the whole source, run what can be run, check version-dependent facts against the
  current official source, and log it in `topics/review/REVIEW.md` with the date. Corrections go in `fix`
  (`[old text, new text, reason]`), so the original stays untouched and every change is visible.
- **Both languages, each written naturally.** Same facts, own wording; never a sentence-by-sentence translation. If a
  part exists in one language only, the page says so. The Chinese follows the English paragraph by paragraph (so the two
  can be shown together), but inside a paragraph it is written the way a Chinese engineer would say it: short sentences,
  the usual Chinese terms (事件循环, 协程, 提示词缓存), and English kept for names people really say in English (`await`,
  token, Agent, lock 文件). Code, inline code and numbers are never changed. When an English paragraph is corrected, its
  Chinese no longer matches and the build shows that paragraph in English until the Chinese is rewritten.
- **DeepSeek Harness follows its repository.** On an update: check out deepseek-ai/deepseek-harness in full, run
  `python3 tools/dsh_align.py REPO_DIR` (every file and name the manual cites, checked against the checkout; writes
  `topics/dsh_align.json`), read the new upgrade guides (`docs/upgrade-guide/`), refresh `topics/dsh_guides.json` and the
  `upd` notes in `topics/zh/parts/dsh_a.py`, and check each note against the full text of its guide.
- **This repository is public.** No employer internals and no links into private notes in the tutorial topics.

## The Interview page: adding, moving or deleting questions
`source/index.html` is the only source: one file, no fragments and no generator. Edit it, then run
`python3 tools/renumber.py`, then `python3 tools/build.py`, and update the artifact with the same `source/index.html`.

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
