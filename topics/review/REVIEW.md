# Review notes (2026-12-21)

## SQL tutorial — machine checks on PostgreSQL 16.15 (local server) + PostgreSQL parser (pglast 8.9)
- Parser: 237 sql blocks; 218 parse; the 19 that don't are deliberate fragments (column lines, `...` placeholders, one intentional syntax error).
- Results: loaded the six tables printed in Part 1; ran every read-only query followed by a result table:
  74 match exactly; 15 need columns not printed in Part 1 (jsonb content, embedding, allowed_tools, deleted_at…) so were not run;
  27 are writes / multi-statement (not run); 110 blocks have no result table.
- REAL ERRORS FIXED (zh/sql.json "fix"):
  1. Part 4 "Never use floating point for money": `0.1::real + 0.2::real` prints 0.3 on PostgreSQL 12+ (shortest-exact float output), not 0.30000001192092896.
     Now uses double precision -> 0.30000000000000004 (matches Part 21 mistake 9).
  2. Part 13 "Ranking": dense_rank() for the six zero-token rows is 6, not 5 (table had 5; the text under it argued with itself). Table + explanation corrected.
- Not errors: result tables that abbreviate with … / *(empty)* / *(no rows)*.

## Python document — machine checks (Python 3.13.18 ast.parse)
- 220 Python blocks (plus 60 JS, 40 shell, 5 TOML): 211 parse; the 9 that don't are deliberate shorthand
  (t-string = Python 3.14 syntax, lone `except` clauses, `def f(...)` signatures, stacked decorator variants). No real syntax error.
- Read in full (Parts 0–9). Corrections (zh/python.json "fix"), each checked against the source or a current source:
  * §0.2 version table re-dated to December 2026: Python 3.15.0 final 2026-10-09, 3.16 in alpha, 3.13 security-only, 3.10 end of life;
    the old "≤ 3.11: no TaskGroup" row was wrong (TaskGroup arrived in 3.11).
  * §0.10 cross-reference "Part 5 (section 28.2)" -> Part 4.
  * §15.5 forward references: quotes / __future__ only needed up to 3.13 (3.14 evaluates annotations lazily).
  * §15.6 / §28: ty is no longer beta (1.0 on 2026-12-01).
  * §23.3 "forks four processes" -> "starts" (uvicorn spawns workers).
  * §26.7 request id on a failed call comes from the exception (exc.request_id), not response._request_id.
  * Verified unchanged: Anthropic SDK defaults (10 min timeout, 2 retries), Models API max_input_tokens field, asyncio facts.
  * §31.6 "Pydantic AI reached 1.0 in April 2026" is wrong: v1.0.0 was released 2025-09-04 (a 2.0 line followed in 2026). Fixed.
  * Verified current (Dec 2026): `from mcp.server import MCPServer` (MCP Python SDK v2), Models API max_input_tokens, effort levels, pydantic.dev/docs/ai.
  * Part 8 "related reading" block (links to files in the private notes repo) is left out of the library copy.
- SQL tutorial read in full (glance, Parts 0–27). Further corrections, each run on PostgreSQL 16 or checked against the text:
  * Part 5: "removed 13 rows" -> 11 (the table above it sums to 11).
  * Part 15: to_tsvector output was missing 'test':3; ts_rank 0.0607927 -> 0.098500855; pg_trgm similarity 0.478 -> 0.560.
  * Part 17: volatile column defaults rewrite the table on every version (not only "older versions").
  * Part 18: thinking tokens ARE inside output_tokens on the Claude and OpenAI APIs (provider-dependent); "12× apart" wording (Parts 22, 27).
  * Part 1 / 18: note on session 3 having two turns for one user request (the turns table is defined as one request).
  * Part 23: `SET LOCAL app.user_id = $1` cannot take a bind parameter -> set_config('app.user_id', $1, true); WITH CHECK defaults to USING.
  Total SQL corrections: 22 entries in zh/parts/sql_fix1..4.py.

## DeepSeek Harness manual — aligned with the repository on 2026-12-21
- Manual: edition 6, written against dsh-v0.2.1-alpha.4 (2026-10-15). Compared with dsh-v0.3.0-rc.4 (2026-12-17), 9,706 commits later.
- 671 cited source paths checked: 40 no longer at their path (dsh_gone.txt).
- Defaults behind the core conclusions checked in the new source and unchanged: compaction 0.8 / 65,536, window 1,000,000, output cap
  256,000, tool-result pruning 8,192 / 4,096 / 1,024, 5 retries per step, event names, next-turn / next-step queues.
- All 248 upgrade guides: title and description read (not every guide in full); the ones that touch the text are in `upd` (20 chapters).
- NOT done: no sentence-by-sentence re-verification of the 34 chapters, labs not re-run, line numbers still point at the old tag.
- NOT done for any of the three tutorials: a Chinese version of the body text.

# Second review (2026-12-22)

## Python — every example run, every paragraph read again while writing the Chinese
- Ran all 220 Python blocks statement by statement in one namespace per section (Python 3.13.18, with anthropic, fastapi, pydantic,
  httpx installed): 42 statements carry a value in a trailing comment and all 42 match what Python returns (6 flagged by the script
  were comment styles such as "# 3.10+", read by hand). Most other statements are fragments that need names defined elsewhere
  (204 NameError) or sit inside an async function (45): they cannot run alone and were only read.
