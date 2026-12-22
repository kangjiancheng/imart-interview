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