- Read all 965 text blocks again (they now each have a Chinese version). Three more corrections (`topics/zh/parts/python_fix3.py`):
  * §0.2 Python 3.12 is "security fixes only since April 2025", not just "stable".
  * §1 "Without `__init__.py` the import fails" contradicted the note below it: plain Python imports the folder as a namespace
    package; pytest and mypy are what break.
  * §15.6 the "gradual guarantee" was stated backwards: it says removing an annotation never adds an error.
  * §31.10 a note that the model IDs in the examples (`claude-opus-5`, `claude-sonnet-5`) have newer successors; list IDs with `client.models.list()`.
- Not checked: the 82 charts' labels (read with the text around them, not re-derived), and figures quoted from vendors (download counts, benchmark speeds).

## DeepSeek Harness — checked by script against a full checkout (master 9e7a095561, 2026-12-17, just after dsh-v0.3.0-rc.4)
- `tools/dsh_align.py`: 903 distinct files/folders cited -> 61 not at that path any more (16 with one clear new home); 816 distinct
  function, constant and tool names -> 7 gone (executeToolCalls, setupAndPublish, accountController, sessionFileReferences and the three
  workflow knobs); the 5 names the manual says are NOT used (stepLimit, safeStorage, crashReporter, setLoginItemSettings, globalShortcut) are still absent.
- Tool batch execution moved from agent-loop/src/tool-calls.ts (executeToolCalls) to packages/core/tools/src/batch.ts (executeToolBatch);
  DEFAULT_MAX_PARALLEL_TOOL_CALLS is still 10. No step limit in the agent loop (searched stepLimit / maxSteps / maxTurns).
- All 42 change notes: every identifier in a note occurs in the full text of a guide of the version it cites; the error-code note
  (JOB_BACKGROUND_DISABLED removed, run_code -> ABORTED, WEB_FETCH_*) and the private-address fetch note were read in the guides themselves.
- Interview bank, DeepSeek chapter: 161 code names, all harness names still exist in the source.
- Repository size corrected: 16,225 files at the old tag, 26,077 now.
- Still not done: sentence-by-sentence re-verification of the 34 chapters; a file that still exists may behave differently.

## SQL — second run on PostgreSQL 16.15 (2026-12-22), on the corrected text
- Result tables: 76 printed results match the server exactly. 9 differ only in how the page writes things (a "…" row for the rest of a
  long result, `NULL` shown as a word, *(no rows)*, "…" for a cut-off string, a prose table that follows a query). 15 need columns
  the six Part 1 tables do not have.
- New: the 137 blocks without a result table were each run inside a transaction and rolled back. 54 ran clean; 35 need the full
  schema or an extension (jsonb content, embeddings, RLS); 15 contain placeholders ($1, …); 10 are transaction or maintenance
  commands and were not run; 13 are deliberate fragments (a single column line, two ORDER BY alternatives); 1 is the page's own
  "this fails" example (GROUP BY). The 4 CREATE TABLE blocks (at a glance, Part 4, Part 22 starter schema, Part 24 partitioning)
  were run in an empty schema and are valid; the Part 5 INSERT works against the Part 4 DDL and the Part 4 "bad status" insert is
  rejected by the CHECK constraint, as the page says.
- pgvector is not installed on the test server, so Part 16's queries were read, not run.
- Read again from start to end while writing the Chinese text. Three more corrections (`topics/zh/parts/sql_fix5.py`):
  1. Part 9, why `NOT IN` with a NULL returns nothing: the page asked "is 1 not in {1, unknown}?", but for the value 1 the answer
     is plain false. The unknown case is every other value, so the example now asks about 2.
  2. Part 23, row-level security: the sentence said "always with `SET LOCAL`" above code that (since the first review) uses
     `set_config(name, value, true)`. The sentence now names both and says when the function form is needed.
  3. Part 25, the "safe as written?" table said `ADD COLUMN … DEFAULT now()` rewrites the table. It does not: `now()` is stable,
     so PostgreSQL 11+ stores one value and returns at once. Only a volatile default (`gen_random_uuid()`, `clock_timestamp()`,
     `random()`) rewrites. Tested on 16.15 by comparing `pg_relation_filenode` before and after each `ALTER TABLE`.
- Chinese text: 1,215 of 1,215 text blocks in 29 chapters, plus about 130 short table labels. SQL statements, result tables and
  product names stay as they are.

## DeepSeek Harness — Chinese text started (2026-12-22)
- The intro page (23 blocks) and chapter 01 (227 blocks) now have Chinese; identical blocks elsewhere pick it up, 340 of 10,755 in all.
- At that point chapters 02–27, R1–R6 and appendix A were still English only (about 190,000 words). Figures are English in every chapter.
- 2026-12-22, later: every chapter now has Chinese: the intro, chapters 01–27, appendix A and references R1–R6 (10,259 of 10,259 blocks), with Chinese section titles. Kept as they are in the Chinese view: figures, code, glossary term names (R6), package names, paths and error codes. In R4 the 300 "mounted by" cells follow a fixed pattern and were translated by rule, then spot-checked; the 407 path-only cells are copied unchanged. Section titles for ch20 and ch27 were shifted by one for a short time on 2026-12-22 (taken from a listing that skipped sections starting with a table) and were corrected the same day. The source file lists at the end of each
  chapter are no longer counted or translated: they are paths (`tools/kbzh.py`, `SRC`).
