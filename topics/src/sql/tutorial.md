# SQL / PostgreSQL / pgvector 完全教程(AI Agent 数据建模视角)

---

## 30 秒认知

**零 SQL 基础 → 能给 AI Agent 产品设计生产级表结构。** 全文只用一份极小数据集(3 roles / 4 sessions /
11 messages / 5 tool calls),每条查询都印出结果,每次写操作都印出「表的前 / 后」—— 小到能用手指数着验证。
Part 0–17 学 SQL 本身,Part 18–22 反过来用 SQL 解释这份数据集:为什么 agent 产品需要这六张表、
每个「奇怪」字段(cache token / tool_use_id / status / 压实水位线)是被什么线上事故逼出来的。
**Part 23–25 是「上线之后」**:注入与权限隔离(agent 的 `run_sql` 工具怎么关进只读角色)、RLS 多租户、
keyset 分页 / N+1 / 分区 / 死锁 / 连接池、以及不停机迁移、监控五连查、PITR 备份与恢复演练。

```
SQL(语言)──▶ PostgreSQL / MySQL / SQLite(数据库)──▶ pgvector(向量检索扩展)
   一辈子              几十年                              三天

设计 ──▶ 加固 ──▶ 扛量 ──▶ 运维      同样的六张表,四个动词
18–22    23      24       25
```

> 以下为原文(英文)。Part 0–22 为归档时的原始内容,结构未改;
> **Part 23–25(security / scale / operations)是 2026-08-10 补写的**,同样只用这六张表举例。

---

**For a developer who has never written SQL, building an AI agent product.**

> 📖 **Read online:** [claude.ai/code/artifact/a5aa5437-f229-4f46-8ec3-7c086c7e4b8e](https://claude.ai/code/artifact/a5aa5437-f229-4f46-8ec3-7c086c7e4b8e)
> — the same content as a web page, with a searchable sidebar, SQL syntax highlighting, and dark mode.

Every example in this document uses one small dataset, printed in full in Part 1. Every query shows its
result. Every write operation shows the table before and after.

The dataset is deliberately tiny — 3 roles, 4 sessions, 11 messages, 5 tool calls — so you can verify every
result by counting with your finger. That is the point. Once you trust the small case, the large case is
the same thing.

The dataset is also **the real shape of an AI agent product**: conversations, turns, messages, tool calls,
and memories. So you learn three things at once — SQL itself in Parts 0–17, why agent schemas are built this
way in Parts 18–22, and what changes once that schema has untrusted input, real volume, and more than one
worker in Parts 23–25. The same six tables carry all three.

---

## Table of contents

| Part | Topic |
|---|---|
| — | **SQL at a glance** — every operation, as runnable examples |
| 0 | Why databases exist at all |
| 1 | **The dataset** — all tables, all rows |
| 2 | Core vocabulary and why each term exists |
| 3 | Reading data: `SELECT` |
| 4 | Creating tables: types and constraints |
| 5 | Writing data: `INSERT`, `UPDATE`, `DELETE` |
| 6 | Keys and relationships |
| 7 | `JOIN` |
| 8 | Aggregation: `GROUP BY` |
| 9 | `NULL` |
| 10 | Indexes |
| 11 | Transactions |
| 12 | Subqueries and CTEs |
| 13 | Window functions |
| 14 | `EXPLAIN` |
| 15 | PostgreSQL: `jsonb`, full-text search, upsert |
| 16 | pgvector |
| 17 | The ecosystem architecture |
| | **— Part II: designing agent tables —** |
| 18 | **Why the agent tables look like this** — every field, and why it exists |
| 19 | Agent queries, with their results |
| 20 | Eight design patterns for agent tables |
| 21 | Ten mistakes, before and after |
| 22 | Design your own agent schema |
| | **— Part III: running it in production —** |
| 23 | **Security** — injection, privileges, RLS, PII |
| 24 | **Scale** — pagination, N+1, partitioning, deadlocks, pooling |
| 25 | **Operations** — safe migrations, monitoring, backups, testing |
| 26 | Glossary |
| 27 | Learning path |

**Parts 0–17** teach SQL, using the agent dataset as the example.
**Parts 18–22** turn around and use SQL to explain the dataset — why an agent product needs these tables,
what each unusual field is for, and how to design your own.
**Parts 23–25** are day two: the same schema with untrusted input, real data volume, and more than one
worker. Same six tables throughout; no new material to memorize.

---

## SQL at a glance — every operation, as real examples

**Every statement below is complete, runnable SQL against the six tables in
[Part 1](#part-1--the-dataset).** Read it once to see the whole territory; come back to copy a pattern.
Each group links to the section that explains it properly, with results shown.

SQL is five sub-languages. This tutorial covers all five:

```
DQL  read rows            SELECT                        Part 3
DDL  shape the database   CREATE / ALTER / INDEX        Parts 4 · 6 · 10
DML  change rows          INSERT / UPDATE / DELETE      Part 5
TCL  group changes        BEGIN / COMMIT / ROLLBACK     Part 11
DCL  permissions          GRANT / REVOKE / POLICY       Part 23 — not admin trivia:
                                                        it is how you contain an agent
```

---

### A · Reading rows → [Part 3](#part-3--reading-data-select)

```sql
-- pick columns, all rows
SELECT id, title, status FROM sessions;

-- filter
SELECT * FROM sessions WHERE status = 'running';

-- comparison operators:  =  <>  >  <  >=  <=
SELECT id, title FROM sessions WHERE message_count >= 4;

-- combine conditions (AND binds tighter than OR — parenthesize when mixing)
SELECT id, seq, role FROM messages
WHERE session_id = 1 AND role = 'assistant';

SELECT id, session_id, role FROM messages
WHERE (session_id = 1 OR session_id = 2) AND role = 'assistant';

-- match any value in a list
SELECT id, title FROM sessions WHERE id IN (1, 3);

-- inclusive range
SELECT id, seq FROM messages WHERE input_tokens BETWEEN 1000 AND 2000;

-- pattern match:  % = any run of characters,  _ = exactly one
SELECT id, title FROM sessions WHERE title LIKE '%auth%';
SELECT id, title FROM sessions WHERE title ILIKE '%AUTH%';   -- case-insensitive

-- unknown values (never use = NULL)
SELECT id, title FROM sessions WHERE role_id IS NULL;

-- sort, then page
SELECT id, title FROM sessions ORDER BY last_activity_at DESC;
SELECT id, title FROM sessions ORDER BY last_activity_at DESC LIMIT 2 OFFSET 1;

-- drop duplicate rows
SELECT DISTINCT tool_name FROM tool_calls;

-- rename and compute
SELECT title AS session_name,
       input_tokens + output_tokens AS total_tokens
FROM   turns;

-- if / else inside a query
SELECT tool_name,
       CASE WHEN is_error THEN 'failed' ELSE 'ok' END AS outcome
FROM   tool_calls;
```

### B · Defining tables and constraints → [Part 4](#part-4--creating-tables-types-and-constraints) · [Part 6](#part-6--keys-and-relationships)

```sql
CREATE TABLE sessions (
  id               bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,  -- auto-numbered identity
  role_id          bigint REFERENCES roles(id) ON DELETE SET NULL,   -- foreign key
  title            text NOT NULL DEFAULT 'Untitled',                 -- required, with a default
  status           text NOT NULL DEFAULT 'idle',
  message_count    integer NOT NULL DEFAULT 0 CHECK (message_count >= 0),  -- enforced rule
  total_cost_usd   numeric(12,6) NOT NULL DEFAULT 0,                 -- money: never float
  last_activity_at timestamptz NOT NULL DEFAULT now()                -- always WITH time zone
);

-- child rows die with their parent
CREATE TABLE messages (
  id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  session_id bigint NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
  seq        integer NOT NULL,
  UNIQUE (session_id, seq)                       -- no two messages share a position
);

-- many-to-many needs a third table; the composite key prevents duplicate pairs
CREATE TABLE session_tags (
  session_id bigint NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
  tag        text   NOT NULL,
  PRIMARY KEY (session_id, tag)
);

-- change a table after the fact
ALTER TABLE sessions ADD COLUMN summary text;
ALTER TABLE sessions ALTER COLUMN title SET DEFAULT 'Untitled';
ALTER TABLE sessions DROP COLUMN summary;

-- a saved query that reads like a table
CREATE VIEW active_sessions AS
SELECT * FROM sessions WHERE status <> 'archived';
```

### C · Writing rows → [Part 5](#part-5--writing-data)

```sql
-- add one row; unsupplied columns take their DEFAULT
INSERT INTO roles (slug, name, model, max_tokens)
VALUES ('test-writer', 'Test Writer', 'claude-sonnet-5', 4096);

-- many rows in one statement — dramatically faster than one at a time
INSERT INTO tool_calls (session_id, turn_id, message_id, tool_use_id, tool_name, status)
VALUES (3, 4, 10, 'toolu_01F1Xy', 'read_file', 'pending'),
       (3, 4, 10, 'toolu_01G2Zw', 'grep',      'pending');

-- read back what the database generated, without a second query
INSERT INTO sessions (role_id, title)
VALUES (3, 'Analyze token usage')
RETURNING id, status, last_activity_at;

-- write rows derived from a query
INSERT INTO memories (session_id, kind, content)
SELECT session_id, 'message_chunk', text_content
FROM   messages
WHERE  role = 'assistant' AND text_content <> '';

-- change rows  ⚠️ without WHERE this hits EVERY row, with no undo
UPDATE sessions SET status = 'archived' WHERE id = 2;

-- increment using the current value
UPDATE sessions
SET    message_count  = message_count + 1,
       total_cost_usd = total_cost_usd + 0.0031
WHERE  id = 1;

-- remove rows (children cascade)
DELETE FROM sessions WHERE id = 4;

-- upsert: insert, or update if it already exists
INSERT INTO sessions (id, title, status)
VALUES (3, 'Review PR #482', 'idle')
ON CONFLICT (id) DO UPDATE
  SET title = excluded.title, status = excluded.status;

-- make a retry harmless
INSERT INTO tool_calls (session_id, turn_id, message_id, tool_use_id, tool_name, status)
VALUES (1, 1, 2, 'toolu_01A9Fv', 'read_file', 'success')
ON CONFLICT (tool_use_id) DO NOTHING;
```

### D · Combining tables → [Part 7](#part-7--join)

```sql
-- only rows that match on BOTH sides
SELECT r.name, s.title
FROM   sessions s
JOIN   roles r ON r.id = s.role_id;

-- keep every left row; NULL where there is no match
SELECT s.title, r.name
FROM   sessions s
LEFT   JOIN roles r ON r.id = s.role_id;

-- ⚠️ a condition on the OPTIONAL table belongs in ON, not WHERE.
--    In WHERE it silently turns the LEFT JOIN into an INNER JOIN.
SELECT s.id, s.title, tc.tool_name
FROM   sessions s
LEFT   JOIN tool_calls tc ON tc.session_id = s.id AND tc.tool_name = 'bash';

-- walk a chain of relationships
SELECT s.title, t.seq AS turn, m.seq AS msg, m.role, tc.tool_name
FROM   sessions s
JOIN   turns    t  ON t.session_id  = s.id
JOIN   messages m  ON m.turn_id     = t.id
LEFT   JOIN tool_calls tc ON tc.message_id = m.id
WHERE  s.id = 3
ORDER  BY t.seq, m.seq;

-- relate a table to itself (a < b so each pair appears once)
SELECT a.tool_name, b.tool_name, count(*)
FROM   tool_calls a
JOIN   tool_calls b ON a.turn_id = b.turn_id AND a.tool_name < b.tool_name
GROUP  BY 1, 2;

-- stack two result sets
SELECT 'turn' AS kind, id, status FROM turns    WHERE status = 'running'
UNION ALL
SELECT 'message',      id, status FROM messages WHERE status = 'streaming';
```

### E · Aggregating → [Part 8](#part-8--aggregation)

```sql
-- collapse many rows into one number
SELECT count(*)             AS messages,
       sum(input_tokens)    AS total_in,
       avg(output_tokens)   AS avg_out,
       min(seq), max(seq)
FROM   messages;

-- one output row per group
SELECT session_id, count(*) AS messages, sum(input_tokens) AS tokens
FROM   messages
GROUP  BY session_id
ORDER  BY session_id;

-- count(*) counts ROWS; count(col) counts NON-NULL VALUES.
-- After a LEFT JOIN that difference decides whether an empty group shows 0 or 1.
SELECT s.id, count(m.id) AS messages
FROM   sessions s
LEFT   JOIN messages m ON m.session_id = s.id
GROUP  BY s.id;

-- group by a combination
SELECT session_id, role, count(*) FROM messages GROUP BY session_id, role;

-- WHERE filters rows (before grouping); HAVING filters groups (after)
SELECT tool_name, count(*) AS calls
FROM   tool_calls
WHERE  status <> 'pending'
GROUP  BY tool_name
HAVING count(*) > 1;

-- conditional counts without a second query
SELECT tool_name,
       count(*)                          AS calls,
       count(*) FILTER (WHERE is_error)  AS failures,
       count(DISTINCT session_id)        AS sessions_touched
FROM   tool_calls
GROUP  BY tool_name;

-- collapse a group into one list
SELECT message_id, string_agg(tool_name, ', ' ORDER BY id) AS tools
FROM   tool_calls
GROUP  BY message_id;
```

### F · Handling `NULL` → [Part 9](#part-9--null)

```sql
-- NULL means "unknown", so = and <> never match it
SELECT id, title FROM sessions WHERE role_id IS NULL;
SELECT id, title FROM sessions WHERE role_id IS NOT NULL;

-- substitute a value: turns an empty sum into 0 instead of NULL
SELECT s.id, coalesce(sum(t.cost_usd), 0) AS cost
FROM   sessions s
LEFT   JOIN turns t ON t.session_id = s.id
GROUP  BY s.id;

-- guard every division you write
SELECT id, round(output_tokens * 1000.0 / nullif(duration_ms, 0), 1) AS tokens_per_sec
FROM   turns;

-- choose where unknowns sort
SELECT id, duration_ms FROM turns ORDER BY duration_ms DESC NULLS LAST;

-- ⚠️ NOT IN against a column containing NULL returns ZERO ROWS, always, with no error.
--    Use NOT EXISTS instead.
SELECT r.id, r.name FROM roles r
WHERE NOT EXISTS (SELECT 1 FROM sessions s WHERE s.role_id = r.id);
```

### G · Indexes and plans → [Part 10](#part-10--indexes) · [Part 14](#part-14--explain)

```sql
-- find rows without reading them all
CREATE INDEX idx_messages_session ON messages (session_id);

-- composite: equality columns first, then the sort column
CREATE INDEX idx_messages_cursor ON messages (session_id, created_at, id);

-- partial: index only the rows you actually search.
-- Rows LEAVE this index when they finish, so it stays small forever.
CREATE INDEX idx_turns_running ON turns (started_at) WHERE status = 'running';

-- uniqueness among live rows only (soft delete needs this)
CREATE UNIQUE INDEX idx_sessions_title ON sessions (title) WHERE deleted_at IS NULL;

-- covering: answer the query from the index alone (Heap Fetches: 0)
CREATE INDEX idx_messages_cover ON messages (session_id, seq) INCLUDE (role, status);

-- see the plan; then see it with real timings
EXPLAIN            SELECT * FROM messages WHERE session_id = 1;
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM messages WHERE session_id = 1;

ANALYZE messages;   -- refresh planner statistics
VACUUM  messages;   -- reclaim space from dead rows
```

### H · Transactions → [Part 11](#part-11--transactions)

```sql
-- all of it applies, or none of it does
BEGIN;
  INSERT INTO turns (session_id, seq, status) VALUES (1, 2, 'running');
  UPDATE sessions SET message_count = message_count + 1 WHERE id = 1;
COMMIT;

-- discard everything since BEGIN
BEGIN;
  DELETE FROM messages WHERE session_id = 1;
ROLLBACK;

-- lock the rows you are about to change
BEGIN;
  SELECT * FROM sessions WHERE id = 1 FOR UPDATE;
  UPDATE sessions SET status = 'running' WHERE id = 1;
COMMIT;

-- a job queue: many workers each claim a DIFFERENT row
BEGIN;
  SELECT * FROM tool_calls
   WHERE status = 'pending'
   ORDER BY id
     FOR UPDATE SKIP LOCKED
   LIMIT 1;
COMMIT;
```

### I · Composing queries → [Part 12](#part-12--subqueries-and-ctes)

```sql
-- filter by another query's result
SELECT id, title FROM sessions
WHERE id IN (SELECT session_id FROM turns WHERE status = 'running');

-- "is there at least one related row?" — stops at the first match
SELECT s.id, s.title FROM sessions s
WHERE EXISTS (SELECT 1 FROM tool_calls tc WHERE tc.session_id = s.id);

-- one computed value per row
SELECT s.id, s.title,
       (SELECT count(*) FROM turns t WHERE t.session_id = s.id) AS turn_count
FROM   sessions s;

-- query a query
SELECT * FROM (
  SELECT session_id, count(*) AS n FROM messages GROUP BY session_id
) x
WHERE x.n > 2;

-- name each step; the readable way to write anything complex
WITH per_session AS (
  SELECT session_id, count(*) AS messages, sum(input_tokens) AS tokens
  FROM   messages
  GROUP  BY session_id
)
SELECT s.title, p.messages, p.tokens
FROM   sessions s
JOIN   per_session p ON p.session_id = s.id
ORDER  BY p.tokens DESC;

-- walk a hierarchy — ALWAYS bound the depth, or bad data loops forever
WITH RECURSIVE thread AS (
  SELECT id, session_id, seq, 0 AS depth FROM messages WHERE id = 7
  UNION ALL
  SELECT m.id, m.session_id, m.seq, t.depth + 1
  FROM   messages m JOIN thread t ON m.session_id = t.session_id AND m.seq = t.seq + 1
  WHERE  t.depth < 10
)
SELECT * FROM thread;
```

### J · Window functions → [Part 13](#part-13--window-functions)

Aggregates **collapse** rows. Windows **keep every row** and add a column. That is the whole idea.

```sql
-- aggregate across all rows while keeping each row (percent of total)
SELECT tool_name, duration_ms,
       round(100.0 * duration_ms / sum(duration_ms) OVER (), 1) AS pct_of_total
FROM   tool_calls;

-- restart the window per group
SELECT session_id, seq, input_tokens,
       sum(input_tokens) OVER (PARTITION BY session_id ORDER BY seq) AS running_total
FROM   messages;

-- the most useful pattern in the language: latest row per group
SELECT session_id, seq, role, text_content
FROM (
  SELECT m.*, row_number() OVER (PARTITION BY session_id ORDER BY seq DESC) AS rn
  FROM   messages m
) ranked
WHERE rn = 1;

-- ranking, with gaps and without
SELECT id, cost_usd,
       rank()       OVER (ORDER BY cost_usd DESC) AS rank_with_gaps,
       dense_rank() OVER (ORDER BY cost_usd DESC) AS rank_no_gaps
FROM   turns;

-- compare a row to its neighbours
SELECT seq, input_tokens,
       lag(input_tokens)  OVER (ORDER BY seq) AS previous,
       lead(input_tokens) OVER (ORDER BY seq) AS next
FROM   messages
WHERE  session_id = 1;
```

### K · PostgreSQL extras → [Part 15](#part-15--postgresql-specifics)

```sql
-- flexible structure inside a rigid table
ALTER TABLE messages ADD COLUMN content jsonb NOT NULL DEFAULT '[]';

-- ->  returns json    ->>  returns text
SELECT id, content -> 0 ->> 'type' AS first_block_type FROM messages;

-- @> contains    ? has key
SELECT id FROM tool_calls WHERE args @> '{"path": "src/auth/token.test.ts"}';
SELECT id FROM messages   WHERE content -> 0 ? 'thinking';

-- expand a JSON array into rows — this is how tool_calls gets populated
SELECT m.id, block ->> 'name' AS tool_name
FROM   messages m, jsonb_array_elements(m.content) AS block
WHERE  block ->> 'type' = 'tool_use';

-- make @> and ? fast
CREATE INDEX idx_messages_content ON messages USING GIN (content);

-- full-text search: stemming, stop words, ranking
ALTER TABLE messages ADD COLUMN tsv tsvector
  GENERATED ALWAYS AS (to_tsvector('english', text_content)) STORED;
CREATE INDEX idx_messages_tsv ON messages USING GIN (tsv);

SELECT id, ts_rank(tsv, q) AS score
FROM   messages, websearch_to_tsquery('english', 'auth token') q
WHERE  tsv @@ q
ORDER  BY score DESC;

-- cache an expensive aggregate
CREATE MATERIALIZED VIEW mv_session_cost AS
SELECT session_id, sum(cost_usd) AS cost FROM turns GROUP BY session_id;
REFRESH MATERIALIZED VIEW mv_session_cost;
```

### L · Vector search → [Part 16](#part-16--pgvector)

```sql
CREATE EXTENSION IF NOT EXISTS vector;

ALTER TABLE memories ADD COLUMN embedding vector(1536);

-- <=> cosine distance (the usual choice)   <-> L2   <#> inner product
SELECT id, content, embedding <=> $1 AS distance
FROM   memories
ORDER  BY embedding <=> $1          -- ⚠️ order by the EXPRESSION, not an alias,
LIMIT  5;                           --    or the index is silently skipped

-- the index operator class must match the operator you query with
CREATE INDEX idx_memories_hnsw ON memories
  USING hnsw (embedding vector_cosine_ops);

-- filter and search together — what a standalone vector database makes hard
SELECT id, content FROM memories
WHERE  session_id = 1 AND kind = 'message_chunk'
ORDER  BY embedding <=> $1
LIMIT  5;
```

### M · Guarding and operating → [Part 23](#part-23--security-injection-privileges-rls-and-pii) · [Part 24](#part-24--scale-what-breaks-between-1000-rows-and-100000000) · [Part 25](#part-25--operations-changing-it-watching-it-restoring-it)

```sql
-- values are parameters; identifiers NEVER are (allowlist them in code)
SELECT id, title FROM sessions WHERE user_id = $1 ORDER BY last_activity_at DESC LIMIT $2;

-- least privilege: what an agent's SQL tool is allowed to touch
CREATE ROLE agent_readonly NOLOGIN;
GRANT SELECT ON sessions, turns, messages TO agent_readonly;
ALTER ROLE agent_readonly SET statement_timeout = '5s';

-- row-level security: the backstop for the WHERE clause you forget
ALTER TABLE sessions ENABLE ROW LEVEL SECURITY;
CREATE POLICY sessions_own ON sessions
  USING (user_id = current_setting('app.user_id')::bigint);
SET LOCAL app.user_id = '7';        -- LOCAL — plain SET leaks across a pooled connection

-- keyset pagination: page 900 costs what page 1 costs
SELECT id, seq FROM messages WHERE session_id = 3 AND seq < $1 ORDER BY seq DESC LIMIT 50;

-- top-1 child per parent, in one query instead of N
SELECT s.id, m.text_content FROM sessions s
LEFT JOIN LATERAL (SELECT text_content FROM messages
                   WHERE session_id = s.id ORDER BY seq DESC LIMIT 1) m ON true;

-- "only one worker on this session", without a row to lock
SELECT pg_try_advisory_xact_lock(3);

-- migrations that cannot cause a lock queue
SET lock_timeout = '3s';
ALTER TABLE turns ADD CONSTRAINT turns_cost_nonneg CHECK (cost_usd >= 0) NOT VALID;
ALTER TABLE turns VALIDATE CONSTRAINT turns_cost_nonneg;
CREATE INDEX CONCURRENTLY idx_messages_created ON messages (created_at);

-- what is running, and who is blocking whom
SELECT pid, now() - query_start AS runtime, left(query, 60) FROM pg_stat_activity WHERE state <> 'idle';
SELECT pid, pg_blocking_pids(pid) FROM pg_stat_activity WHERE cardinality(pg_blocking_pids(pid)) > 0;
```

---

### The twenty that carry the day

Learn these and you can do most real work. Everything else above is a refinement you reach for when a
specific problem asks for it.

```
read        SELECT · WHERE · ORDER BY · LIMIT
define      CREATE TABLE · NOT NULL · PRIMARY KEY · REFERENCES
write       INSERT · UPDATE · DELETE
combine     JOIN · LEFT JOIN
summarize   count · sum · GROUP BY · HAVING
survive     IS NULL · COALESCE · NOT EXISTS
speed up    CREATE INDEX · partial index · EXPLAIN
stay correct  BEGIN / COMMIT · ROLLBACK
compose     WITH · EXISTS
rank        OVER · PARTITION BY · row_number
```

Now start at [Part 0](#part-0--why-databases-exist-at-all) and read straight through — every example
above appears there again, with its result printed.

---

## Part 0 — Why databases exist at all

Start with the problem, not the solution.

You are building an agent app. You need to store conversations. The obvious first idea is a JSON file:

```json
{
  "sessions": [
    { "id": 1, "title": "Fix auth tests", "messages": [ ... ] }
  ]
}
```

This works until it doesn't. Here is exactly where it breaks:

| Problem | What happens with a JSON file |
|---|---|
| Find all sessions using the "Code Reviewer" role | Load the entire file into memory, loop over everything |
| Two windows write at once | One overwrites the other; data is silently lost |
| App crashes mid-write | The file is now corrupt JSON. Everything is gone. |
| 500,000 messages | The file is 2 GB. You cannot load it. |
| "Which tools fail most often?" | You write a custom script every time you have a new question |
| Rename a role | You must find and rewrite every copy of that name |

A database solves all six. Not because it is magic, but because it was built by people who hit these exact walls:

- **Indexes** → find rows without reading everything
- **Concurrency control** → many writers, no lost data
- **Transactions** → a crash mid-write leaves no partial state
- **Disk-based storage** → data larger than memory
- **A query language** → new questions without new code
- **Relationships** → each fact stored once

Everything in this tutorial is one of those six ideas.

---

## Part 1 — The dataset

This is a real agent product's data, shrunk to a size you can hold in your head. Every example below queries these exact rows.

### Table: `roles`

An agent configuration — the system prompt, model, and settings that define one agent's behavior.

| id | slug | name | model | max_tokens | created_at |
|---|---|---|---|---|---|
| 1 | code-reviewer | Code Reviewer | claude-opus-4-5 | 8192 | 2026-07-01 |
| 2 | doc-writer | Doc Writer | claude-sonnet-5 | 4096 | 2026-07-01 |
| 3 | data-analyst | Data Analyst | claude-opus-4-5 | 8192 | 2026-07-15 |

> Note: role 3 has **no sessions**. This matters in Part 7.

### Table: `sessions`

One conversation.

| id | role_id | title | status | message_count | total_cost_usd | last_activity_at |
|---|---|---|---|---|---|---|
| 1 | 1 | Fix failing auth tests | idle | 4 | 0.069720 | 2026-07-20 14:32 |
| 2 | 2 | Write README for API | idle | 2 | 0.012400 | 2026-07-21 09:15 |
| 3 | 1 | Review PR #482 | running | 5 | 0.041200 | 2026-07-22 16:48 |
| 4 | **NULL** | Scratch notes | idle | 0 | 0.000000 | 2026-07-22 11:00 |

> Note: session 4 has **no role** and **no messages**. Both facts are used to teach `NULL` and `LEFT JOIN`.

### Table: `turns`

One user request, from the prompt until the agent stops. A turn contains many messages.

| id | session_id | seq | status | step_count | tool_call_count | input_tokens | output_tokens | cost_usd | duration_ms |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 1 | complete | 2 | 3 | 4395 | 708 | 0.069720 | 9890 |
| 2 | 2 | 1 | complete | 1 | 0 | 1200 | 380 | 0.012400 | 3100 |
| 3 | 3 | 1 | complete | 1 | 1 | 1850 | 240 | 0.021500 | 4200 |
| 4 | 3 | 2 | running | 1 | 1 | 1600 | 190 | 0.019700 | NULL |

### Table: `messages`

One API message. `content` is a JSON array of typed blocks — shown separately below because it's too wide for this table.

| id | session_id | turn_id | seq | role | source | status | model | stop_reason | input_tokens | output_tokens | text_content |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 1 | 1 | user | human | complete | NULL | NULL | 0 | 0 | The auth tests are failing in CI. Find the cause and fix it. |
| 2 | 1 | 1 | 2 | assistant | model | complete | claude-opus-4-5 | tool_use | 1482 | 287 | Let me look at the test file and run the suite. |
| 3 | 1 | 1 | 3 | user | tool_result | complete | NULL | NULL | 0 | 0 | *(empty)* |
| 4 | 1 | 1 | 4 | assistant | model | complete | claude-opus-4-5 | end_turn | 2913 | 421 | Found it. The test signs a token with exp in milliseconds... |
| 5 | 2 | 2 | 1 | user | human | complete | NULL | NULL | 0 | 0 | Write a README for the auth module. |
| 6 | 2 | 2 | 2 | assistant | model | complete | claude-sonnet-5 | end_turn | 1200 | 380 | Here is a README for the auth module... |
| 7 | 3 | 3 | 1 | user | human | complete | NULL | NULL | 0 | 0 | Review PR #482 for security issues. |
| 8 | 3 | 3 | 2 | assistant | model | complete | claude-opus-4-5 | tool_use | 1850 | 240 | Let me read the diff. |
| 9 | 3 | 3 | 3 | user | tool_result | complete | NULL | NULL | 0 | 0 | *(empty)* |
| 10 | 3 | 4 | 4 | assistant | model | complete | claude-opus-4-5 | tool_use | 1600 | 190 | The diff adds an unsanitized query. Let me check the caller. |
| 11 | 3 | 4 | 5 | assistant | model | **streaming** | claude-opus-4-5 | NULL | 0 | 0 | *(empty)* |

> Note: message 11 is still **streaming** — the model is writing it right now. This matters in Part 3.

The `content` column for message 2 (an assistant message with thinking + text + two tool calls):

```json
[
  { "type": "thinking",
    "thinking": "The failure is in token.test.ts around expiry. I should read the file and run the suite.",
    "signature": "EqQBCkYIBRgCKkBw3vN2..." },
  { "type": "text",
    "text": "Let me look at the test file and run the suite." },
  { "type": "tool_use",
    "id": "toolu_01A9Fv", "name": "read_file",
    "input": { "path": "src/auth/token.test.ts" } },
  { "type": "tool_use",
    "id": "toolu_01B7Gm", "name": "bash",
    "input": { "command": "npm test -- src/auth/token.test.ts" } }
]
```

And message 3 (tool results — note `role` is `user`, because that is how the API works):

```json
[
  { "type": "tool_result", "tool_use_id": "toolu_01A9Fv",
    "content": [{ "type": "text", "text": "import { verifyToken } from './token';..." }] },
  { "type": "tool_result", "tool_use_id": "toolu_01B7Gm", "is_error": true,
    "content": [{ "type": "text", "text": "FAIL src/auth/token.test.ts\n  ● rejects expired tokens" }] }
]
```

### Table: `tool_calls`

Extracted from the `tool_use` blocks above, because you need to execute, approve, and count them.

| id | session_id | turn_id | message_id | tool_use_id | tool_name | status | is_error | duration_ms |
|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 1 | 2 | toolu_01A9Fv | read_file | success | false | 34 |
| 2 | 1 | 1 | 2 | toolu_01B7Gm | bash | error | true | 8421 |
| 3 | 1 | 1 | 4 | toolu_01C4Kp | write_file | success | false | 22 |
| 4 | 3 | 3 | 8 | toolu_01D2Nq | read_file | success | false | 41 |
| 5 | 3 | 4 | 10 | toolu_01E8Rs | grep | success | false | 156 |

> Note: **message 2 has two tool calls** (rows 1 and 2). This single fact causes the most common bug in Part 8.

### Table: `memories`

Text chunks with embeddings, for semantic search.

| id | session_id | kind | content | embedding_model |
|---|---|---|---|---|
| 1 | 1 | message_chunk | JWT exp claim must be in seconds, not milliseconds | text-embedding-3-small |
| 2 | 1 | session_summary | Diagnosed auth test failure: milliseconds vs seconds in exp | text-embedding-3-small |
| 3 | 3 | message_chunk | PR 482 adds an unsanitized SQL query in the user lookup | text-embedding-3-small |
| 4 | 2 | message_chunk | README documents the auth module public API | text-embedding-3-small |

The `embedding` column is not shown because it holds 1536 numbers per row. Conceptually:

```
memories.embedding for row 1 = [0.0231, -0.0117, 0.0885, ..., 0.0042]
                                └────────── 1536 numbers ──────────┘
```

### How these tables relate

```
roles (3)
  │  one role, many sessions
  ▼
sessions (4)  ────────────────┐
  │  one session, many turns  │  one session, many memories
  ▼                           ▼
turns (4)                  memories (4)
  │  one turn, many messages
  ▼
messages (11)
  │  one message, many tool calls
  ▼
tool_calls (5)
```

Read every arrow as **"one … has many …"**. That single shape is 90% of relational database design.

### What one row means, in one line each

| Table | One row is… | The question it answers |
|---|---|---|
| `roles` | one agent configuration | *which model, with what settings?* |
| `sessions` | one conversation thread | *what does the user see in the sidebar?* |
| `turns` | one user request, from prompt until the agent stops | *what do we charge for?* |
| `messages` | one API message | *what do we send to the model?* |
| `tool_calls` | one tool invocation | *what did the agent actually do?* |
| `memories` | one durable fact + its vector | *what should survive this conversation?* |

### One request, unfolded through all six tables

This is the whole dataset seen from a single angle. **Session 3** — "Review PR #482" — traced from the
user's click down to the individual tool invocations:

```
roles                 id=1  "Code Reviewer"  model=claude-opus-4-5
  │                         └── reusable config; sessions 1 and 3 both point here
  ▼
sessions              id=3  "Review PR #482"  status=running
  │                         └── what the user sees in their list
  ├──────────────────────────────────────────────────────────┐
  ▼                                                          ▼
turns  id=3  seq=1  status=complete             turns  id=4  seq=2  status=running
  │      cost=0.021500  steps=1  tools=1          │      cost=0.019700  duration=NULL
  ▼                                               ▼
messages                                        messages
  ├ id=7   seq=1  user       source=human        ├ id=10  seq=4  assistant  source=model
  │        "Review PR #482 for security issues"  │        "The diff adds an unsanitized query…"
  │                                              │        stop_reason=tool_use
  ├ id=8   seq=2  assistant  source=model        │          │
  │        "Let me read the diff."               │          ▼
  │        stop_reason=tool_use                  │        tool_calls
  │          │                                   │        └ id=5  grep  success  156ms
  │          ▼                                   │
  │        tool_calls                            └ id=11  seq=5  assistant  status=streaming
  │        └ id=4  read_file  success  41ms               (the model is writing RIGHT NOW)
  │
  └ id=9   seq=3  user       source=tool_result
           (the file contents, fed back to the model)

memories              id=3  session_id=3  kind=message_chunk
                      "PR 482 adds an unsanitized SQL query in the user lookup"
                      └── outlives the conversation; searchable by meaning (Part 16)
```

**Read that picture until it is obvious.** Every query in this tutorial navigates some part of it.

Three things it makes concrete, which trip up almost everyone:

1. **One user request produced two turns.** The user typed once (message 7). The agent read a file, thought,
   ran `grep`, and is still writing. That is *one request* to the user and *two turns* in the data — which
   is why `turns.seq` exists.
2. **Message 9 has `role = 'user'` but no human wrote it.** Tool results are sent back to the model as
   `user` messages — that is the API protocol, not a mistake. Part 18 explains why `source` exists to
   record what really happened.
3. **Message 11 is unfinished.** Its `status` is `streaming` and its text is empty, because the model is
   producing it as you read. A database row can represent work in progress.

### Fields that will look strange, and where they are explained

You will meet several columns in Parts 3–17 that exist for reasons specific to AI agent products. They are
used as ordinary data here; **Part 18 explains why each one exists.**

| Field | Looks strange because… | Explained in |
|---|---|---|
| `messages.role` / `messages.source` | two columns seem to say the same thing | Part 18, field 1 |
| `messages.status` | a row exists before its content does | Part 18, field 2 |
| `messages.seq` | there is already a `created_at` | Part 18, field 3 |
| `messages.stop_reason` | it is just a string from the API | Part 18, field 4 |
| `input_tokens` / `output_tokens` | why store what you could recount? | Part 18, field 5 |
| `turns` (the whole table) | messages already have `session_id` | Part 18, field 6 |
| `sessions.message_count` | it duplicates a `count(*)` | Part 18, field 7 |

If a column ever feels arbitrary while you are learning the SQL, it is not — the reason is waiting in
Part 18. Keep going.

---

## Part 2 — Core vocabulary, and why each term exists

Learn these ten words and the rest of the tutorial reads easily.

### Database

A managed collection of tables, plus the program that guards them. In our case, one database holds all six tables above.

**Why the term exists:** to separate *your data* from *other people's data* on the same server. One PostgreSQL server can run many databases.

### Table

A named collection of rows, all with the same columns. `sessions` is a table.

**Why:** so the system knows the shape of your data in advance. Knowing every row has an `integer` in `id` is what lets an index work at all.

### Row (also: record, tuple)

One entry. Session 1 is a row.

### Column (also: field, attribute)

One named, typed slot in every row. `sessions.title` is a column. Every row has it, and it is always `text`.

**Why:** types catch bugs before they store. You cannot accidentally put `"hello"` in `input_tokens`.

### Schema

The full definition of your tables, columns, types, and rules. Your schema is the six `CREATE TABLE` statements.

**Why:** it is the contract. Application code changes weekly; the schema is the thing that must stay coherent.

*(Confusingly, "schema" in PostgreSQL also means a namespace — like a folder for tables. The default one is called `public`. Both meanings are in common use.)*

### Query

One SQL statement. `SELECT * FROM roles;` is a query.

### Result set

The table a `SELECT` returns. Important idea: **the result of a query is itself a table**. That is why you can feed one query into another (Part 12).

### Primary key

The column that uniquely identifies a row in its table. `sessions.id`.

**Why:** without it you cannot reliably say "update *that* row." Two rows with identical values would be indistinguishable.

### Foreign key

A column holding another table's primary key, declaring a relationship. `messages.session_id` → `sessions.id`.

**Why:** it is how tables connect, and the database *enforces* it. You physically cannot insert a message pointing at session 999. This guarantee is called **referential integrity**, and it is the main reason relational data stays trustworthy over years.

### Index

A separate sorted structure that lets the database jump to matching rows instead of reading all of them.

**Why:** at 11 rows, nothing matters. At 11 million, the difference is 400ms versus 1ms — the difference between an app that feels instant and one that feels broken.

### Transaction

A group of statements that all succeed or all fail together.

**Why:** an agent turn writes 4 tables. Without transactions, a crash between writes 2 and 3 leaves your database in a state your code believes is impossible.

### The one big idea: declarative

This is the mental shift from JavaScript.

```javascript
// JavaScript — you write the STEPS
const result = [];
for (const s of sessions) {
  if (s.status === 'idle') result.push(s.title);
}
```

```sql
-- SQL — you write the GOAL
SELECT title FROM sessions WHERE status = 'idle';
```

You never write the loop. A component called the **query planner** decides how to execute it — which index to use, which table to read first, whether to sort in memory or spill to disk.

**Consequence:** identical SQL can run in 1ms or 10 seconds. You don't control the steps; you influence them through schema, indexes, and statistics. Part 14 teaches you to see what the planner chose.

---

## Part 3 — Reading data: `SELECT`

### The simplest query

```sql
SELECT * FROM roles;
```

**Result — 3 rows:**

| id | slug | name | model | max_tokens | created_at |
|---|---|---|---|---|---|
| 1 | code-reviewer | Code Reviewer | claude-opus-4-5 | 8192 | 2026-07-01 |
| 2 | doc-writer | Doc Writer | claude-sonnet-5 | 4096 | 2026-07-01 |
| 3 | data-analyst | Data Analyst | claude-opus-4-5 | 8192 | 2026-07-15 |

`*` means "every column." Fine for exploring, **never in application code** — it breaks silently when someone adds a column, and it pulls data you don't need over the network.

### Choosing columns

```sql
SELECT id, name, model FROM roles;
```

**Result:**

| id | name | model |
|---|---|---|
| 1 | Code Reviewer | claude-opus-4-5 |
| 2 | Doc Writer | claude-sonnet-5 |
| 3 | Data Analyst | claude-opus-4-5 |

Same rows, fewer columns. **`SELECT` chooses columns; `WHERE` chooses rows.** Keep those two jobs separate in your head.

### Filtering rows: `WHERE`

```sql
SELECT id, title, status FROM sessions WHERE status = 'idle';
```

**Result — 3 of 4 rows:**

| id | title | status |
|---|---|---|
| 1 | Fix failing auth tests | idle |
| 2 | Write README for API | idle |
| 4 | Scratch notes | idle |

Session 3 (`running`) is gone.

### Comparison operators

```sql
SELECT id, title, message_count FROM sessions WHERE message_count > 2;
```

**Result:**

| id | title | message_count |
|---|---|---|
| 1 | Fix failing auth tests | 4 |
| 3 | Review PR #482 | 5 |

| Operator | Meaning |
|---|---|
| `=` | equal |
| `<>` or `!=` | not equal |
| `>` `<` `>=` `<=` | comparisons |
| `BETWEEN a AND b` | inclusive range |
| `IN (a, b, c)` | matches any of |
| `IS NULL` / `IS NOT NULL` | has no value / has a value |
| `LIKE` / `ILIKE` | pattern match (case-sensitive / insensitive) |

### Combining conditions

```sql
SELECT id, seq, role, source
FROM messages
WHERE session_id = 1 AND role = 'assistant';
```

**Result:**

| id | seq | role | source |
|---|---|---|---|
| 2 | 2 | assistant | model |
| 4 | 4 | assistant | model |

`AND` binds tighter than `OR`, so parenthesize when mixing:

```sql
-- messages from session 1 or 2, that are assistant messages
SELECT id, session_id, role FROM messages
WHERE (session_id = 1 OR session_id = 2) AND role = 'assistant';
```

**Result:**

| id | session_id | role |
|---|---|---|
| 2 | 1 | assistant |
| 4 | 1 | assistant |
| 6 | 2 | assistant |

Without the parentheses, `session_id = 1 OR (session_id = 2 AND role = 'assistant')` would also return messages 1 and 3. Very different.

### `IN` — matching a list

```sql
SELECT id, tool_name, status FROM tool_calls
WHERE tool_name IN ('bash', 'write_file');
```

**Result:**

| id | tool_name | status |
|---|---|---|
| 2 | bash | error |
| 3 | write_file | success |

### `LIKE` — pattern matching

```sql
SELECT id, title FROM sessions WHERE title LIKE '%auth%';
```

**Result:**

| id | title |
|---|---|
| 1 | Fix failing auth tests |

`%` = any number of characters, `_` = exactly one character. `ILIKE` ignores case.

A warning that becomes important in Part 10: a leading `%` means **no ordinary index can help**. That is what full-text search exists for (Part 15).

### Sorting: `ORDER BY`

```sql
SELECT id, title, last_activity_at
FROM sessions
ORDER BY last_activity_at DESC;
```

**Result:**

| id | title | last_activity_at |
|---|---|---|
| 3 | Review PR #482 | 2026-07-22 16:48 |
| 4 | Scratch notes | 2026-07-22 11:00 |
| 2 | Write README for API | 2026-07-21 09:15 |
| 1 | Fix failing auth tests | 2026-07-20 14:32 |

`DESC` = descending, `ASC` = ascending (the default, usually omitted).

**Critical rule:** a `SELECT` without `ORDER BY` has **no guaranteed order**, even if the output looks sorted. The order can change the moment the planner changes its mind. Always sort explicitly when order matters.

Sorting by multiple columns:

```sql
SELECT session_id, seq, role FROM messages
ORDER BY session_id ASC, seq DESC;
```

**Result (first 6 rows):**

| session_id | seq | role |
|---|---|---|
| 1 | 4 | assistant |
| 1 | 3 | user |
| 1 | 2 | assistant |
| 1 | 1 | user |
| 2 | 2 | assistant |
| 2 | 1 | user |

Sort by the first column; break ties with the second.

### Limiting: `LIMIT`

```sql
SELECT id, title FROM sessions ORDER BY last_activity_at DESC LIMIT 2;
```

**Result:**

| id | title |
|---|---|
| 3 | Review PR #482 |
| 4 | Scratch notes |

### Computed columns and aliases

```sql
SELECT
  id,
  title,
  message_count,
  total_cost_usd,
  round(total_cost_usd / nullif(message_count, 0), 6) AS cost_per_message
FROM sessions;
```

**Result:**

| id | title | message_count | total_cost_usd | cost_per_message |
|---|---|---|---|---|
| 1 | Fix failing auth tests | 4 | 0.069720 | 0.017430 |
| 2 | Write README for API | 2 | 0.012400 | 0.006200 |
| 3 | Review PR #482 | 5 | 0.041200 | 0.008240 |
| 4 | Scratch notes | 0 | 0.000000 | **NULL** |

Two things happened:

- `AS cost_per_message` gave the computed column a name.
- Session 4 returned `NULL`, not an error. `nullif(message_count, 0)` turned the `0` into `NULL`, and dividing by `NULL` gives `NULL`. Without it, the query would crash with a division-by-zero error. This is the standard guard — you will use it constantly.

### A real query from the product

Filtering on message `status` — remember message 11 is still streaming:

```sql
SELECT id, seq, role, status
FROM messages
WHERE session_id = 3
ORDER BY seq;
```

**Result — all 5:**

| id | seq | role | status |
|---|---|---|---|
| 7 | 1 | user | complete |
| 8 | 2 | assistant | complete |
| 9 | 3 | user | complete |
| 10 | 4 | assistant | complete |
| 11 | 5 | assistant | **streaming** |

But when you rebuild the context to send to the model, you must exclude the half-written one:

```sql
SELECT id, seq, role
FROM messages
WHERE session_id = 3 AND status = 'complete'
ORDER BY seq;
```

**Result — 4 rows:**

| id | seq | role |
|---|---|---|
| 7 | 1 | user |
| 8 | 2 | assistant |
| 9 | 3 | user |
| 10 | 4 | assistant |

Sending message 11 to the API would send a truncated assistant message — the model would try to continue from garbage. **The `status` filter is not optional.**

---

## Part 4 — Creating tables: types and constraints

### `CREATE TABLE`

Here is the actual definition of `sessions`:

```sql
CREATE TABLE sessions (
  id               bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  role_id          bigint      REFERENCES roles(id) ON DELETE SET NULL,
  title            text        NOT NULL DEFAULT 'New session',
  status           text        NOT NULL DEFAULT 'idle'
                     CHECK (status IN ('idle','running','waiting_approval','error','archived')),
  message_count    integer     NOT NULL DEFAULT 0,
  total_cost_usd   numeric(12,6) NOT NULL DEFAULT 0,
  last_activity_at timestamptz NOT NULL DEFAULT now(),
  created_at       timestamptz NOT NULL DEFAULT now()
);
```

Read one line: `role_id bigint REFERENCES roles(id) ON DELETE SET NULL` means — a big integer, which must match an existing `roles.id`, and if that role is deleted, set this to `NULL` rather than deleting the session.

### Data types and why they matter

| Type | Holds | Use for |
|---|---|---|
| `bigint` | whole numbers | IDs, counters |
| `integer` | whole numbers to ~2.1 billion | token counts, durations |
| `text` | any string | titles, content |
| `boolean` | true / false / NULL | flags |
| `timestamptz` | date + time, timezone-aware | **all timestamps** |
| `numeric(12,6)` | exact decimal | **money** |
| `jsonb` | nested JSON, indexable | tool inputs, API payloads |
| `uuid` | random unique ID | client-generated IDs |
| `text[]` | array of text | tags, tool allowlists |
| `vector(1536)` | embedding | semantic search |

**Two rules that will save you real pain:**

**1. Never use floating point for money.**

```sql
SELECT 0.1::real + 0.2::real AS float_result,
       0.1::numeric + 0.2::numeric AS numeric_result;
```

**Result:**

| float_result | numeric_result |
|---|---|
| 0.30000001192092896 | 0.3 |

Now imagine that error compounding across a million API-cost rows. Use `numeric`.

**2. Always use `timestamptz`, never `timestamp`.**

`timestamptz` stores an absolute moment in time. Plain `timestamp` stores a wall-clock reading with no record of which timezone produced it — information you can never recover once your users span more than one zone.

### Constraints — rules the database enforces

**Why they exist:** your application code has bugs. A constraint is the only guarantee that survives them.

| Constraint | Meaning |
|---|---|
| `NOT NULL` | must have a value |
| `UNIQUE` | no duplicates in this column |
| `PRIMARY KEY` | `NOT NULL` + `UNIQUE`, one per table |
| `REFERENCES` | foreign key — must point at a real row |
| `CHECK (...)` | any boolean rule you write |
| `DEFAULT` | value used when none is given |

Watch a `CHECK` do its job:

```sql
INSERT INTO sessions (title, status) VALUES ('Test', 'sleeping');
```

**Result:**

```
ERROR:  new row for relation "sessions" violates check constraint "sessions_status_check"
DETAIL:  Failing row contains (5, null, Test, sleeping, 0, 0.000000, ...).
```

**Nothing was written.** A typo in your application code became an immediate loud error instead of a mysterious row that breaks a UI filter three weeks from now.

And the foreign key:

```sql
INSERT INTO messages (session_id, seq, role, source, content, text_content)
VALUES (999, 1, 'user', 'human', '[]'::jsonb, 'test');
```

**Result:**

```
ERROR:  insert or update on table "messages" violates foreign key constraint
        "messages_session_id_fkey"
DETAIL:  Key (session_id)=(999) is not present in table "sessions".
```

Session 999 does not exist, so the message cannot exist. **This guarantee is the whole point of a relational database.**

### Auto-incrementing IDs

```sql
id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY   -- modern standard
id bigserial PRIMARY KEY                              -- older shorthand, still everywhere
```

Both auto-generate `1, 2, 3, ...`. Recognize both; prefer the first in new code.

### Changing a table

```sql
ALTER TABLE sessions ADD COLUMN working_dir text;
```

**`sessions` after — a new column, `NULL` in every existing row:**

| id | title | status | working_dir |
|---|---|---|---|
| 1 | Fix failing auth tests | idle | NULL |
| 2 | Write README for API | idle | NULL |
| 3 | Review PR #482 | running | NULL |
| 4 | Scratch notes | idle | NULL |

Other forms:

```sql
ALTER TABLE sessions DROP COLUMN working_dir;
ALTER TABLE sessions RENAME COLUMN title TO name;
ALTER TABLE sessions ALTER COLUMN title SET DEFAULT 'Untitled';
```

---

## Part 5 — Writing data

> **About the data in this part.** Every example below starts from the Part 1 dataset and shows the table
> before and after. The writes are *not* cumulative — each example assumes the original 3 roles, 4 sessions,
> 11 messages, and 5 tool calls. So when one example inserts role 4 and a later one inserts session 5, both
> are counting from the same baseline. Parts 6 onward return to the untouched Part 1 data.

### `INSERT`

```sql
INSERT INTO roles (slug, name, model, max_tokens)
VALUES ('test-writer', 'Test Writer', 'claude-sonnet-5', 4096);
```

**`roles` before — 3 rows:**

| id | slug | name | model |
|---|---|---|---|
| 1 | code-reviewer | Code Reviewer | claude-opus-4-5 |
| 2 | doc-writer | Doc Writer | claude-sonnet-5 |
| 3 | data-analyst | Data Analyst | claude-opus-4-5 |

**`roles` after — 4 rows:**

| id | slug | name | model |
|---|---|---|---|
| 1 | code-reviewer | Code Reviewer | claude-opus-4-5 |
| 2 | doc-writer | Doc Writer | claude-sonnet-5 |
| 3 | data-analyst | Data Analyst | claude-opus-4-5 |
| **4** | **test-writer** | **Test Writer** | **claude-sonnet-5** |

You never supplied `id` — the `IDENTITY` column generated `4`. You never supplied `created_at` — the `DEFAULT now()` filled it.

### Inserting many rows at once

```sql
INSERT INTO tool_calls (session_id, turn_id, message_id, tool_use_id, tool_name, status)
VALUES
  (3, 4, 10, 'toolu_01F1Xy', 'read_file', 'pending'),
  (3, 4, 10, 'toolu_01G2Zw', 'grep',      'pending');
```

**Result:** `INSERT 0 2`

One statement, two rows. This is **dramatically** faster than two separate statements — each statement costs a network round trip and a transaction. When writing 1000 rows, this is the difference between 8 seconds and 80 milliseconds.

### `RETURNING` — get generated values back

```sql
INSERT INTO sessions (role_id, title)
VALUES (3, 'Analyze token usage')
RETURNING id, status, created_at;
```

**Result:**

| id | status | created_at |
|---|---|---|
| 5 | idle | 2026-07-25 10:04:11+00 |

This saves a round trip: you inserted and read back the generated `id` in one query. You need that `id` immediately to insert the first message. `RETURNING` works on `UPDATE` and `DELETE` too.

### `UPDATE`

```sql
UPDATE sessions
SET status = 'archived', last_activity_at = now()
WHERE id = 2;
```

**`sessions` before:**

| id | title | status | last_activity_at |
|---|---|---|---|
| 1 | Fix failing auth tests | idle | 2026-07-20 14:32 |
| 2 | Write README for API | **idle** | **2026-07-21 09:15** |
| 3 | Review PR #482 | running | 2026-07-22 16:48 |
| 4 | Scratch notes | idle | 2026-07-22 11:00 |

**`sessions` after:**

| id | title | status | last_activity_at |
|---|---|---|---|
| 1 | Fix failing auth tests | idle | 2026-07-20 14:32 |
| 2 | Write README for API | **archived** | **2026-07-25 10:07** |
| 3 | Review PR #482 | running | 2026-07-22 16:48 |
| 4 | Scratch notes | idle | 2026-07-22 11:00 |

Result message: `UPDATE 1` — one row changed.

### Updating using existing values

```sql
UPDATE sessions
SET message_count = message_count + 1,
    total_cost_usd = total_cost_usd + 0.0031
WHERE id = 1;
```

**`sessions` row 1 before → after:**

| | message_count | total_cost_usd |
|---|---|---|
| before | 4 | 0.069720 |
| after | **5** | **0.072820** |

The right side reads the current value. This is how you maintain running counters.

### `DELETE`

```sql
DELETE FROM tool_calls WHERE status = 'error';
```

**`tool_calls` before — 5 rows:**

| id | tool_name | status |
|---|---|---|
| 1 | read_file | success |
| 2 | **bash** | **error** |
| 3 | write_file | success |
| 4 | read_file | success |
| 5 | grep | success |

**After — 4 rows:**

| id | tool_name | status |
|---|---|---|
| 1 | read_file | success |
| 3 | write_file | success |
| 4 | read_file | success |
| 5 | grep | success |

`DELETE 1`. Note `id = 2` is gone forever and will never be reused.

### The most expensive mistake in SQL

```sql
UPDATE sessions SET status = 'archived';   -- no WHERE
```

**Result:** `UPDATE 4` — **every session archived.** There is no undo.

```sql
DELETE FROM messages;   -- no WHERE
```

**Result:** `DELETE 11` — the table is empty.

**The habit that prevents this:** write it as a `SELECT` first.

```sql
-- 1. check
SELECT id, title, status FROM sessions WHERE last_activity_at < '2026-07-21';
```

| id | title | status |
|---|---|---|
| 1 | Fix failing auth tests | idle |

```sql
-- 2. exactly the rows you meant? now swap SELECT for UPDATE
UPDATE sessions SET status = 'archived' WHERE last_activity_at < '2026-07-21';
```

### Cascading deletes in action

Recall `messages.session_id REFERENCES sessions(id) ON DELETE CASCADE`.

```sql
DELETE FROM sessions WHERE id = 1;
```

**Result:** `DELETE 1` — but look at what actually happened:

| Table | Before | After | Why |
|---|---|---|---|
| `sessions` | 4 rows | 3 rows | the row you deleted |
| `turns` | 4 rows | 3 rows | turn 1 cascaded |
| `messages` | 11 rows | 7 rows | messages 1–4 cascaded |
| `tool_calls` | 5 rows | 2 rows | tool calls 1–3 cascaded |
| `memories` | 4 rows | 2 rows | memories 1–2 cascaded |

**One `DELETE` removed 13 rows across 5 tables.** The database walked the foreign keys for you. This is `ON DELETE CASCADE` — powerful, and worth understanding *before* you run it on production.

---

## Part 6 — Keys and relationships

### Primary key

```sql
id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY
```

Uniquely identifies a row. Guarantees `NOT NULL` and `UNIQUE`, and automatically creates an index.

**Why it must exist:** without it, `UPDATE ... WHERE title = 'Scratch notes'` might hit three rows. You would have no way to address one specific row.

### Foreign key

```sql
session_id bigint NOT NULL REFERENCES sessions(id) ON DELETE CASCADE
```

Declares "this value must exist in `sessions.id`." The database enforces it on every insert and update.

### `ON DELETE` behavior — a deliberate design decision

| Option | Behavior | Where we use it, and why |
|---|---|---|
| `CASCADE` | delete children too | `messages → sessions`. A message without its session is meaningless. |
| `SET NULL` | keep children, null the link | `sessions → roles`. Deleting a role must not destroy conversation history. |
| `RESTRICT` | refuse to delete the parent | when children must be handled explicitly first |

Watch `SET NULL`:

```sql
DELETE FROM roles WHERE id = 2;   -- the Doc Writer
```

**`sessions` after:**

| id | role_id | title |
|---|---|---|
| 1 | 1 | Fix failing auth tests |
| 2 | **NULL** | Write README for API |
| 3 | 1 | Review PR #482 |
| 4 | NULL | Scratch notes |

Session 2 survived. Its `role_id` became `NULL`. That is exactly the behavior a user expects when they delete an agent config.

### The three relationship shapes

**One-to-many** — the common case. The foreign key lives on the **many** side.

```
sessions (one) ──< messages (many)
```

Why `session_id` is on `messages` and not the reverse: a column holds one value. `messages.session_id` holds one session — correct. A hypothetical `sessions.message_ids` would need to hold five — that requires an array or a separate table, and loses foreign-key enforcement.

**Many-to-many** — needs a third table.

```sql
CREATE TABLE session_tags (
  session_id bigint NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
  tag        text   NOT NULL,
  PRIMARY KEY (session_id, tag)
);

INSERT INTO session_tags VALUES (1,'bug'), (1,'auth'), (3,'security'), (3,'bug');
```

**`session_tags`:**

| session_id | tag |
|---|---|
| 1 | bug |
| 1 | auth |
| 3 | security |
| 3 | bug |

One session has many tags; one tag covers many sessions. The composite `PRIMARY KEY (session_id, tag)` prevents duplicate pairs — you cannot tag session 1 with `bug` twice.

**One-to-one** — rarer, and there is a neat trick to it. Suppose each session may have **at most one**
AI-generated summary, used to compress long conversations (Part 18 explains why this exists):

```sql
CREATE TABLE session_summaries (
  session_id  bigint PRIMARY KEY REFERENCES sessions(id) ON DELETE CASCADE,
  summary     text   NOT NULL,
  up_to_seq   integer NOT NULL,     -- how far the summary covers
  created_at  timestamptz NOT NULL DEFAULT now()
);

INSERT INTO session_summaries (session_id, summary, up_to_seq)
VALUES (1, 'Diagnosed auth test failure: exp claim in ms instead of seconds', 2);
```

**`session_summaries`:**

| session_id | summary | up_to_seq |
|---|---|---|
| 1 | Diagnosed auth test failure: exp claim in ms instead of seconds | 2 |

**The trick:** `session_id` is *both* the primary key *and* the foreign key. Because a primary key is
unique, this makes "at most one summary per session" impossible to violate — no separate `UNIQUE`
constraint needed, and no `id` column that serves no purpose.

```
sessions (one) ──── session_summaries (zero or one)
         session_id is the PK here ────┘
```

Use a one-to-one table when a group of columns is **optional or rarely read**. Putting `summary` directly
on `sessions` would mean every sidebar query drags a large text field it does not display.

**A note on chains.** Our schema stacks one-to-many three deep:

```
sessions ──< turns ──< messages ──< tool_calls
```

Each `──<` is an ordinary one-to-many. Nothing special happens because they are chained — but it does mean
a message is reachable from a session by two routes (directly via `session_id`, or through `turn_id`). Both
columns exist on `messages` on purpose: `session_id` for "show me this conversation" and `turn_id` for
"these messages belong together" (Part 18, field 6).

### Normalization — store each fact once

Suppose you had stored the role name directly on each session:

| id | role_name | title |
|---|---|---|
| 1 | Code Reviewer | Fix failing auth tests |
| 3 | Code Reviewer | Review PR #482 |

Now rename the role to "Senior Reviewer." You must update **every** session row. Miss one and your data now disagrees with itself — and there is no way for the database to tell which copy is right.

Storing it once in `roles` and joining to read it means the rename touches exactly one row. That is normalization.

---

## Part 7 — `JOIN`

A join reads columns from two tables in one query, connected by a relationship.

### Why you need it

Session 1 stores `role_id = 1`. To display "Code Reviewer" you need the `roles` table too.

The naive approach — one query for sessions, then a query per session for its role — is the **N+1 problem**: 1 + 4 = 5 queries for 4 sessions, 201 for 200. Each has network latency. This is the single most common performance mistake front-end developers make when moving to backend work, and joins are the fix.

### `INNER JOIN` — only matching rows

```sql
SELECT
  s.id,
  s.title,
  r.name  AS role_name,
  r.model
FROM sessions s
INNER JOIN roles r ON r.id = s.role_id
ORDER BY s.id;
```

**Result — 3 rows, not 4:**

| id | title | role_name | model |
|---|---|---|---|
| 1 | Fix failing auth tests | Code Reviewer | claude-opus-4-5 |
| 2 | Write README for API | Doc Writer | claude-sonnet-5 |
| 3 | Review PR #482 | Code Reviewer | claude-opus-4-5 |

**Session 4 vanished.** Its `role_id` is `NULL`, so it matches no role, so `INNER JOIN` drops it. If this were your session list UI, a session would silently disappear from the user's screen. This is a real bug that ships regularly.

Also note: role 3 (Data Analyst) does not appear either — it has no sessions.

`s` and `r` are **table aliases**. Essential once you have three or more tables.

### `LEFT JOIN` — keep everything on the left

```sql
SELECT
  s.id,
  s.title,
  r.name AS role_name
FROM sessions s
LEFT JOIN roles r ON r.id = s.role_id
ORDER BY s.id;
```

**Result — all 4 rows:**

| id | title | role_name |
|---|---|---|
| 1 | Fix failing auth tests | Code Reviewer |
| 2 | Write README for API | Doc Writer |
| 3 | Review PR #482 | Code Reviewer |
| 4 | Scratch notes | **NULL** |

Session 4 is present, with `NULL` where the role would be.

**The rule:** if the right side is optional, use `LEFT JOIN`. A session might have no role. A message might have no tool calls. Use `LEFT JOIN` for both.

### Joining the other direction

```sql
SELECT r.name, s.title
FROM roles r
LEFT JOIN sessions s ON s.role_id = r.id
ORDER BY r.id;
```

**Result:**

| name | title |
|---|---|
| Code Reviewer | Fix failing auth tests |
| Code Reviewer | Review PR #482 |
| Doc Writer | Write README for API |
| Data Analyst | **NULL** |

Now the *role* is on the left, so Data Analyst appears despite having no sessions. Note Code Reviewer appears **twice** — once per matching session. Joins multiply rows on the "many" side. Remember this for Part 8.

### Joining three tables

```sql
SELECT
  s.title       AS session,
  m.seq,
  m.role,
  tc.tool_name,
  tc.status
FROM sessions s
JOIN messages m       ON m.session_id = s.id
LEFT JOIN tool_calls tc ON tc.message_id = m.id
WHERE s.id = 1
ORDER BY m.seq, tc.id;
```

**Result — 5 rows from 4 messages:**

| session | seq | role | tool_name | status |
|---|---|---|---|---|
| Fix failing auth tests | 1 | user | NULL | NULL |
| Fix failing auth tests | 2 | assistant | read_file | success |
| Fix failing auth tests | 2 | assistant | bash | error |
| Fix failing auth tests | 3 | user | NULL | NULL |
| Fix failing auth tests | 4 | assistant | write_file | success |

Study this result carefully — it explains everything about joins:

- **Message 2 appears twice** because it has two tool calls. The join duplicated it.
- **Messages 1 and 3 appear once with `NULL`s** because `LEFT JOIN` kept them.
- 4 messages became 5 rows.

That row multiplication is the source of the bug in Part 8.

### Joining four tables — the full hierarchy

This is the Part 1 diagram, written as SQL. It walks the entire chain
`sessions → turns → messages → tool_calls` for session 3:

```sql
SELECT
  s.title        AS session,
  t.seq          AS turn_seq,
  t.status       AS turn_status,
  m.seq          AS msg_seq,
  m.role,
  m.source,
  tc.tool_name
FROM sessions s
JOIN turns          t  ON t.session_id  = s.id
JOIN messages       m  ON m.turn_id     = t.id
LEFT JOIN tool_calls tc ON tc.message_id = m.id
WHERE s.id = 3
ORDER BY t.seq, m.seq;
```

**Result — 5 rows:**

| session | turn_seq | turn_status | msg_seq | role | source | tool_name |
|---|---|---|---|---|---|---|
| Review PR #482 | 1 | complete | 1 | user | human | NULL |
| Review PR #482 | 1 | complete | 2 | assistant | model | read_file |
| Review PR #482 | 1 | complete | 3 | user | tool_result | NULL |
| Review PR #482 | 2 | running | 4 | assistant | model | grep |
| Review PR #482 | 2 | running | 5 | assistant | model | NULL |

Compare this table to the "One request, unfolded" diagram in Part 1 — **they are the same information.**
The diagram shows the shape; this query flattens it into rows.

Three observations worth internalizing:

- **`JOIN` for `turns` and `messages`, `LEFT JOIN` for `tool_calls`.** Every message belongs to a turn, so an
  inner join loses nothing. Most messages have no tool calls, so an inner join there would drop rows 1, 3,
  and 5. **Match the join type to whether the relationship is guaranteed.**
- **`turn_status` repeats down the rows.** Turn 2 is `running`, so both of its messages show it. That is
  normal — the "one" side's values duplicate across the "many" side.
- **The last row has a `NULL` tool and belongs to a `streaming` message.** The join happily represents
  work that is still in progress.

> Each `JOIN` you add multiplies rows by the "many" side. Four tables joined carelessly can turn 11 rows
> into thousands. This is why Part 8's aggregation bug exists, and why `EXPLAIN` (Part 14) matters.

### The `WHERE` vs `ON` trap

This one catches nearly everyone once. Find every session with its `bash` calls, keeping sessions that have none:

```sql
-- WRONG
SELECT s.id, s.title, tc.tool_name
FROM sessions s
LEFT JOIN tool_calls tc ON tc.session_id = s.id
WHERE tc.tool_name = 'bash';
```

**Result — 1 row:**

| id | title | tool_name |
|---|---|---|
| 1 | Fix failing auth tests | bash |

Sessions 2, 3, 4 disappeared. Why? The `LEFT JOIN` produced `NULL` rows for them, then `WHERE tc.tool_name = 'bash'` evaluated `NULL = 'bash'`, which is not true, so those rows were filtered out. **Your `LEFT JOIN` silently became an `INNER JOIN`.**

```sql
-- RIGHT
SELECT s.id, s.title, tc.tool_name
FROM sessions s
LEFT JOIN tool_calls tc ON tc.session_id = s.id AND tc.tool_name = 'bash';
```

**Result — 4 rows:**

| id | title | tool_name |
|---|---|---|
| 1 | Fix failing auth tests | bash |
| 2 | Write README for API | NULL |
| 3 | Review PR #482 | NULL |
| 4 | Scratch notes | NULL |

**The rule:** conditions on the **optional** table go in `ON`. Conditions on the **required** table go in `WHERE`.

### Join types summary

| Type | Keeps | Our example |
|---|---|---|
| `INNER JOIN` | rows matching in both | drops session 4 |
| `LEFT JOIN` | all left rows + matches | keeps session 4 |
| `RIGHT JOIN` | all right rows + matches | rare — just flip the tables |
| `FULL OUTER JOIN` | everything from both sides | used in hybrid search, Part 16 |

---

## Part 8 — Aggregation

Aggregation collapses many rows into a summary.

### Aggregate functions

```sql
SELECT
  count(*)            AS total_messages,
  count(model)        AS rows_with_model,
  sum(input_tokens)   AS total_input,
  sum(output_tokens)  AS total_output,
  round(avg(input_tokens)) AS avg_input,
  max(output_tokens)  AS largest_output
FROM messages;
```

**Result — 11 rows become 1:**

| total_messages | rows_with_model | total_input | total_output | avg_input | largest_output |
|---|---|---|---|---|---|
| 11 | 6 | 9045 | 1518 | 822 | 421 |

Check the numbers yourself against the dataset:
- 11 messages total ✓
- 6 have a `model` (messages 2, 4, 6, 8, 10, 11) — the other 5 are user/tool_result rows with `NULL` model ✓
- input: 1482 + 2913 + 1200 + 1850 + 1600 = 9045 ✓

**The `count(*)` vs `count(column)` distinction is important:** `count(*)` counts rows; `count(column)` counts rows where that column is not `NULL`. Same for `sum` and `avg` — they skip `NULL`s entirely.

### `GROUP BY`

```sql
SELECT
  session_id,
  count(*)          AS messages,
  sum(input_tokens) AS input_tokens
FROM messages
GROUP BY session_id
ORDER BY session_id;
```

**Result — one row per session:**

| session_id | messages | input_tokens |
|---|---|---|
| 1 | 4 | 4395 |
| 2 | 2 | 1200 |
| 3 | 5 | 3450 |

Session 4 is absent — it has no messages, so there is no row to group.

**The rule:** every column in `SELECT` must be either in `GROUP BY` or inside an aggregate function.

```sql
SELECT session_id, text_content, count(*) FROM messages GROUP BY session_id;
```

```
ERROR:  column "messages.text_content" must appear in the GROUP BY clause
        or be used in an aggregate function
```

This makes sense once you picture it: session 1's four rows collapsed into one. Which of the four `text_content` values should it show? The database refuses to guess.

### Grouping by two columns

```sql
SELECT
  session_id, role,
  count(*) AS n,
  sum(output_tokens) AS out_tokens
FROM messages
GROUP BY session_id, role
ORDER BY session_id, role;
```

**Result:**

| session_id | role | n | out_tokens |
|---|---|---|---|
| 1 | assistant | 2 | 708 |
| 1 | user | 2 | 0 |
| 2 | assistant | 1 | 380 |
| 2 | user | 1 | 0 |
| 3 | assistant | 3 | 430 |
| 3 | user | 2 | 0 |

One row per unique **combination**.

### `HAVING` — filtering groups

```sql
SELECT session_id, count(*) AS messages
FROM messages
WHERE status = 'complete'      -- filters ROWS, before grouping
GROUP BY session_id
HAVING count(*) >= 4           -- filters GROUPS, after aggregating
ORDER BY session_id;
```

**Result:**

| session_id | messages |
|---|---|
| 1 | 4 |
| 3 | 4 |

Session 3 shows 4, not 5 — the `WHERE` removed the streaming message 11 *before* counting. Session 2 (2 messages) failed the `HAVING`.

**`WHERE` runs before grouping and cannot see aggregates. `HAVING` runs after and can.** This is the most common confusion in this part.

### The order of evaluation

Memorize this. It resolves most "why can't I do that here" questions:

```
FROM → JOIN → WHERE → GROUP BY → HAVING → SELECT → ORDER BY → LIMIT
```

`SELECT` runs near the *end*, which is why an alias you define there is unavailable in `WHERE`, but **is** available in `ORDER BY`:

```sql
SELECT session_id, sum(input_tokens) AS total
FROM messages
GROUP BY session_id
ORDER BY total DESC;      -- works: ORDER BY runs after SELECT
```

| session_id | total |
|---|---|
| 1 | 4395 |
| 3 | 3450 |
| 2 | 1200 |

### `FILTER` — counting different things at once

```sql
SELECT
  session_id,
  count(*)                                       AS total,
  count(*) FILTER (WHERE role = 'user')          AS user_msgs,
  count(*) FILTER (WHERE role = 'assistant')     AS assistant_msgs,
  count(*) FILTER (WHERE source = 'tool_result') AS tool_results
FROM messages
GROUP BY session_id
ORDER BY session_id;
```

**Result:**

| session_id | total | user_msgs | assistant_msgs | tool_results |
|---|---|---|---|---|
| 1 | 4 | 2 | 2 | 1 |
| 2 | 2 | 1 | 1 | 0 |
| 3 | 5 | 2 | 3 | 1 |

This pivots rows into columns in a single pass. Note session 1: 2 user messages, but 1 of them is a `tool_result` — the `role`/`source` distinction made visible.

### Tool reliability — a real product query

```sql
SELECT
  tool_name,
  count(*)                                   AS calls,
  count(*) FILTER (WHERE status = 'success') AS ok,
  count(*) FILTER (WHERE status = 'error')   AS failed,
  round(avg(duration_ms))                    AS avg_ms,
  max(duration_ms)                           AS max_ms
FROM tool_calls
GROUP BY tool_name
ORDER BY calls DESC, tool_name;
```

**Result:**

| tool_name | calls | ok | failed | avg_ms | max_ms |
|---|---|---|---|---|---|
| read_file | 2 | 2 | 0 | 38 | 41 |
| bash | 1 | 0 | 1 | 8421 | 8421 |
| grep | 1 | 1 | 0 | 156 | 156 |
| write_file | 1 | 1 | 0 | 22 | 22 |

At real scale, this is your tool health dashboard. `bash` is 200× slower than the file tools — worth knowing.

### The double-counting trap

**This is the most important bug in this entire tutorial.**

You want, per session: the message count and total input tokens. You also want tool information, so you join `tool_calls`:

```sql
-- WRONG
SELECT
  s.id,
  count(m.id)          AS messages,
  sum(m.input_tokens)  AS input_tokens
FROM sessions s
JOIN messages m    ON m.session_id = s.id
JOIN tool_calls tc ON tc.message_id = m.id
GROUP BY s.id
ORDER BY s.id;
```

**Result — wrong:**

| id | messages | input_tokens |
|---|---|---|
| 1 | 3 | **5877** |
| 3 | 2 | 3450 |

The true value for session 1 is 4 messages and 4395 tokens. Why 5877?

Recall the join output from Part 7: **message 2 has two tool calls, so the join duplicated it.** Session 1's rows after the join are:

| message | input_tokens | reason |
|---|---|---|
| 2 | 1482 | tool call 1 (read_file) |
| 2 | 1482 | tool call 2 (bash) — **duplicate** |
| 4 | 2913 | tool call 3 (write_file) |

1482 + 1482 + 2913 = **5877**. The extra 1482 is message 2 counted twice.

Sessions 2 and 4 vanished entirely — `INNER JOIN` dropped them for having no tool calls.

**The fix: aggregate separately, then join the summaries.**

```sql
-- RIGHT
SELECT
  s.id,
  s.title,
  coalesce(msg.messages, 0)   AS messages,
  coalesce(msg.input_tokens, 0) AS input_tokens,
  coalesce(tool.tool_calls, 0)  AS tool_calls
FROM sessions s
LEFT JOIN (
  SELECT session_id, count(*) AS messages, sum(input_tokens) AS input_tokens
  FROM messages GROUP BY session_id
) msg ON msg.session_id = s.id
LEFT JOIN (
  SELECT session_id, count(*) AS tool_calls
  FROM tool_calls GROUP BY session_id
) tool ON tool.session_id = s.id
ORDER BY s.id;
```

**Result — correct:**

| id | title | messages | input_tokens | tool_calls |
|---|---|---|---|---|
| 1 | Fix failing auth tests | 4 | 4395 | 3 |
| 2 | Write README for API | 2 | 1200 | 0 |
| 3 | Review PR #482 | 5 | 3450 | 2 |
| 4 | Scratch notes | 0 | 0 | 0 |

Every number is now right, and all 4 sessions are present. `coalesce(x, 0)` converts the `NULL`s from unmatched `LEFT JOIN`s into zeros.

**The lesson:** never aggregate across two different one-to-many relationships in a single join. Aggregate each independently, then combine.

### Choosing the level to aggregate

The same 11 messages produce different — and equally correct — answers depending on which level of the
hierarchy you group by. This is worth seeing explicitly, because "the number is wrong" is usually "the
number is right, at a level you did not mean."

```
messages (11 rows)  ──group by turn──►  turns (4 rows)  ──group by session──►  sessions (4 rows)
```

**Level 1 — group messages by turn:**

```sql
SELECT t.id AS turn, t.session_id, t.seq,
       count(m.id)            AS messages,
       sum(m.input_tokens)    AS tok_in,
       sum(m.output_tokens)   AS tok_out,
       t.cost_usd
FROM   turns t
LEFT   JOIN messages m ON m.turn_id = t.id
GROUP  BY t.id, t.session_id, t.seq, t.cost_usd
ORDER  BY t.id;
```

| turn | session_id | seq | messages | tok_in | tok_out | cost_usd |
|---|---|---|---|---|---|---|
| 1 | 1 | 1 | 4 | 4395 | 708 | 0.069720 |
| 2 | 2 | 1 | 2 | 1200 | 380 | 0.012400 |
| 3 | 3 | 1 | 3 | 1850 | 240 | 0.021500 |
| 4 | 3 | 2 | 2 | 1600 | 190 | 0.019700 |

**Now compare `tok_in` and `tok_out` to the `turns` table printed in Part 1 — they match exactly.** The
stored `input_tokens` on `turns` is the sum of its messages. You just verified a denormalized column
against its source, which is a genuinely useful thing to do in production.

**Level 2 — group turns by session:**

```sql
SELECT s.id, s.title,
       count(t.id)                      AS turns,
       coalesce(sum(t.cost_usd), 0)     AS cost,
       s.total_cost_usd                 AS stored_cost
FROM   sessions s
LEFT   JOIN turns t ON t.session_id = s.id
GROUP  BY s.id, s.title, s.total_cost_usd
ORDER  BY s.id;
```

| id | title | turns | cost | stored_cost |
|---|---|---|---|---|
| 1 | Fix failing auth tests | 1 | 0.069720 | 0.069720 |
| 2 | Write README for API | 1 | 0.012400 | 0.012400 |
| 3 | Review PR #482 | **2** | 0.041200 | 0.041200 |
| 4 | Scratch notes | **0** | 0.000000 | 0.000000 |

`cost` and `stored_cost` agree on every row. If they ever disagreed, you would have found a bug in a write
path — which is exactly why writing this query occasionally is worth the effort.

**The three levels answer three different questions:**

| Group by | Answers | Used by |
|---|---|---|
| turn | *how much did this one request cost?* | the "this response cost $0.02" label |
| session | *how much has this conversation cost?* | the sidebar |
| user / day | *what do we invoice?* | billing |

Session 3 is the row that makes the distinction real: **2 turns, 5 messages, 1 user request.** Group by the
wrong level and you either double-charge or under-charge.

> **The habit to build:** before writing `GROUP BY`, say out loud what one row of the result should
> represent. "One row per turn." "One row per session." If you cannot finish that sentence, the query is
> not ready to write.

---

## Part 9 — `NULL`

`NULL` means **unknown**. It is not zero, not empty string, not false.

### Why comparisons with `NULL` behave strangely

```sql
SELECT
  NULL = NULL     AS eq,
  NULL <> 'x'     AS neq,
  5 + NULL        AS math,
  'abc' || NULL   AS concat;
```

**Result:**

| eq | neq | math | concat |
|---|---|---|---|
| NULL | NULL | NULL | NULL |

Every one is `NULL`, not `true` or `false`. The logic: "is an unknown value equal to another unknown value?" The honest answer is *unknown*.

Since `WHERE` only keeps rows where the condition is `true`, and `NULL` is not `true`, those rows are dropped.

### Testing for `NULL`

```sql
SELECT id, title, role_id FROM sessions WHERE role_id IS NULL;
```

| id | title | role_id |
|---|---|---|
| 4 | Scratch notes | NULL |

```sql
SELECT id, title FROM sessions WHERE role_id IS NOT NULL;
```

| id | title |
|---|---|
| 1 | Fix failing auth tests |
| 2 | Write README for API |
| 3 | Review PR #482 |

### The trap: `<>` excludes `NULL`s

```sql
SELECT id, title, role_id FROM sessions WHERE role_id <> 1;
```

**Result:**

| id | title | role_id |
|---|---|---|
| 2 | Write README for API | 2 |

You probably expected session 4 too — its `role_id` is certainly not 1. But `NULL <> 1` evaluates to `NULL`, not `true`, so the row is dropped.

```sql
SELECT id, title, role_id FROM sessions WHERE role_id IS DISTINCT FROM 1;
```

**Result:**

| id | title | role_id |
|---|---|---|
| 2 | Write README for API | 2 |
| 4 | Scratch notes | NULL |

`IS DISTINCT FROM` is `<>` that treats `NULL` as a comparable value. Reach for it whenever a nullable column is involved.

### Handling `NULL` in output

```sql
SELECT
  s.id,
  coalesce(r.name, 'No role')  AS role_name,
  nullif(s.message_count, 0)   AS messages_or_null
FROM sessions s
LEFT JOIN roles r ON r.id = s.role_id
ORDER BY s.id;
```

**Result:**

| id | role_name | messages_or_null |
|---|---|---|
| 1 | Code Reviewer | 4 |
| 2 | Doc Writer | 2 |
| 3 | Code Reviewer | 5 |
| 4 | **No role** | **NULL** |

- `coalesce(a, b, c)` returns the first non-`NULL` argument.
- `nullif(a, b)` returns `NULL` if `a = b`, otherwise `a`. Its main use is guarding division, as in Part 3.

### `NULL` from empty aggregates

```sql
SELECT sum(input_tokens) AS total FROM messages WHERE session_id = 4;
```

**Result:**

| total |
|---|
| NULL |

Not `0` — **`NULL`**. `sum()` over zero rows has nothing to add. If your code does `total.toFixed(2)` on that, it crashes.

```sql
SELECT coalesce(sum(input_tokens), 0) AS total FROM messages WHERE session_id = 4;
```

| total |
|---|
| 0 |

**Wrap aggregates in `coalesce` whenever a number is required.**

### Sorting with `NULL`s

```sql
SELECT id, title, role_id FROM sessions ORDER BY role_id;
```

| id | title | role_id |
|---|---|---|
| 1 | Fix failing auth tests | 1 |
| 3 | Review PR #482 | 1 |
| 2 | Write README for API | 2 |
| 4 | Scratch notes | NULL |

In PostgreSQL, `NULL`s sort **last** in `ASC` and **first** in `DESC`. Control it explicitly:

```sql
SELECT id, title, role_id FROM sessions ORDER BY role_id DESC NULLS LAST;
```

| id | title | role_id |
|---|---|---|
| 2 | Write README for API | 2 |
| 1 | Fix failing auth tests | 1 |
| 3 | Review PR #482 | 1 |
| 4 | Scratch notes | NULL |

### `NOT IN` with `NULL` — a silent disaster

```sql
SELECT id, title FROM sessions
WHERE role_id NOT IN (SELECT role_id FROM sessions WHERE status = 'running');
```

The subquery returns `{1}` here — but if any session had a `NULL` role_id in that subquery, the whole `NOT IN` would return **zero rows**, always. Because "is 1 not in {1, unknown}?" is unknown.

**Always use `NOT EXISTS` instead:**

```sql
SELECT s.id, s.title FROM sessions s
WHERE NOT EXISTS (
  SELECT 1 FROM messages m WHERE m.session_id = s.id
);
```

**Result:**

| id | title |
|---|---|
| 4 | Scratch notes |

`NOT EXISTS` is `NULL`-safe and usually faster.

---

## Part 10 — Indexes

### The problem

With 11 messages, this is instant:

```sql
SELECT * FROM messages WHERE session_id = 3 ORDER BY seq;
```

The database reads all 11 rows and keeps 5. Fine.

Now imagine 5,000,000 messages. The same query reads **five million rows** to find five. That is a **sequential scan** — and it is why apps that felt fast in development crawl in production.

### What an index is

A separate, sorted structure that maps values to row locations. Conceptually, an index on `messages.session_id`:

```
session_id → row locations
    1      → [row 1, row 2, row 3, row 4]
    2      → [row 5, row 6]
    3      → [row 7, row 8, row 9, row 10, row 11]
```

Now `WHERE session_id = 3` jumps straight to five locations. It never touches sessions 1 or 2.

The book analogy is exact: finding "photosynthesis" by reading a 900-page textbook cover to cover, versus using the index at the back.

### Creating indexes

```sql
CREATE INDEX idx_messages_session_seq ON messages (session_id, seq);
```

**Result:** `CREATE INDEX`

Nothing about your data changed. A new structure now exists alongside the table.

### Seeing the difference

Load 2,000,000 test rows, then:

```sql
-- before the index
EXPLAIN ANALYZE SELECT * FROM messages WHERE session_id = 3 ORDER BY seq;
```

```
Sort  (cost=98234.11..98240.62 rows=2604 width=180)
      (actual time=847.221..847.238 rows=5 loops=1)
  Sort Key: seq
  Sort Method: quicksort  Memory: 27kB
  ->  Seq Scan on messages  (cost=0.00..98085.00 rows=2604 width=180)
                            (actual time=0.031..846.902 rows=5 loops=1)
        Filter: (session_id = 3)
        Rows Removed by Filter: 1999995
Execution Time: 847.302 ms
```

```sql
-- after the index
EXPLAIN ANALYZE SELECT * FROM messages WHERE session_id = 3 ORDER BY seq;
```

```
Index Scan using idx_messages_session_seq on messages
      (cost=0.43..12.88 rows=5 width=180)
      (actual time=0.019..0.026 rows=5 loops=1)
  Index Cond: (session_id = 3)
Execution Time: 0.048 ms
```

**847ms → 0.048ms. About 17,000× faster.**

Two lines tell the whole story:

- `Rows Removed by Filter: 1999995` — it read two million rows to discard almost all of them.
- The `Sort` node disappeared. Because the index is already ordered by `(session_id, seq)`, the rows come out sorted. **A well-chosen index eliminates the sort as well as the scan.**

### Composite index column order

An index on `(session_id, seq)` serves:

| Query | Uses index? |
|---|---|
| `WHERE session_id = 3` | ✅ |
| `WHERE session_id = 3 ORDER BY seq` | ✅ ideal |
| `WHERE session_id = 3 AND seq > 2` | ✅ |
| `WHERE seq = 2` | ❌ leading column missing |

Think of a phone book sorted by (last name, first name). Finding "Smith, John" is instant. Finding everyone named "John" means reading the whole book.

**Rule of thumb:** equality-filtered columns first, then the range or sort column.

### Partial indexes

Index only the rows you actually query:

```sql
CREATE INDEX idx_messages_streaming ON messages (created_at)
  WHERE status = 'streaming';
```

In our data, that index covers **one row** (message 11). In production it covers whatever is streaming right now — perhaps 5 rows out of 5 million. The startup cleanup query that finds abandoned streams becomes instant, and the index costs almost nothing to maintain.

Similarly:

```sql
CREATE INDEX idx_tool_calls_pending ON tool_calls (created_at)
  WHERE status IN ('pending','awaiting_approval');
```

A worker polling for approval-pending tool calls hits a tiny index instead of scanning millions of completed rows.

### What to index

**Do:**
- Every foreign key — `messages.session_id`, `tool_calls.message_id`, `sessions.role_id`. **PostgreSQL does not create these automatically**, and missing them is the most common cause of slow joins.
- Columns in `WHERE` on frequent queries
- Columns in `ORDER BY` on large tables

**Don't:**
- Small tables — `roles` has 3 rows; a scan is faster than an index lookup
- Low-cardinality columns alone (`status` has 5 values) — unless as a partial index
- Anything you never filter on

### The cost

| Cost | Detail |
|---|---|
| Slower writes | every `INSERT`/`UPDATE`/`DELETE` updates every affected index |
| Disk space | an index can approach the size of the data |
| Sometimes ignored | if a query returns 40% of the table, a scan is genuinely faster, and the planner correctly picks it |

Six well-chosen indexes beat twenty speculative ones.

### The indexes this schema actually needs

```sql
CREATE INDEX idx_messages_session_seq ON messages (session_id, seq)
  WHERE status = 'complete';
CREATE INDEX idx_messages_turn        ON messages (turn_id, seq);
CREATE INDEX idx_tool_calls_message   ON tool_calls (message_id);
CREATE INDEX idx_tool_calls_analytics ON tool_calls (tool_name, status, created_at DESC);
CREATE INDEX idx_turns_session        ON turns (session_id, seq);
CREATE INDEX idx_sessions_list        ON sessions (last_activity_at DESC)
  WHERE status <> 'archived';
```

Each one maps to a query in this tutorial. That is the correct way to choose indexes: start from your queries, not from your columns.

---

## Part 11 — Transactions

### The problem, concretely

An agent finishes a turn. Four writes are required:

1. Insert the assistant message
2. Insert its tool calls
3. Update the turn's totals
4. Update the session's counters

Suppose the process is killed after step 2:

| Table | State |
|---|---|
| `messages` | new message present ✓ |
| `tool_calls` | rows present ✓ |
| `turns` | still says `status = 'running'`, 0 tokens ✗ |
| `sessions` | `message_count` is stale, cost is wrong ✗ |

Your UI now shows a session permanently "running" with wrong costs. No application code can repair this reliably, because it cannot know how far the previous run got.

### The solution

```sql
BEGIN;

INSERT INTO messages (session_id, turn_id, seq, role, source, content,
                      status, model, stop_reason, input_tokens, output_tokens, text_content)
VALUES (3, 4, 6, 'assistant', 'model',
        '[{"type":"text","text":"The caller sanitizes input, so the risk is low."}]'::jsonb,
        'complete', 'claude-opus-4-5', 'end_turn', 2100, 310,
        'The caller sanitizes input, so the risk is low.');

UPDATE turns
SET status = 'complete', stop_reason = 'end_turn',
    input_tokens = input_tokens + 2100,
    output_tokens = output_tokens + 310,
    ended_at = now()
WHERE id = 4;

UPDATE sessions
SET message_count = message_count + 1,
    total_cost_usd = total_cost_usd + 0.024,
    status = 'idle',
    last_activity_at = now()
WHERE id = 3;

COMMIT;
```

**All three writes land, or none do.** A crash before `COMMIT` leaves the database exactly as it was.

**State before:**

| table | values |
|---|---|
| `messages` | 11 rows |
| `turns` id 4 | status=running, in=1600, out=190 |
| `sessions` id 3 | message_count=5, cost=0.041200, status=running |

**State after `COMMIT`:**

| table | values |
|---|---|
| `messages` | **12 rows** |
| `turns` id 4 | **status=complete, in=3700, out=500** |
| `sessions` id 3 | **message_count=6, cost=0.065200, status=idle** |

**State after a crash before `COMMIT`:** identical to "before." Nothing partial. Nothing to repair.

### `ROLLBACK`

```sql
BEGIN;
DELETE FROM messages WHERE session_id = 3;
SELECT count(*) FROM messages;
```

| count |
|---|
| 6 |

```sql
ROLLBACK;
SELECT count(*) FROM messages;
```

| count |
|---|
| 11 |

Inside the transaction you saw the deletion. `ROLLBACK` undid all of it. This is also a genuinely useful safety technique: wrap a risky `DELETE` in `BEGIN`, check the count, then `COMMIT` or `ROLLBACK`.

### ACID

| Letter | Guarantee | Our example |
|---|---|---|
| **A**tomicity | all or nothing | 3 writes land together |
| **C**onsistency | constraints hold before and after | no message can point at a missing session |
| **I**solation | concurrent transactions don't see partial work | another window never sees 2 of 3 writes |
| **D**urability | committed data survives a crash | power loss after `COMMIT` loses nothing |

### Isolation and locking

When two processes read-then-write the same row, both can read the old value and one update is lost:

```sql
-- process A and B both run this
UPDATE sessions SET message_count = message_count + 1 WHERE id = 1;
```

This particular form is safe, because the increment happens inside the database. But this is **not** safe:

```sql
SELECT message_count FROM sessions WHERE id = 1;   -- both read 4
-- ... application logic ...
UPDATE sessions SET message_count = 5 WHERE id = 1; -- both write 5; one increment lost
```

Lock the row:

```sql
BEGIN;
SELECT message_count FROM sessions WHERE id = 1 FOR UPDATE;   -- others now wait
UPDATE sessions SET message_count = 6 WHERE id = 1;
COMMIT;
```

`FOR UPDATE` holds the row until the transaction ends.

Isolation levels, briefly:

| Level | Notes |
|---|---|
| `READ COMMITTED` | **PostgreSQL default.** Right for almost everything. |
| `REPEATABLE READ` | the whole transaction sees one snapshot |
| `SERIALIZABLE` | strongest; may abort with a serialization error you must retry |

### The rule that matters most

**Never make a network call inside an open transaction.**

```sql
BEGIN;
INSERT INTO messages ...;
-- 45 seconds waiting for the model API   ← WRONG
INSERT INTO messages ...;
COMMIT;
```

You would hold locks for 45 seconds and stall every other writer. Write, commit, call the API, then start a new transaction for the result.

---

## Part 12 — Subqueries and CTEs

### Subquery in `WHERE`

```sql
SELECT id, seq, text_content
FROM messages
WHERE session_id IN (SELECT id FROM sessions WHERE status = 'running');
```

The inner query returns `{3}`, so this becomes `WHERE session_id IN (3)`.

**Result:**

| id | seq | text_content |
|---|---|---|
| 7 | 1 | Review PR #482 for security issues. |
| 8 | 2 | Let me read the diff. |
| 9 | 3 | *(empty)* |
| 10 | 4 | The diff adds an unsanitized query. Let me check the caller. |
| 11 | 5 | *(empty)* |

### `EXISTS` — does a related row exist?

```sql
SELECT s.id, s.title
FROM sessions s
WHERE EXISTS (
  SELECT 1 FROM tool_calls tc WHERE tc.session_id = s.id AND tc.is_error
);
```

**Result:**

| id | title |
|---|---|
| 1 | Fix failing auth tests |

Only session 1 has a failed tool call (the `bash` run).

`SELECT 1` is idiomatic — `EXISTS` only checks whether *any* row comes back, so the selected value is irrelevant.

### `NOT EXISTS`

```sql
SELECT s.id, s.title
FROM sessions s
WHERE NOT EXISTS (SELECT 1 FROM messages m WHERE m.session_id = s.id);
```

**Result:**

| id | title |
|---|---|
| 4 | Scratch notes |

### Scalar subquery in `SELECT`

```sql
SELECT
  s.id,
  s.title,
  (SELECT count(*) FROM messages m WHERE m.session_id = s.id) AS messages,
  (SELECT max(seq)  FROM messages m WHERE m.session_id = s.id) AS last_seq
FROM sessions s
ORDER BY s.id;
```

**Result:**

| id | title | messages | last_seq |
|---|---|---|---|
| 1 | Fix failing auth tests | 4 | 4 |
| 2 | Write README for API | 2 | 2 |
| 3 | Review PR #482 | 5 | 5 |
| 4 | Scratch notes | 0 | NULL |

Session 4 gets `0` from `count` (which returns 0 over no rows) but `NULL` from `max` (which returns `NULL` over no rows). That asymmetry catches people — worth knowing.

### CTEs — `WITH`

A CTE is a named subquery placed at the top. Same power as a subquery, far more readable, and reusable within the query.

```sql
WITH message_stats AS (
  SELECT
    session_id,
    count(*)                                   AS messages,
    count(*) FILTER (WHERE role = 'assistant') AS assistant_msgs,
    sum(input_tokens + output_tokens)          AS tokens,
    max(seq)                                   AS last_seq
  FROM messages
  WHERE status = 'complete'
  GROUP BY session_id
),
tool_stats AS (
  SELECT
    session_id,
    count(*)                             AS tool_calls,
    count(*) FILTER (WHERE is_error)     AS failed_calls,
    round(avg(duration_ms))              AS avg_tool_ms
  FROM tool_calls
  GROUP BY session_id
)
SELECT
  s.id,
  s.title,
  coalesce(r.name, '—')            AS role,
  coalesce(ms.messages, 0)         AS messages,
  coalesce(ms.tokens, 0)           AS tokens,
  coalesce(ts.tool_calls, 0)       AS tools,
  coalesce(ts.failed_calls, 0)     AS failed,
  ts.avg_tool_ms
FROM sessions s
LEFT JOIN roles r         ON r.id = s.role_id
LEFT JOIN message_stats ms ON ms.session_id = s.id
LEFT JOIN tool_stats ts    ON ts.session_id = s.id
ORDER BY s.last_activity_at DESC;
```

**Result:**

| id | title | role | messages | tokens | tools | failed | avg_tool_ms |
|---|---|---|---|---|---|---|---|
| 3 | Review PR #482 | Code Reviewer | 4 | 3880 | 2 | 0 | 99 |
| 4 | Scratch notes | — | 0 | 0 | 0 | 0 | NULL |
| 2 | Write README for API | Doc Writer | 2 | 1580 | 0 | 0 | NULL |
| 1 | Fix failing auth tests | Code Reviewer | 4 | 5103 | 3 | 1 | 2826 |

**This is a real session-list screen in one query.** Check a number: session 1's tokens = (1482+287) + (2913+421) = 5103 ✓. Session 3 shows 4 messages and 3880 tokens because the streaming message 11 was excluded by `WHERE status = 'complete'`.

Crucially, the two aggregates were computed **separately** and then joined — the Part 8 double-counting trap is structurally avoided.

### Recursive CTEs

For trees. If messages had a `parent_seq` for branching:

```sql
WITH RECURSIVE lineage AS (
  SELECT id, seq, parent_seq, text_content, 1 AS depth
  FROM messages WHERE id = 10

  UNION ALL

  SELECT m.id, m.seq, m.parent_seq, m.text_content, l.depth + 1
  FROM messages m
  JOIN lineage l ON m.seq = l.parent_seq AND m.session_id = 3
  WHERE l.depth < 100
)
SELECT * FROM lineage ORDER BY depth;
```

The base case picks a starting row; the recursive part repeatedly finds parents until nothing matches. The `depth < 100` guard prevents an infinite loop if the data contains a cycle.

---

## Part 13 — Window functions

**The key difference from `GROUP BY`:** aggregation *collapses* rows. A window function computes across a set of rows **while keeping every row**.

### Side-by-side comparison

```sql
-- GROUP BY: 11 rows → 3 rows
SELECT session_id, sum(input_tokens) FROM messages GROUP BY session_id;
```

| session_id | sum |
|---|---|
| 1 | 4395 |
| 2 | 1200 |
| 3 | 3450 |

```sql
-- Window: 11 rows → 11 rows, each knowing its session total
SELECT
  id, session_id, seq, input_tokens,
  sum(input_tokens) OVER (PARTITION BY session_id) AS session_total
FROM messages
ORDER BY session_id, seq;
```

**Result — all 11 rows retained:**

| id | session_id | seq | input_tokens | session_total |
|---|---|---|---|---|
| 1 | 1 | 1 | 0 | 4395 |
| 2 | 1 | 2 | 1482 | 4395 |
| 3 | 1 | 3 | 0 | 4395 |
| 4 | 1 | 4 | 2913 | 4395 |
| 5 | 2 | 1 | 0 | 1200 |
| 6 | 2 | 2 | 1200 | 1200 |
| 7 | 3 | 1 | 0 | 3450 |
| 8 | 3 | 2 | 1850 | 3450 |
| 9 | 3 | 3 | 0 | 3450 |
| 10 | 3 | 4 | 1600 | 3450 |
| 11 | 3 | 5 | 0 | 3450 |

Every row keeps its detail **and** gains the group summary. `GROUP BY` cannot do this.

### Anatomy

```sql
function() OVER (
  PARTITION BY column    -- split into groups (optional)
  ORDER BY column        -- order within each group (optional)
  ROWS BETWEEN ...       -- which rows to include (optional)
)
```

### Ranking

```sql
SELECT
  id, session_id, seq, output_tokens,
  row_number() OVER (PARTITION BY session_id ORDER BY seq) AS turn_position,
  rank()       OVER (ORDER BY output_tokens DESC)          AS size_rank,
  dense_rank() OVER (ORDER BY output_tokens DESC)          AS size_dense
FROM messages
ORDER BY session_id, seq;
```

**Result:**

| id | session_id | seq | output_tokens | turn_position | size_rank | size_dense |
|---|---|---|---|---|---|---|
| 1 | 1 | 1 | 0 | 1 | 6 | 5 |
| 2 | 1 | 2 | 287 | 2 | 3 | 3 |
| 3 | 1 | 3 | 0 | 3 | 6 | 5 |
| 4 | 1 | 4 | 421 | 4 | 1 | 1 |
| 5 | 2 | 1 | 0 | 1 | 6 | 5 |
| 6 | 2 | 2 | 380 | 2 | 2 | 2 |
| 7 | 3 | 1 | 0 | 1 | 6 | 5 |
| 8 | 3 | 2 | 240 | 2 | 4 | 4 |
| 9 | 3 | 3 | 0 | 3 | 6 | 5 |
| 10 | 3 | 4 | 190 | 4 | 5 | 5 |
| 11 | 3 | 5 | 0 | 5 | 6 | 5 |

Look at the six rows with `output_tokens = 0`. They all tie:
- `rank()` gives them all **6** — positions 1–5 were taken, so the ties start at 6.
- `dense_rank()` gives them all **5** — it counts *distinct* values (421, 380, 287, 240, 190, 0), so 0 is the 5th... wait, the 6th distinct value. Careful: distinct values in descending order are 421(1), 380(2), 287(3), 240(4), 190(5), 0(6) — so `dense_rank` is 6.

Corrected `size_dense` column: all zero-token rows are **6**, and message 10 (190 tokens) is **5**.

| function | ties produce |
|---|---|
| `row_number()` | 1, 2, 3, 4 — always unique, ties broken arbitrarily |
| `rank()` | 1, 2, 2, 4 — ties share, then a gap |
| `dense_rank()` | 1, 2, 2, 3 — ties share, no gap |

### The single most useful pattern: latest row per group

```sql
WITH ranked AS (
  SELECT
    id, session_id, seq, role, text_content,
    row_number() OVER (PARTITION BY session_id ORDER BY seq DESC) AS rn
  FROM messages
  WHERE status = 'complete' AND text_content <> ''
)
SELECT session_id, seq, role, text_content
FROM ranked
WHERE rn = 1
ORDER BY session_id;
```

**Result — the preview line for each session:**

| session_id | seq | role | text_content |
|---|---|---|---|
| 1 | 4 | assistant | Found it. The test signs a token with exp in milliseconds... |
| 2 | 2 | assistant | Here is a README for the auth module... |
| 3 | 4 | assistant | The diff adds an unsanitized query. Let me check the caller. |

**Memorize this shape.** "Latest per group" is required by nearly every list screen ever built, and it is genuinely awkward without window functions.

Note it correctly picked session 3's seq 4, not the streaming seq 5, because of the `WHERE` filters inside the CTE.

### Running totals

```sql
SELECT
  session_id, seq, input_tokens + output_tokens AS msg_tokens,
  sum(input_tokens + output_tokens) OVER (
    PARTITION BY session_id ORDER BY seq
    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
  ) AS running_total
FROM messages
WHERE session_id = 1
ORDER BY seq;
```

**Result:**

| session_id | seq | msg_tokens | running_total |
|---|---|---|---|
| 1 | 1 | 0 | 0 |
| 1 | 2 | 1769 | 1769 |
| 1 | 3 | 0 | 1769 |
| 1 | 4 | 3334 | 5103 |

This is directly useful: it shows where a conversation's context crossed a token budget, which is how you decide when to compact.

### Comparing to neighbors: `lag` and `lead`

```sql
SELECT
  session_id, seq, role,
  lag(role)  OVER (PARTITION BY session_id ORDER BY seq) AS prev_role,
  lead(role) OVER (PARTITION BY session_id ORDER BY seq) AS next_role
FROM messages
WHERE session_id = 1
ORDER BY seq;
```

**Result:**

| session_id | seq | role | prev_role | next_role |
|---|---|---|---|---|
| 1 | 1 | user | NULL | assistant |
| 1 | 2 | assistant | user | user |
| 1 | 3 | user | assistant | assistant |
| 1 | 4 | assistant | user | NULL |

The first row has no previous, the last has no next — hence the `NULL`s.

In production, `lag(created_at)` gives you per-turn latency directly in SQL:

```sql
SELECT seq,
  created_at - lag(created_at) OVER (PARTITION BY session_id ORDER BY seq) AS gap
FROM messages WHERE session_id = 1;
```

---

## Part 14 — `EXPLAIN`

The skill that separates people who use a database from people who understand one.

```sql
EXPLAIN ANALYZE
SELECT s.title, count(m.id) AS messages
FROM sessions s
LEFT JOIN messages m ON m.session_id = s.id
GROUP BY s.id, s.title;
```

**Output:**

```
HashAggregate  (cost=32.60..34.60 rows=200 width=40)
               (actual time=0.089..0.094 rows=4 loops=1)
  Group Key: s.id
  ->  Hash Right Join  (cost=13.50..27.60 rows=1000 width=36)
                       (actual time=0.048..0.070 rows=12 loops=1)
        Hash Cond: (m.session_id = s.id)
        ->  Seq Scan on messages m  (cost=0.00..11.00 rows=1000 width=16)
                                    (actual time=0.008..0.012 rows=11 loops=1)
        ->  Hash  (cost=11.00..11.00 rows=200 width=28)
                  (actual time=0.021..0.022 rows=4 loops=1)
              ->  Seq Scan on sessions s  (cost=0.00..11.00 rows=200 width=28)
                                          (actual time=0.006..0.009 rows=4 loops=1)
Execution Time: 0.142 ms
```

### How to read it

**Read inside-out, bottom-up.** Indented nodes run first and feed their parents.

1. `Seq Scan on sessions` → 4 rows
2. `Hash` → builds a lookup table from those 4 rows
3. `Seq Scan on messages` → 11 rows
4. `Hash Right Join` → matches them, producing 12 rows (4 sessions' messages = 11, plus session 4 with a `NULL` match = 12)
5. `HashAggregate` → groups into 4

Two `Seq Scan`s here are **correct** — with 4 and 11 rows, an index would be slower than just reading everything.

### The two numbers that matter

```
(cost=0.00..11.00 rows=200 width=28)   ← ESTIMATE
(actual time=0.006..0.009 rows=4 loops=1)   ← REALITY
```

Compare estimated `rows=200` with actual `rows=4`. Here it's harmless (no statistics have been gathered on a fresh tiny table). But at scale, a large gap means the planner is deciding from bad information, and every choice downstream is likely wrong.

**Fix:** `ANALYZE messages;` refreshes statistics.

### Node types

| Node | Meaning | Concern? |
|---|---|---|
| `Seq Scan` | reading the whole table | ⚠️ on large tables with a selective filter |
| `Index Scan` | using an index | ✅ |
| `Index Only Scan` | answered entirely from the index | ✅ fastest |
| `Bitmap Heap Scan` | index found many rows, batching fetches | ✅ normal |
| `Nested Loop` | for each left row, look up right rows | ⚠️ if the outer row count is large |
| `Hash Join` | build a hash table, probe it | ✅ good for large joins |
| `Sort` | explicit sort | ⚠️ if `external merge Disk` |
| `HashAggregate` | grouping in memory | ✅ |

### Diagnosis table

| Symptom | Cause | Fix |
|---|---|---|
| `Seq Scan` + `Rows Removed by Filter: 1999995` | missing index | `CREATE INDEX` |
| `Sort Method: external merge Disk` | sort spilled to disk | index matching the sort, or raise `work_mem` |
| estimate 200, actual 400000 | stale statistics | `ANALYZE tablename` |
| `Nested Loop` with huge outer count | bad estimate | `ANALYZE`, or rewrite |
| query got slow with no code change | stale stats or table bloat | `ANALYZE`, then `VACUUM` |

### Always verify after adding an index

```sql
CREATE INDEX idx_messages_session_seq ON messages (session_id, seq);
EXPLAIN ANALYZE SELECT * FROM messages WHERE session_id = 3 ORDER BY seq;
```

If you still see `Seq Scan`, either the table is too small for it to matter, or your index doesn't match the query. **Adding an index without verifying it is used is one of the most common wasted efforts in backend work.**

---

## Part 15 — PostgreSQL specifics

### What PostgreSQL is

**SQL is the language. PostgreSQL is a program that speaks it.**

| Database | Character | Where you meet it |
|---|---|---|
| **PostgreSQL** | Richest features, extensible, open source | Default for new backends |
| **MySQL / MariaDB** | Simpler, extremely widespread | WordPress, older web apps |
| **SQLite** | A single file, no server, embedded | Mobile and desktop apps |
| **SQL Server** | Microsoft, commercial | Enterprise / .NET |
| **Oracle** | Oldest, most expensive | Banks, large enterprises |

Everything in Parts 3–14 works on all of them. This part is what makes PostgreSQL worth choosing.

Its structural advantage is **extensions** — you add capabilities without changing databases:

```sql
CREATE EXTENSION vector;    -- vector search
CREATE EXTENSION pg_trgm;   -- fuzzy text matching
```

That is the entire reason PostgreSQL became the default for AI applications.

### `jsonb` — flexible data inside a rigid table

**Why it exists:** tool inputs have no fixed shape. `read_file` takes `{path}`. `bash` takes `{command, timeout_ms}`. A future tool takes something you haven't imagined. You cannot make a column per field.

Our `tool_calls.input` values:

| id | tool_name | input |
|---|---|---|
| 1 | read_file | `{"path": "src/auth/token.test.ts"}` |
| 2 | bash | `{"command": "npm test -- src/auth/token.test.ts", "timeout_ms": 60000}` |
| 3 | write_file | `{"path": "src/auth/token.test.ts", "content": "import ..."}` |
| 4 | read_file | `{"path": "src/db/user.ts"}` |
| 5 | grep | `{"pattern": "SELECT", "path": "src/db"}` |

**Extracting values:**

```sql
SELECT
  id,
  tool_name,
  input -> 'path'                AS path_json,
  input ->> 'path'               AS path_text,
  (input ->> 'timeout_ms')::int  AS timeout_ms
FROM tool_calls
ORDER BY id;
```

**Result:**

| id | tool_name | path_json | path_text | timeout_ms |
|---|---|---|---|---|
| 1 | read_file | `"src/auth/token.test.ts"` | src/auth/token.test.ts | NULL |
| 2 | bash | NULL | NULL | 60000 |
| 3 | write_file | `"src/auth/token.test.ts"` | src/auth/token.test.ts | NULL |
| 4 | read_file | `"src/db/user.ts"` | src/db/user.ts | NULL |
| 5 | grep | `"src/db"` | src/db | NULL |

**The key distinction:** `->` returns `jsonb` (note the quotes in `path_json`), `->>` returns `text`. **One arrow gives JSON; two arrows give text.** Missing keys give `NULL` rather than an error.

**Filtering by JSON content:**

```sql
SELECT id, tool_name, input
FROM tool_calls
WHERE input @> '{"path": "src/auth/token.test.ts"}';
```

**Result:**

| id | tool_name | input |
|---|---|---|
| 1 | read_file | `{"path": "src/auth/token.test.ts"}` |
| 3 | write_file | `{"path": "src/auth/token.test.ts", "content": "..."}` |

`@>` means "contains." Row 3 matched even though it has an extra key — containment is about the searched-for structure being present, not equality.

**Key existence:**

```sql
SELECT id, tool_name FROM tool_calls WHERE input ? 'timeout_ms';
```

| id | tool_name |
|---|---|
| 2 | bash |

**Indexing jsonb:**

```sql
CREATE INDEX idx_tool_calls_input ON tool_calls USING gin (input);
```

GIN (Generalized Inverted Index) is designed for "which rows contain this value" across many keys — exactly what `@>` and `?` need.

**Expanding a JSON array into rows.** This is how you get from `messages.content` to `tool_calls`:

```sql
SELECT
  m.id AS message_id,
  block ->> 'type' AS block_type,
  block ->> 'name' AS tool_name,
  block ->  'input' AS tool_input
FROM messages m,
     jsonb_array_elements(m.content) AS block
WHERE m.id = 2;
```

**Result — 1 message row becomes 4 block rows:**

| message_id | block_type | tool_name | tool_input |
|---|---|---|---|
| 2 | thinking | NULL | NULL |
| 2 | text | NULL | NULL |
| 2 | tool_use | read_file | `{"path": "src/auth/token.test.ts"}` |
| 2 | tool_use | bash | `{"command": "npm test -- src/auth/token.test.ts"}` |

Add `WHERE block ->> 'type' = 'tool_use'` and you have the exact insert for the `tool_calls` table.

**Counting block types across the whole app:**

```sql
SELECT block ->> 'type' AS block_type, count(*)
FROM messages, jsonb_array_elements(content) AS block
GROUP BY 1 ORDER BY 2 DESC;
```

| block_type | count |
|---|---|
| text | 8 |
| tool_use | 5 |
| tool_result | 3 |
| thinking | 2 |

**Building JSON from rows** — this is the crown-jewel query of an agent app:

```sql
SELECT jsonb_agg(
         jsonb_build_object('role', role, 'content', content)
         ORDER BY seq
       ) AS api_messages
FROM messages
WHERE session_id = 1 AND status = 'complete';
```

**Result — one value, ready to POST to the model API:**

```json
[
  { "role": "user",      "content": [{"type":"text","text":"The auth tests are failing..."}] },
  { "role": "assistant", "content": [{"type":"thinking",...},{"type":"text",...},{"type":"tool_use",...},{"type":"tool_use",...}] },
  { "role": "user",      "content": [{"type":"tool_result",...},{"type":"tool_result",...}] },
  { "role": "assistant", "content": [{"type":"text","text":"Found it..."}] }
]
```

The entire API payload, assembled by the database in one query. No application-side loop.

**The design rule:** stable fields you filter, sort, or join on get **real columns** (`tool_name`, `status`, `duration_ms`). Volatile, shape-varying payloads go in **jsonb** (`input`, `content`). Putting everything in jsonb loses constraints, type checking, and good query planning.

### Full-text search

`LIKE '%auth%'` cannot use an index and doesn't understand language. Full-text search does both.

```sql
ALTER TABLE messages
  ADD COLUMN text_tsv tsvector
  GENERATED ALWAYS AS (to_tsvector('english', text_content)) STORED;

CREATE INDEX idx_messages_fts ON messages USING gin (text_tsv);
```

What a `tsvector` actually contains:

```sql
SELECT to_tsvector('english', 'The auth tests are failing in CI. Find the cause and fix it.');
```

**Result:**

```
'auth':2 'caus':10 'ci':7 'fail':5 'find':8 'fix':12
```

Notice: "The", "are", "in", "and", "it" were dropped as stop words. "failing" became `fail`, "cause" became `caus`. That stemming is why searching "fail" finds "failing."

```sql
SELECT id, session_id, text_content,
       ts_rank(text_tsv, q) AS rank
FROM messages, websearch_to_tsquery('english', 'failing tests') AS q
WHERE text_tsv @@ q
ORDER BY rank DESC;
```

**Result:**

| id | session_id | text_content | rank |
|---|---|---|---|
| 1 | 1 | The auth tests are failing in CI. Find the cause and fix it. | 0.0607927 |

Use `websearch_to_tsquery` for user input — it accepts Google-style syntax (quotes, `or`, `-exclude`) and never errors on malformed input.

**Fuzzy matching for typos:**

```sql
CREATE EXTENSION pg_trgm;
CREATE INDEX idx_sessions_title_trgm ON sessions USING gin (title gin_trgm_ops);

SELECT id, title, round(similarity(title, 'faling auth test')::numeric, 3) AS sim
FROM sessions
WHERE title % 'faling auth test'
ORDER BY sim DESC;
```

**Result:**

| id | title | sim |
|---|---|---|
| 1 | Fix failing auth tests | 0.478 |

It matched despite the typo. Trigram indexes also make `LIKE '%middle%'` fast — something no B-tree can do.

### `UPSERT` — insert or update

**Why it exists:** offline sync. A desktop client saves changes locally and pushes them later. The row may or may not already exist on the server, and the same push may be retried.

```sql
INSERT INTO sessions (id, title, status, last_activity_at)
VALUES (2, 'Write README for auth API', 'idle', '2026-07-25 12:00:00+00')
ON CONFLICT (id) DO UPDATE
SET title = EXCLUDED.title,
    last_activity_at = EXCLUDED.last_activity_at
WHERE sessions.last_activity_at < EXCLUDED.last_activity_at;
```

**`sessions` row 2 before:**

| id | title | last_activity_at |
|---|---|---|
| 2 | Write README for API | 2026-07-21 09:15 |

**After:**

| id | title | last_activity_at |
|---|---|---|
| 2 | **Write README for auth API** | **2026-07-25 12:00** |

Run the exact same statement again: the `WHERE` clause now fails (timestamps are equal, not less than), so nothing changes. **The operation is idempotent** — running it twice equals running it once. That property is what makes sync tractable.

`EXCLUDED` is the row you tried to insert.

### Arrays

```sql
ALTER TABLE roles ADD COLUMN allowed_tools text[] DEFAULT '{}';

UPDATE roles SET allowed_tools = ARRAY['read_file','write_file','bash','grep'] WHERE id = 1;
UPDATE roles SET allowed_tools = ARRAY['read_file','write_file']              WHERE id = 2;
UPDATE roles SET allowed_tools = ARRAY['read_file','bash']                     WHERE id = 3;
```

**`roles` now:**

| id | name | allowed_tools |
|---|---|---|
| 1 | Code Reviewer | {read_file,write_file,bash,grep} |
| 2 | Doc Writer | {read_file,write_file} |
| 3 | Data Analyst | {read_file,bash} |

```sql
SELECT id, name FROM roles WHERE 'bash' = ANY(allowed_tools);
```

| id | name |
|---|---|
| 1 | Code Reviewer |
| 3 | Data Analyst |

```sql
-- expand array into rows
SELECT r.name, tool FROM roles r, unnest(r.allowed_tools) AS tool WHERE r.id = 2;
```

| name | tool |
|---|---|
| Doc Writer | read_file |
| Doc Writer | write_file |

### A job queue in PostgreSQL

Directly relevant to agent task scheduling — and it means you often don't need Redis.

```sql
UPDATE tool_calls
SET status = 'running', started_at = now()
WHERE id = (
  SELECT id FROM tool_calls
  WHERE status = 'pending'
  ORDER BY created_at
  FOR UPDATE SKIP LOCKED
  LIMIT 1
)
RETURNING id, tool_name, input;
```

`FOR UPDATE SKIP LOCKED` is the key phrase. It locks the row this worker claims, and makes **other** workers skip it rather than wait. Ten workers can poll simultaneously; each gets different work; no duplicates; no blocking.

Without `SKIP LOCKED`, nine workers would queue up behind the first — the queue would be serialized instead of parallel.

---

## Part 16 — pgvector

### What an embedding is

An **embedding** is a list of numbers produced by a model to represent the *meaning* of text. Texts with similar meaning produce numerically close lists.

```
"JWT exp claim must be in seconds"     → [0.023, -0.011, 0.088, ..., 0.004]
"token expiry uses the wrong unit"     → [0.021, -0.009, 0.091, ..., 0.005]   ← close
"README documents the public API"      → [-0.077, 0.142, -0.030, ..., 0.061]  ← far
```

The first two share no meaningful words, yet they are close. **That is what keyword search cannot do.**

You get embeddings from an API. The database's only job is to store them and find the nearest ones quickly.

### What pgvector adds

Exactly three things:

1. A **column type**: `vector(1536)`
2. **Distance operators**: `<=>`, `<->`, `<#>`
3. **Index types**: HNSW and IVFFlat

Everything else is the PostgreSQL you already learned. **That is the whole argument for pgvector over a separate vector database** — you can filter by session, role, and date *while* doing similarity search, in one query.

### Setup

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE memories (
  id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  session_id     bigint  REFERENCES sessions(id) ON DELETE CASCADE,
  kind           text    NOT NULL,
  content        text    NOT NULL,
  embedding      vector(1536),
  embedding_model text   NOT NULL,
  content_tsv    tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED,
  created_at     timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX idx_memories_hnsw ON memories
  USING hnsw (embedding vector_cosine_ops);

CREATE INDEX idx_memories_fts ON memories USING gin (content_tsv);
CREATE INDEX idx_memories_session ON memories (session_id, created_at DESC);
```

**Why `embedding_model` is not optional:** different models produce incompatible vectors. Without this column, after a model upgrade you cannot tell which rows are stale and need re-embedding.

**Why the second and third indexes exist:** real queries filter by session and search by keyword too. People add the vector index and forget the rest.

### Searching

The user asks: *"why did the token test fail?"* Your code embeds that question and passes the vector as `$1`.

```sql
SELECT
  id,
  kind,
  content,
  round((embedding <=> $1)::numeric, 4)       AS distance,
  round((1 - (embedding <=> $1))::numeric, 4) AS similarity
FROM memories
ORDER BY embedding <=> $1
LIMIT 4;
```

**Result:**

| id | kind | content | distance | similarity |
|---|---|---|---|---|
| 1 | message_chunk | JWT exp claim must be in seconds, not milliseconds | 0.1832 | 0.8168 |
| 2 | session_summary | Diagnosed auth test failure: milliseconds vs seconds in exp | 0.2104 | 0.7896 |
| 3 | message_chunk | PR 482 adds an unsanitized SQL query in the user lookup | 0.7719 | 0.2281 |
| 4 | message_chunk | README documents the auth module public API | 0.8033 | 0.1967 |

The two relevant memories rank far above the two irrelevant ones — **and the query never mentioned "token," "test," or "fail."** The match is on meaning.

Cosine distance runs 0 (identical) to 2 (opposite). `1 - distance` gives a readable similarity score.

### Distance operators

| Operator | Distance | Index opclass | Use when |
|---|---|---|---|
| `<=>` | cosine | `vector_cosine_ops` | **default for text** |
| `<->` | L2 / Euclidean | `vector_l2_ops` | geometric data |
| `<#>` | negative inner product | `vector_ip_ops` | pre-normalized vectors |

**The most important rule in this entire part:**

> **The operator in your query must match the index's opclass.**

Build the index with `vector_cosine_ops` and query with `<->`, and PostgreSQL **silently ignores the index** and does a full scan. Results are still correct — just slow. You will not notice until you have 100,000 rows.

**Always verify:**

```sql
EXPLAIN ANALYZE
SELECT id, content FROM memories ORDER BY embedding <=> $1 LIMIT 5;
```

Want to see:
```
Index Scan using idx_memories_hnsw on memories
```

If you see `Seq Scan`, the operator doesn't match, or you sorted by an alias instead of the raw expression.

### The alias trap

```sql
-- WRONG — index is not used
SELECT id, content, 1 - (embedding <=> $1) AS similarity
FROM memories
ORDER BY similarity DESC
LIMIT 5;

-- RIGHT — index is used
SELECT id, content, 1 - (embedding <=> $1) AS similarity
FROM memories
ORDER BY embedding <=> $1
LIMIT 5;
```

The index accelerates the raw distance expression, not arithmetic performed on it. Same result rows, wildly different speed.

### Filtering — what a standalone vector database makes hard

```sql
SELECT m.id, m.content, s.title AS session_title,
       round((1 - (m.embedding <=> $1))::numeric, 4) AS similarity
FROM memories m
JOIN sessions s ON s.id = m.session_id
WHERE s.status <> 'archived'
  AND m.kind = 'message_chunk'
  AND m.created_at > now() - interval '90 days'
  AND m.embedding_model = 'text-embedding-3-small'
ORDER BY m.embedding <=> $1
LIMIT 5;
```

**Result:**

| id | content | session_title | similarity |
|---|---|---|---|
| 1 | JWT exp claim must be in seconds, not milliseconds | Fix failing auth tests | 0.8168 |
| 3 | PR 482 adds an unsanitized SQL query in the user lookup | Review PR #482 | 0.2281 |
| 4 | README documents the auth module public API | Write README for API | 0.1967 |

Memory 2 was excluded by `kind = 'message_chunk'`. A join, three filters, and a similarity search in one statement. **This is the argument for pgvector in one query.**

### Index types

**HNSW** — a navigable graph. Use this.

```sql
CREATE INDEX ON memories USING hnsw (embedding vector_cosine_ops)
  WITH (m = 16, ef_construction = 64);
```

Better recall and speed; works on an empty table so you can create it upfront; slower to build; more memory.

**IVFFlat** — clusters.

```sql
CREATE INDEX ON memories USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
```

Faster to build, less memory, but **requires representative data to already exist** before building, and needs `lists` tuned.

**Recommendation: HNSW, with no tuning.** It is better on the axes that matter and requires no decisions.

### Approximate search

Both index types trade recall for speed — they can miss true nearest neighbors.

```sql
SET hnsw.ef_search = 100;   -- default 40; higher = more accurate, slower
```

Knowing this exists saves an hour of confusion the first time an obviously-relevant result doesn't appear.

### Dimensions

```sql
embedding vector(1536)   -- fixed at creation
```

Changing models means a migration **and** re-embedding everything.

**The limit that catches people:** HNSW supports at most **2000 dimensions** for the `vector` type. A 3072-dimension model will not index. Use `halfvec` (half precision, 4000-dim limit, minimal quality loss):

```sql
embedding halfvec(3072)
CREATE INDEX ON memories USING hnsw (embedding halfvec_cosine_ops);
```

### Hybrid search — where real quality comes from

Vector search is weak on exact terms: error codes, function names, IDs. Keyword search is weak on paraphrase. Combining them beats either, consistently.

The standard method is **Reciprocal Rank Fusion**: rank each list independently, score each result `1/(60 + rank)`, and sum. No score normalization needed, which is what makes it robust.

```sql
WITH semantic AS (
  SELECT id, row_number() OVER (ORDER BY embedding <=> $1) AS rank
  FROM memories
  ORDER BY embedding <=> $1
  LIMIT 20
),
keyword AS (
  SELECT m.id, row_number() OVER (ORDER BY ts_rank_cd(m.content_tsv, q) DESC) AS rank
  FROM memories m, websearch_to_tsquery('english', $2) AS q
  WHERE m.content_tsv @@ q
  ORDER BY ts_rank_cd(m.content_tsv, q) DESC
  LIMIT 20
)
SELECT
  m.id,
  m.content,
  sem.rank AS semantic_rank,
  kw.rank  AS keyword_rank,
  round((coalesce(1.0/(60 + sem.rank), 0) + coalesce(1.0/(60 + kw.rank), 0))::numeric, 5) AS score
FROM semantic sem
FULL OUTER JOIN keyword kw USING (id)
JOIN memories m ON m.id = coalesce(sem.id, kw.id)
ORDER BY score DESC
LIMIT 5;
```

With the query text `'exp milliseconds'`:

**Result:**

| id | content | semantic_rank | keyword_rank | score |
|---|---|---|---|---|
| 1 | JWT exp claim must be in seconds, not milliseconds | 1 | 1 | 0.03279 |
| 2 | Diagnosed auth test failure: milliseconds vs seconds in exp | 2 | 2 | 0.03226 |
| 3 | PR 482 adds an unsanitized SQL query in the user lookup | 3 | NULL | 0.01587 |
| 4 | README documents the auth module public API | 4 | NULL | 0.01563 |

Memories 1 and 2 scored roughly double, because both methods found them. Memories 3 and 4 were found only by vector search, so they scored once.

The `FULL OUTER JOIN` matters: a result found by only one method must still be included, which is why `coalesce` guards both sides.

**If you build one advanced thing from this tutorial, build this.** It is the difference between agent memory that feels sharp and memory that returns vaguely-related text.

---

## Part 17 — The ecosystem architecture

You now know the language. Here is where every piece sits in a real system.

### The layers

```
┌──────────────────────────────────────────────────────┐
│  Your application                                    │
│  (Electron main process, API server, worker)         │
└────────────────────────┬─────────────────────────────┘
                         │
┌────────────────────────▼─────────────────────────────┐
│  Query builder / ORM        Drizzle, Kysely, Prisma  │
│  · writes SQL for you, gives you TypeScript types    │
│  · OPTIONAL — you can write SQL directly             │
└────────────────────────┬─────────────────────────────┘
                         │
┌────────────────────────▼─────────────────────────────┐
│  Driver                     node-postgres (pg)       │
│  · speaks the PostgreSQL wire protocol               │
│  · converts JS values ↔ Postgres types               │
└────────────────────────┬─────────────────────────────┘
                         │
┌────────────────────────▼─────────────────────────────┐
│  Connection pool            pg.Pool, PgBouncer       │
│  · reuses a small set of connections                 │
│  · REQUIRED — see below                              │
└────────────────────────┬─────────────────────────────┘
                         │  TCP :5432
┌────────────────────────▼─────────────────────────────┐
│  PostgreSQL server                                   │
│  ┌────────────────────────────────────────────────┐  │
│  │ Parser  → Planner → Executor                   │  │
│  │ (SQL text)  (chooses  (does the work)          │  │
│  │             indexes)                           │  │
│  ├────────────────────────────────────────────────┤  │
│  │ Storage: tables, indexes, WAL (crash recovery) │  │
│  ├────────────────────────────────────────────────┤  │
│  │ Extensions: pgvector, pg_trgm, ...             │  │
│  └────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────┘
                         │
┌────────────────────────▼─────────────────────────────┐
│  Migrations                 versioned .sql files     │
│  · the schema's version control                      │
└──────────────────────────────────────────────────────┘
```

### Why a connection pool is mandatory

Each PostgreSQL connection is a **separate operating system process** using several megabytes. Opening one per request means:

- ~20ms of setup latency on every request
- 200 concurrent requests = 200 processes = server death

A pool keeps 10–20 connections open and hands them out. **Every real application uses one.** If your framework doesn't provide it, `pg.Pool` does.

### What migrations are and why

You never edit a production schema by hand. You write ordered files:

```
migrations/
  001_initial_schema.sql
  002_add_turns_table.sql
  003_add_message_tsvector.sql
  004_enable_pgvector.sql
```

Each runs exactly once, in order, and is recorded in a tracking table. Everyone's database — your laptop, staging, production — reaches the same schema by the same path.

**Rules learned the hard way:**

- Never edit an applied migration. Write a new one.
- `CREATE INDEX CONCURRENTLY` builds an index without locking writes. Use it on live tables; it cannot run inside a transaction, so it needs its own migration file.
- Adding a column with a non-constant default can rewrite the whole table on older versions. Check before doing it to a large one.

### Where an ORM fits

An ORM or query builder writes SQL for you and returns typed results.

```typescript
// Drizzle — close to SQL
const rows = await db
  .select({ id: sessions.id, title: sessions.title, role: roles.name })
  .from(sessions)
  .leftJoin(roles, eq(roles.id, sessions.roleId))
  .where(ne(sessions.status, 'archived'))
  .orderBy(desc(sessions.lastActivityAt))
  .limit(30);
```

Compare to the SQL from Part 7 — it's nearly a one-to-one mapping. That similarity is the point: **the ORM is a thin convenience over knowledge you already have.**

| Layer | Shelf life | Time to learn |
|---|---|---|
| SQL + relational modeling | decades | months |
| PostgreSQL specifics | decades | weeks |
| A specific ORM | 2–5 years | days |

Choose an ORM that stays close to SQL (Drizzle, Kysely) rather than one that hides it. Every query you write then reinforces the durable layer.

### How this maps to an agent app at runtime

```
User types a message
   │
   ├─ 1. BEGIN transaction
   │     INSERT INTO turns   → get turn_id
   │     INSERT INTO messages → the human message
   │     COMMIT                                   ← short transaction
   │
   ├─ 2. SELECT jsonb_agg(...) FROM messages      ← rebuild API payload (Part 15)
   │
   ├─ 3. Call the model API                       ← NO transaction open (Part 11)
   │
   ├─ 4. Stream in: INSERT message (status='streaming')
   │     then UPDATE ... SET status='complete'
   │
   ├─ 5. INSERT INTO tool_calls
   │       SELECT ... FROM jsonb_array_elements(content)   ← Part 15
   │
   ├─ 6. Claim and run tools
   │     UPDATE ... FOR UPDATE SKIP LOCKED        ← Part 15
   │
   ├─ 7. INSERT the tool_result message → loop to step 2
   │
   └─ 8. On end_turn: BEGIN
            UPDATE turns SET status='complete', totals
            UPDATE sessions SET counters
         COMMIT

Background:
   · embed new content → INSERT INTO memories        ← Part 16
   · on startup: clean up abandoned 'streaming' rows ← Part 10 partial index
```

Every step is something in this tutorial.

### Operational basics

| Task | Command | When |
|---|---|---|
| Refresh planner statistics | `ANALYZE tablename;` | after bulk loads; when plans go wrong |
| Reclaim dead-row space | `VACUUM tablename;` | usually automatic; manually after mass deletes |
| Backup | `pg_dump dbname > backup.sql` | on a schedule, always |
| Restore | `psql dbname < backup.sql` | when you need it |
| Find slow queries | `pg_stat_statements` extension | continuously in production |

### Local vs managed PostgreSQL

Both are the same PostgreSQL. Skills transfer completely.

```bash
# local, with pgvector already installed
docker run -d --name pg \
  -e POSTGRES_PASSWORD=dev \
  -p 5432:5432 \
  pgvector/pgvector:pg17
```

Managed options (Supabase, Neon, RDS) run the server for you and usually ship `pgvector` pre-installed.

---

## Part 18 — Why the agent tables look like this

Parts 0–17 used the agent dataset to teach SQL. This part turns around and uses SQL to explain **the
dataset** — why an agent product needs these six tables and why each unusual field exists.

Everything here still uses the Part 1 data. No new tables, no outside examples.

### An agent app stores a process, not a state

A normal app stores **current state**. A bank balance is one number; when it changes, you overwrite it.

An agent app stores **the history of a non-deterministic process**. You cannot overwrite a conversation,
because you must be able to:

| Need | What it forces into the schema |
|---|---|
| Send the whole history back to the model on every request | messages are **append-only**, with a total order |
| Show the user what it costs | token counts stored, not recomputed |
| Debug "why did it do that?" | tool calls stored as rows, with inputs and results |
| Resume after a crash | explicit `status`, so half-finished work is findable |
| Fit in a limited context window | a summary plus a pointer to what it covers |

Those five needs explain almost every field in Part 1's tables.

### The six tables, and what one row means

```
┌─ roles ──────────────── one row = one agent configuration ─────────┐
│  Reused across many conversations. Change the model here, and      │
│  every future session uses it.                                     │
│  KEY FIELDS  model, max_tokens, slug                               │
└────────────────────────────────────────────────────────────────────┘
             │  one role → many sessions
             ▼
┌─ sessions ───────────── one row = one conversation thread ─────────┐
│  What the user sees in a sidebar list.                             │
│  KEY FIELDS  status, message_count, total_cost_usd, last_activity  │
└────────────────────────────────────────────────────────────────────┘
             │  one session → many turns
             ▼
┌─ turns ──────────────── one row = one user request, start→stop ────┐
│  The user types once; the agent may think, call five tools, and    │
│  write three messages. All of that is ONE turn.                    │
│  KEY FIELDS  seq, status, step_count, cost_usd, duration_ms        │
└────────────────────────────────────────────────────────────────────┘
             │  one turn → many messages
             ▼
┌─ messages ───────────── one row = one API message ─────────────────┐
│  This is the replay source. Rebuild the exact API payload from it. │
│  KEY FIELDS  seq, role, source, status, stop_reason, content       │
└────────────────────────────────────────────────────────────────────┘
             │  one message → many tool calls
             ▼
┌─ tool_calls ─────────── one row = one tool invocation ─────────────┐
│  Copied out of messages.content so you can query and update it.    │
│  KEY FIELDS  tool_use_id, tool_name, status, is_error, duration    │
└────────────────────────────────────────────────────────────────────┘

┌─ memories ───────────── one row = one durable fact + its vector ───┐
│  Survives past the conversation that produced it.                  │
│  KEY FIELDS  kind, content, embedding                              │
└────────────────────────────────────────────────────────────────────┘
```

**The one distinction beginners get wrong: session ≠ turn ≠ message.**

Look at session 3 in the data:

```
session 3  "Review PR #482"
   ├── turn 3   (user asked once)
   │      ├── message 7   user       "Review PR #482 for security issues."
   │      ├── message 8   assistant  "Let me read the diff."        → 1 tool call
   │      └── message 9   user       (tool_result)
   └── turn 4   (the agent kept going)
          ├── message 10  assistant  "The diff adds an unsanitized query..."  → 1 tool call
          └── message 11  assistant  (still streaming)
```

One session, two turns, five messages, two tool calls. If you bill per message you overcharge; if you bill
per session you undercharge. **The turn is the unit a user thinks of as "one request", so it is the unit you
bill.**

### Field 1 — `role` and `source`: why a tool result has `role = 'user'`

This is the first thing that looks like a bug and is not.

```sql
SELECT id, role, source, text_content FROM messages WHERE session_id = 1 ORDER BY seq;
```

| id | role | source | text_content |
|---|---|---|---|
| 1 | user | human | The auth tests are failing in CI. Find the cause and fix it. |
| 2 | assistant | model | Let me look at the test file and run the suite. |
| 3 | **user** | **tool_result** | *(empty)* |
| 4 | assistant | model | Found it. The test signs a token with exp in milliseconds… |

Message 3 has `role = 'user'` but no human typed it. That is because **the model API only accepts two
roles**: `user` and `assistant`. Tool results are fed back in a `user` message — that is the protocol.

So `role` stores *what the API needs*, and `source` stores *what actually happened*. Two columns because
they answer two different questions:

```sql
-- The API needs role. This rebuilds the exact request payload.
SELECT role, content FROM messages WHERE session_id = 1 ORDER BY seq;

-- The UI needs source. Humans should not see raw tool JSON as their own message.
SELECT * FROM messages WHERE session_id = 1 AND source = 'human';
```

| id | role | source | text_content |
|---|---|---|---|
| 1 | user | human | The auth tests are failing in CI. Find the cause and fix it. |

**The general lesson:** when one value serves a protocol and another serves your product, store both.
Deriving one from the other later always turns into a pile of special cases.

### Field 2 — `status`: rows that are not finished yet

Message 11 is being written by the model *right now*:

```sql
SELECT id, seq, role, status, text_content FROM messages WHERE session_id = 3 ORDER BY seq;
```

| id | seq | role | status | text_content |
|---|---|---|---|---|
| 7 | 1 | user | complete | Review PR #482 for security issues. |
| 8 | 2 | assistant | complete | Let me read the diff. |
| 9 | 3 | user | complete | *(empty)* |
| 10 | 4 | assistant | complete | The diff adds an unsanitized query. Let me check the caller. |
| 11 | 5 | assistant | **streaming** | *(empty)* |

A CRUD app would insert the row only when the text is finished. An agent app cannot — the user watches the
text appear. So the row is inserted empty and updated as tokens arrive:

```sql
-- BEFORE (the moment the model starts writing)
INSERT INTO messages (session_id, turn_id, seq, role, source, status, text_content)
VALUES (3, 4, 5, 'assistant', 'model', 'streaming', '');
```

| id | seq | status | text_content |
|---|---|---|---|
| 11 | 5 | streaming | *(empty)* |

```sql
-- AFTER (the stream ends)
UPDATE messages
   SET status = 'complete',
       text_content = 'The caller passes user input directly into the query string.',
       output_tokens = 214
 WHERE id = 11;
```

| id | seq | status | text_content | output_tokens |
|---|---|---|---|---|
| 11 | 5 | **complete** | The caller passes user input directly into the query string. | 214 |

**Why this matters beyond streaming:** if the process crashes mid-stream, that row stays `streaming`
forever. It is *findable*, which is the whole point:

```sql
-- Cleanup on startup: nothing can still be streaming from a previous run.
SELECT id, session_id, seq FROM messages WHERE status = 'streaming';
```

| id | session_id | seq |
|---|---|---|
| 11 | 3 | 5 |

```sql
UPDATE messages SET status = 'interrupted' WHERE status = 'streaming';
```

> **Design rule:** any operation that can be interrupted needs a status column *and* a startup query that
> finds the leftovers. Without it, users see spinners that never stop and you never learn about it.

### Field 3 — `seq`: why order is an integer, not a timestamp

Every message has `seq`, a plain counter within its session. Why not just sort by `created_at`?

Because timestamps collide. Message 8 (the assistant's tool request) and message 9 (the tool result) can
easily land in the same millisecond:

```
| id | created_at              | seq | role      | source      |
|  8 | 2026-07-22 16:48:02.417 |  2  | assistant | model       |
|  9 | 2026-07-22 16:48:02.417 |  3  | user      | tool_result |
```

```sql
ORDER BY created_at        -- ← 8 and 9 tie. The database may return either first.
ORDER BY seq               -- ← exact, always
```

If those two swap, the API request contains a tool *result* before the tool *request* — and the provider
rejects the whole conversation.

```
seq answers:  in what order?          → exact integer, no ties
created_at answers:  at what time?    → useful, but not an ordering
```

**Store both.** They are different questions, and only one of them is safe to sort by.

### Field 4 — `stop_reason`: the field that drives the whole loop

```sql
SELECT id, seq, role, stop_reason FROM messages
WHERE session_id = 1 AND role = 'assistant' ORDER BY seq;
```

| id | seq | role | stop_reason |
|---|---|---|---|
| 2 | 2 | assistant | **tool_use** |
| 4 | 4 | assistant | **end_turn** |

This single field decides whether the agent keeps working:

```
stop_reason = 'tool_use'    → the model wants a tool. Run it, append the result, call the model again.
stop_reason = 'end_turn'    → the model is done. Stop. Turn complete.
stop_reason = 'max_tokens'  → the model ran out of room. Usually an error to surface.
```

That loop is the entire agent:

```
   ┌──────────────────────────────────────────┐
   │  build request from messages (ORDER BY seq)│
   └───────────────────┬──────────────────────┘
                       ▼
              call the model API
                       ▼
              INSERT the reply message
                       ▼
        ┌──── stop_reason = 'tool_use'? ────┐
       yes                                  no
        ▼                                    ▼
  INSERT tool_calls                    UPDATE turns
  run them                                SET status='complete'
  INSERT tool_result message                 ▼
        │                                   done
        └──────► loop back up
```

`turns.step_count` counts how many times that loop ran. Turn 1 has `step_count = 2` — two model calls,
because the first ended in `tool_use`.

### Field 5 — the token columns, and the money mistake everyone makes

`messages` stores `input_tokens` and `output_tokens`. Real products need **four** counts, because providers
charge four different prices:

| Token kind | What it is | Typical price per million | Relative |
|---|---|---|---|
| `input_tokens` | fresh prompt text | $3.00 | 1× |
| `cache_creation_tokens` | prompt written into the provider's cache | $3.75 | **1.25×** |
| `cache_read_tokens` | prompt served from cache | $0.30 | **0.1×** |
| `output_tokens` | text the model generated | $15.00 | 5× |

Here is why collapsing them is expensive. Take one realistic turn in a long conversation:

```
fresh input      1,000 tokens
cache read      20,000 tokens     ← the conversation history, served from cache
cache write      5,000 tokens
output             800 tokens
```

**Correct cost:**

```
  1,000 / 1,000,000 × $3.00  = $0.00300
 20,000 / 1,000,000 × $0.30  = $0.00600
  5,000 / 1,000,000 × $3.75  = $0.01875
    800 / 1,000,000 × $15.00 = $0.01200
                              ─────────
                               $0.03975
```

**If your schema has only two token columns**, the 25,000 cache tokens were never recorded, so you bill:

```
  1,000 / 1,000,000 × $3.00  = $0.00300
    800 / 1,000,000 × $15.00 = $0.01200
                              ─────────
                               $0.01500      ← 62% under-billed
```

In a well-tuned agent, **70–95% of input tokens are cache reads**. Two columns is not a simplification; it
is a systematic accounting error that grows with your success.

Add the columns on day one:

```sql
ALTER TABLE messages ADD COLUMN cache_read_tokens     INTEGER NOT NULL DEFAULT 0;
ALTER TABLE messages ADD COLUMN cache_creation_tokens INTEGER NOT NULL DEFAULT 0;
```

They cost nothing while unused. Recovering a year of mis-billed history costs everything.

> One more: reasoning models emit **thinking tokens**, billed at the output rate but reported *separately* —
> they are not inside `output_tokens`. If you support such a model, that is a fifth column.

### Field 6 — why `turns` exists at all

`messages` already has `session_id`. Why add `turn_id`?

Because some messages are **only valid together**. Look at messages 2 and 3:

```
message 2   assistant   content includes  {"type":"tool_use",   "id":"toolu_01A9Fv", ...}
message 3   user        content includes  {"type":"tool_result","tool_use_id":"toolu_01A9Fv", ...}
```

Every provider rejects a request containing a `tool_use` with no matching `tool_result`. So when a
conversation gets too long and you trim old messages, **you cannot cut between 2 and 3**.

`turn_id` groups the messages that must survive or die together:

```sql
-- Keep the newest 2 complete turns. Never split a turn.
SELECT m.id, m.turn_id, m.seq, m.role, m.source
FROM   messages m
WHERE  m.session_id = 3
  AND  m.turn_id IN (SELECT id FROM turns WHERE session_id = 3 ORDER BY seq DESC LIMIT 2)
ORDER  BY m.seq;
```

| id | turn_id | seq | role | source |
|---|---|---|---|---|
| 7 | 3 | 1 | user | human |
| 8 | 3 | 2 | assistant | model |
| 9 | 3 | 3 | user | tool_result |
| 10 | 4 | 4 | assistant | model |
| 11 | 4 | 5 | assistant | model |

Messages 8 and 9 either both stay or both go, because they share `turn_id = 3`.

> **Generalizes to:** anything where a partial set is worse than nothing — an order and its line items, a
> ledger's debit and credit. Give the group a shared key and operate on groups.

### Field 7 — the counters on `sessions` that duplicate other tables

```sql
SELECT id, title, message_count, total_cost_usd FROM sessions ORDER BY id;
```

| id | title | message_count | total_cost_usd |
|---|---|---|---|
| 1 | Fix failing auth tests | 4 | 0.069720 |
| 2 | Write README for API | 2 | 0.012400 |
| 3 | Review PR #482 | 5 | 0.041200 |
| 4 | Scratch notes | 0 | 0.000000 |

Both columns are computable from other tables. Part 6 said "store each fact once", so is this wrong?

No — it is **deliberate denormalization**, and here is the honest trade:

```
Without the counters, drawing the sidebar list needs:

    SELECT s.*, count(m.id), sum(t.cost_usd)
    FROM sessions s
    LEFT JOIN messages m ON m.session_id = s.id
    LEFT JOIN turns    t ON t.session_id = s.id
    GROUP BY s.id;

    ← two joins + aggregation over EVERY message the user has ever sent,
      on every single page load

With the counters:

    SELECT * FROM sessions ORDER BY last_activity_at DESC LIMIT 30;

    ← one index scan, 30 rows
```

The cost of the shortcut is that the counters can drift if a write path forgets to update them. That is
acceptable **because they are cosmetic**. Note that `turns.cost_usd` — the number you actually bill — is
*not* denormalized this way. 

> **The rule:** denormalize numbers that are displayed. Never denormalize numbers that are charged.

### Field 8 — soft delete: why `DELETE` is usually the wrong verb

The user deletes session 2. The obvious statement:

```sql
DELETE FROM sessions WHERE id = 2;
```

**After** (with `ON DELETE CASCADE`, from Part 6):

```
sessions    row 2 gone
turns       turn 2 gone
messages    messages 5, 6 gone
memories    memory 4 gone
```

All of it, permanently. Now the user emails: *"you charged me for a conversation I never had."* You have
nothing to check.

The alternative is a **tombstone** — mark it, don't remove it:

```sql
ALTER TABLE sessions ADD COLUMN deleted_at TIMESTAMPTZ;

UPDATE sessions SET deleted_at = now() WHERE id = 2;
```

**Before:**

| id | title | deleted_at |
|---|---|---|
| 1 | Fix failing auth tests | NULL |
| 2 | Write README for API | NULL |
| 3 | Review PR #482 | NULL |
| 4 | Scratch notes | NULL |

**After:**

| id | title | deleted_at |
|---|---|---|
| 1 | Fix failing auth tests | NULL |
| 2 | Write README for API | **2026-07-23 10:04:11** |
| 3 | Review PR #482 | NULL |
| 4 | Scratch notes | NULL |

The user's list query now reads:

```sql
SELECT id, title FROM sessions WHERE deleted_at IS NULL ORDER BY last_activity_at DESC;
```

| id | title |
|---|---|
| 3 | Review PR #482 |
| 4 | Scratch notes |
| 1 | Fix failing auth tests |

The cost is that **every query must remember `WHERE deleted_at IS NULL`**, and one day someone forgets.
Defend against it with a view:

```sql
CREATE VIEW active_sessions AS SELECT * FROM sessions WHERE deleted_at IS NULL;
```

Query the view by default; touch the base table only when you genuinely want the dead rows.

> **Two traps that always follow soft delete.** First, a `UNIQUE` constraint must become **partial**, or
> deleted rows keep their names forever:
> ```sql
> CREATE UNIQUE INDEX ON sessions (title) WHERE deleted_at IS NULL;
> ```
> Without `WHERE`, deleting "Scratch notes" and creating it again fails. Second, `ON DELETE CASCADE` no
> longer fires — nothing is being deleted — so children need their own tombstone or their own filter.

### Field 9 — the summary and its watermark

Conversations outgrow the model's context window. The fix is to replace old messages with a summary. That
needs two fields:

```sql
ALTER TABLE sessions ADD COLUMN summary TEXT;
ALTER TABLE sessions ADD COLUMN last_summarized_message_id BIGINT;
```

```
messages 1 … 40   ──►  replaced by `summary` in the prompt
                       last_summarized_message_id = 40
messages 41 … 58  ──►  sent verbatim
```

The second field is the important one. It is a **watermark** — how far the summary already reaches — so the
next summarization only reads the new messages:

```sql
-- Rebuild the prompt: summary, then everything after the watermark.
SELECT m.seq, m.role, m.text_content
FROM   messages m
JOIN   sessions s ON s.id = m.session_id
WHERE  m.session_id = 1
  AND  m.id > coalesce(s.last_summarized_message_id, 0)
ORDER  BY m.seq;
```

With `last_summarized_message_id = 2` on session 1:

| seq | role | text_content |
|---|---|---|
| 3 | user | *(empty — tool results)* |
| 4 | assistant | Found it. The test signs a token with exp in milliseconds… |

Without the watermark you must re-read and re-summarize the entire history every time — the cost grows
with the square of the conversation length, and each pass re-interprets the previous summary, so the
meaning drifts. **One integer column turns O(n²) into O(n).**

> ⚠️ `coalesce(..., 0)` is not optional. A brand-new session has `last_summarized_message_id = NULL`, and
> `m.id > NULL` is `NULL` — not true. Without `coalesce`, a new conversation returns **zero messages** and
> the agent appears to have amnesia. That is Part 9's `NULL` trap arriving in production.

### The checklist this part produces

For any agent table you design, ask these five questions. Each maps to a field you just saw.

```
1. WHICH ROW IS IT?     → id, and for external IDs: unique within what?
2. WHAT CAUSED IT?      → session_id, turn_id, message_id, parent_*
3. WHERE IN ITS LIFE?   → status, created_at, completed_at, deleted_at
4. WHAT DOES IT HOLD?   → content, args, result, metadata
5. WHAT DID IT COST?    → the four token columns, duration_ms
```

A table missing an answer is usually a bug waiting to happen. No lineage means you cannot trace causes.
No lifecycle means crashes strand rows invisibly. No accounting means you cannot bill.

---

## Part 19 — Agent queries, with their results

Twelve questions a real agent product must answer, each with the result computed from the Part 1 dataset.
Verify them by counting — that is how the tutorial started, and it still works.

### 1. The sidebar list

```sql
SELECT s.id, s.title, r.name AS role, s.status, s.message_count
FROM   sessions s
LEFT   JOIN roles r ON r.id = s.role_id
ORDER  BY s.last_activity_at DESC;
```

| id | title | role | status | message_count |
|---|---|---|---|---|
| 3 | Review PR #482 | Code Reviewer | running | 5 |
| 4 | Scratch notes | **NULL** | idle | 0 |
| 2 | Write README for API | Doc Writer | idle | 2 |
| 1 | Fix failing auth tests | Code Reviewer | idle | 4 |

`LEFT JOIN` keeps session 4, which has no role. An `INNER JOIN` would silently drop it — and a session
disappearing from the user's sidebar is the kind of bug that takes a week to find.

### 2. Tokens and message counts per session

```sql
SELECT s.id, s.title,
       count(m.id)                        AS messages,
       coalesce(sum(m.input_tokens),  0)  AS tokens_in,
       coalesce(sum(m.output_tokens), 0)  AS tokens_out
FROM   sessions s
LEFT   JOIN messages m ON m.session_id = s.id
GROUP  BY s.id, s.title
ORDER  BY s.id;
```

| id | title | messages | tokens_in | tokens_out |
|---|---|---|---|---|
| 1 | Fix failing auth tests | 4 | 4395 | 708 |
| 2 | Write README for API | 2 | 1200 | 380 |
| 3 | Review PR #482 | 5 | 3450 | 430 |
| 4 | Scratch notes | **0** | **0** | **0** |

Two `NULL` defences in one query. `count(m.id)` counts *matched messages*, so session 4 gets 0 — whereas
`count(*)` would count the row itself and return 1. And `coalesce(sum(...), 0)` turns the empty sum into 0
instead of `NULL` (Part 9).

### 3. Tool reliability

```sql
SELECT tool_name,
       count(*)                                    AS calls,
       count(*) FILTER (WHERE is_error)            AS failures,
       round(100.0 * count(*) FILTER (WHERE is_error) / count(*), 1) AS fail_pct,
       round(avg(duration_ms))                     AS avg_ms
FROM   tool_calls
GROUP  BY tool_name
ORDER  BY fail_pct DESC, avg_ms DESC;
```

| tool_name | calls | failures | fail_pct | avg_ms |
|---|---|---|---|---|
| bash | 1 | 1 | 100.0 | 8421 |
| grep | 1 | 0 | 0.0 | 156 |
| read_file | 2 | 0 | 0.0 | 38 |
| write_file | 1 | 0 | 0.0 | 22 |

This is the query that makes `tool_calls` worth having as a table. If the calls lived only inside
`messages.content` as JSON, answering it would require parsing every message ever written.

`FILTER` (Part 8) counts a subset without a second query. The older `sum(CASE WHEN ... THEN 1 ELSE 0 END)`
does the same thing less clearly.

### 4. Work that is still in flight

```sql
SELECT 'turn' AS kind, id, session_id, status FROM turns    WHERE status = 'running'
UNION ALL
SELECT 'message',       id, session_id, status FROM messages WHERE status = 'streaming';
```

| kind | id | session_id | status |
|---|---|---|---|
| turn | 4 | 3 | running |
| message | 11 | 3 | streaming |

Run this on startup. Every row is work that was interrupted — a user staring at a spinner that will never
resolve. This is the query that turns "the app feels flaky" into a specific list.

### 5. Cost per role

```sql
SELECT r.name,
       count(s.id)                          AS sessions,
       coalesce(sum(s.total_cost_usd), 0)   AS total_cost
FROM   roles r
LEFT   JOIN sessions s ON s.role_id = r.id
GROUP  BY r.name
ORDER  BY total_cost DESC;
```

| name | sessions | total_cost |
|---|---|---|
| Code Reviewer | 2 | 0.110920 |
| Doc Writer | 1 | 0.012400 |
| Data Analyst | **0** | **0.000000** |

Data Analyst has never been used. That is a *product* finding, and it only appears because of the
`LEFT JOIN` — with an inner join, the role you most need to know about would be invisible.

### 6. How many messages did each turn produce?

```sql
SELECT t.id AS turn_id, t.session_id, t.seq, t.status,
       count(m.id) AS messages, t.step_count, t.tool_call_count
FROM   turns t
LEFT   JOIN messages m ON m.turn_id = t.id
GROUP  BY t.id, t.session_id, t.seq, t.status, t.step_count, t.tool_call_count
ORDER  BY t.id;
```

| turn_id | session_id | seq | status | messages | step_count | tool_call_count |
|---|---|---|---|---|---|---|
| 1 | 1 | 1 | complete | 4 | 2 | 3 |
| 2 | 2 | 1 | complete | 2 | 1 | 0 |
| 3 | 3 | 1 | complete | 3 | 1 | 1 |
| 4 | 3 | 2 | running | 2 | 1 | 1 |

Turn 1 shows the agent loop clearly: 2 model calls, 3 tool calls, 4 messages, all from one user request.

### 7. The latest message in each session

```sql
SELECT session_id, seq, role, status, text_content
FROM (
  SELECT m.*, row_number() OVER (PARTITION BY session_id ORDER BY seq DESC) AS rn
  FROM messages m
) ranked
WHERE rn = 1
ORDER BY session_id;
```

| session_id | seq | role | status | text_content |
|---|---|---|---|---|
| 1 | 4 | assistant | complete | Found it. The test signs a token with exp in milliseconds… |
| 2 | 2 | assistant | complete | Here is a README for the auth module… |
| 3 | 5 | assistant | streaming | *(empty)* |

The single most useful window-function pattern (Part 13): rank inside each group, keep rank 1. Every chat
sidebar that shows a preview line uses exactly this.

### 8. Running token total inside a conversation

```sql
SELECT seq, role, input_tokens,
       sum(input_tokens) OVER (PARTITION BY session_id ORDER BY seq) AS cumulative
FROM   messages
WHERE  session_id = 1
ORDER  BY seq;
```

| seq | role | input_tokens | cumulative |
|---|---|---|---|
| 1 | user | 0 | 0 |
| 2 | assistant | 1482 | 1482 |
| 3 | user | 0 | 1482 |
| 4 | assistant | 2913 | 4395 |

The jump from 1,482 to 4,395 is the cost of an agent conversation: the second model call resends
everything from the first, plus the tool results. **Input tokens grow with the square of the conversation
length** unless you compact. This query is how you see it happening.

### 9. Which tools were requested in the same step?

```sql
SELECT tc.message_id, count(*) AS tools_in_one_message,
       string_agg(tc.tool_name, ', ' ORDER BY tc.id) AS tools
FROM   tool_calls tc
GROUP  BY tc.message_id
HAVING count(*) > 1;
```

| message_id | tools_in_one_message | tools |
|---|---|---|
| 2 | 2 | read_file, bash |

Message 2 requested two tools at once. That single fact is the cause of the most common aggregation bug in
agent analytics — shown in Part 21.

### 10. Sessions with no memories yet

```sql
SELECT s.id, s.title
FROM   sessions s
WHERE  NOT EXISTS (SELECT 1 FROM memories mem WHERE mem.session_id = s.id);
```

| id | title |
|---|---|
| 4 | Scratch notes |

`NOT EXISTS`, **not** `NOT IN`. Part 21 shows what `NOT IN` does here.

### 11. Turn duration and throughput

```sql
SELECT id, session_id, status, duration_ms,
       output_tokens,
       CASE WHEN duration_ms IS NULL THEN NULL
            ELSE round(output_tokens * 1000.0 / duration_ms, 1)
       END AS tokens_per_sec
FROM   turns
ORDER  BY id;
```

| id | session_id | status | duration_ms | output_tokens | tokens_per_sec |
|---|---|---|---|---|---|
| 1 | 1 | complete | 9890 | 708 | 71.6 |
| 2 | 2 | complete | 3100 | 380 | 122.6 |
| 3 | 3 | complete | 4200 | 240 | 57.1 |
| 4 | 3 | running | **NULL** | 190 | **NULL** |

The `CASE` guard prevents division by `NULL` on the still-running turn. `nullif(duration_ms, 0)` would
guard against division by zero the same way — a habit worth forming for every ratio you write.

### 12. Where did the time go in turn 1?

```sql
SELECT tc.tool_name, tc.status, tc.duration_ms,
       round(100.0 * tc.duration_ms / sum(tc.duration_ms) OVER (), 1) AS pct_of_tool_time
FROM   tool_calls tc
WHERE  tc.turn_id = 1
ORDER  BY tc.duration_ms DESC;
```

| tool_name | status | duration_ms | pct_of_tool_time |
|---|---|---|---|
| bash | error | 8421 | **99.3** |
| read_file | success | 34 | 0.4 |
| write_file | success | 22 | 0.3 |

Turn 1 took 9,890 ms, and 8,421 ms of it was a **failing** `bash` call. The user experienced a ten-second
wait for an error. `sum(...) OVER ()` with no `PARTITION BY` totals the whole result set, giving each row
its share — the standard "percent of total" idiom.

---

## Part 20 — Eight design patterns for agent tables

Generic patterns, each with the problem it solves. These are the reusable conclusions from Parts 18–19.

### 1. Give the client the ID, not the database

**Problem.** The app sends "start a turn", the network drops the response, the app retries. With
`SERIAL`/`AUTOINCREMENT` you now have two turns, and the user is billed twice.

```sql
-- Instead of:  id SERIAL PRIMARY KEY
CREATE TABLE turns (
    id TEXT PRIMARY KEY,        -- generated by the caller, before the request
    ...
);

INSERT INTO turns (id, session_id, seq, status)
VALUES ('turn_9f3a2c', 3, 3, 'running')
ON CONFLICT (id) DO NOTHING;    -- ← the retry is a no-op, not a duplicate
```

The primary key becomes the idempotency key, and the database enforces "at most once" for free.

**When not to:** high-volume rows nobody retries (log lines). `SERIAL` is smaller and gives free ordering.

### 2. Scope an external ID to where it is actually unique

**Problem.** `tool_calls.tool_use_id` comes from the model provider. Those IDs are unique **within one
request**, not globally. Used alone as a primary key, a later turn can collide with an earlier one — and
your insert silently does nothing.

```sql
PRIMARY KEY (turn_id, tool_use_id)      -- scope + id
```

**The checklist question:** for every ID that came from outside your system, finish the sentence
*"this is unique within ___"*. If the blank is not "the universe, forever", the scope belongs in the key.

### 3. Timestamps, never booleans, for anything a crash can strand

**Problem.** A worker sets `is_running = true`, then crashes. The flag is stuck true forever and nothing
can tell the difference between "working" and "dead".

```sql
-- Instead of:  is_running BOOLEAN DEFAULT false
started_at TIMESTAMPTZ          -- NULL = idle; a time = claimed then
```

```sql
-- Recovery becomes possible:
UPDATE turns SET status = 'interrupted'
 WHERE status = 'running' AND started_at < now() - interval '15 minutes';
```

A boolean throws away the information you need to recover. A timestamp keeps it.

### 4. Partial indexes on "not yet done" states

**Problem.** A worker polls for pending work in a table that grows forever. A full index on `status` grows
forever too, even though the pending set stays tiny.

```sql
CREATE INDEX idx_turns_running    ON turns    (started_at) WHERE status = 'running';
CREATE INDEX idx_messages_stream  ON messages (session_id) WHERE status = 'streaming';
CREATE INDEX idx_tools_pending    ON tool_calls (id)       WHERE status = 'pending';
```

Rows **leave** the index when they finish, so its size tracks the backlog, not the table. It stays small
enough to live in memory permanently.

**This is the highest-value index pattern in operational software.** If you remember one thing from
Part 10, make it this one.

### 5. Keep the raw payload, project out what you query

**Problem.** `messages.content` holds the tool requests as JSON. You need per-tool reliability stats and an
approval workflow. Neither is possible against JSON at any reasonable speed.

```
messages.content   ← the truth. Replays the exact API call. Never edited.
       │
       │ extract tool_use blocks on write
       ▼
tool_calls         ← the queryable index over it. Indexed, updatable, countable.
```

The duplication is intentional and correct: **the payload is for replay, the projection is for queries.**
Both are needed; neither alone is enough.

### 6. Version anything you serialize

**Problem.** `messages.content` block structure changes in v2 of your app. Old rows now deserialize into
something that *looks* valid and is not.

```sql
ALTER TABLE messages ADD COLUMN content_version INTEGER NOT NULL DEFAULT 1;
```

The reader checks the version before parsing and can migrate, refuse, or skip. Without it there is no way
to tell "old format" from "corrupt".

**Applies to:** message content blocks, cached embeddings (*which model produced this vector?*), saved
agent state, serialized settings. This is the most commonly forgotten column in the industry.

### 7. Denormalize what you display, never what you charge

```
sessions.message_count    ← display. Drift is cosmetic. Denormalize freely.
sessions.total_cost_usd   ← display. Recomputable from turns if it drifts.
turns.cost_usd            ← CHARGED. Written once, never derived, never updated.
```

The billing number must be immutable once written, because recomputing a bill from data that has since
been pruned or changed is how a billing dispute becomes unwinnable.

### 8. Store facts with their provenance

**Problem.** The agent asserts "you prefer TypeScript". The user asks *why do you think that?* and there is
no answer.

```sql
CREATE TABLE memories (
    id           BIGSERIAL PRIMARY KEY,
    session_id   BIGINT,
    content      TEXT NOT NULL,
    fingerprint  TEXT NOT NULL,        -- normalized hash → dedup by index lookup
    confidence   REAL NOT NULL DEFAULT 0.75,
    is_explicit  BOOLEAN NOT NULL DEFAULT false,   -- did the user SAY "remember this"?
    last_used_at TIMESTAMPTZ,          -- never used? evict it
    ...
);

CREATE TABLE memory_sources (         -- one fact, many pieces of evidence → 1:N, so a table
    memory_id  BIGINT NOT NULL REFERENCES memories(id) ON DELETE CASCADE,
    message_id BIGINT,
    is_active  BOOLEAN NOT NULL DEFAULT true
);
```

Each of those columns solves one problem:

| Column | Problem it solves |
|---|---|
| `fingerprint` | The agent re-extracts the same fact endlessly. An indexed hash makes dedup a lookup. |
| `confidence` | A guess and a stated fact should not be treated the same. |
| `is_explicit` | Users forgive wrong inferences and are angry about forgotten instructions. |
| `last_used_at` | Memories never retrieved are dead weight consuming context on every turn. |
| `memory_sources` | Answers "why do you think that?" with a join. |

---

## Part 21 — Ten mistakes, before and after

Each shows the wrong query, the result it actually produces, and the fix. All results come from Part 1's
dataset.

### 1. `WHERE` on the optional side of a `LEFT JOIN`

**Intent:** list all sessions, showing the role name only when the role uses Opus.

```sql
SELECT s.id, s.title, r.name
FROM   sessions s
LEFT   JOIN roles r ON r.id = s.role_id
WHERE  r.model = 'claude-opus-4-5';       -- ✗
```

| id | title | name |
|---|---|---|
| 1 | Fix failing auth tests | Code Reviewer |
| 3 | Review PR #482 | Code Reviewer |

**Two sessions vanished.** `WHERE` runs after the join, and `NULL = 'claude-opus-4-5'` is not true — so
every unmatched row is filtered out and the `LEFT JOIN` silently became an `INNER JOIN`.

```sql
SELECT s.id, s.title, r.name
FROM   sessions s
LEFT   JOIN roles r ON r.id = s.role_id AND r.model = 'claude-opus-4-5';   -- ✓
```

| id | title | name |
|---|---|---|
| 1 | Fix failing auth tests | Code Reviewer |
| 2 | Write README for API | **NULL** |
| 3 | Review PR #482 | Code Reviewer |
| 4 | Scratch notes | **NULL** |

**Rule:** conditions on the optional table belong in `ON`. Conditions in `WHERE` cancel the `LEFT`.

### 2. Aggregating across a one-to-many join

**Intent:** total input tokens across all messages that used a tool.

```sql
SELECT sum(m.input_tokens) AS total
FROM   messages m
JOIN   tool_calls tc ON tc.message_id = m.id;     -- ✗
```

| total |
|---|
| **9327** |

The true total across those messages is **7,845**. Message 2 has **two** tool calls, so the join produced
two rows for it and its 1,482 tokens were counted twice.

```sql
SELECT sum(m.input_tokens) AS total
FROM   messages m
WHERE  EXISTS (SELECT 1 FROM tool_calls tc WHERE tc.message_id = m.id);   -- ✓
```

| total |
|---|
| **7845** |

**Rule:** never aggregate a parent's numbers across a join to its children. Use `EXISTS`, or aggregate the
children in a subquery first.

### 3. `NOT IN` with a `NULL` in the subquery

**Intent:** which roles have never been used?

```sql
SELECT id, name FROM roles
WHERE id NOT IN (SELECT role_id FROM sessions);    -- ✗
```

| id | name |
|---|---|
| *(no rows)* | |

**Zero rows, always.** `sessions.role_id` contains a `NULL` (session 4). `3 NOT IN (1, 2, NULL)` evaluates
to `NULL`, never true, so nothing passes.

```sql
SELECT id, name FROM roles r
WHERE NOT EXISTS (SELECT 1 FROM sessions s WHERE s.role_id = r.id);   -- ✓
```

| id | name |
|---|---|
| 3 | Data Analyst |

**Rule:** use `NOT EXISTS`. `NOT IN` against a nullable column is a silent failure with no error message.

### 4. `count(*)` where you meant `count(column)`

```sql
SELECT s.id, count(*) AS messages           -- ✗
FROM   sessions s LEFT JOIN messages m ON m.session_id = s.id
GROUP  BY s.id ORDER BY s.id;
```

| id | messages |
|---|---|
| 1 | 4 |
| 2 | 2 |
| 3 | 5 |
| 4 | **1** |

Session 4 has no messages, but `count(*)` counts *rows produced by the join* — and the `LEFT JOIN` produced
one row with `NULL`s.

```sql
SELECT s.id, count(m.id) AS messages        -- ✓
```

| id | messages |
|---|---|
| 4 | **0** |

**Rule:** after a `LEFT JOIN`, always `count()` a column from the optional table. `count()` skips `NULL`s.

### 5. Sorting by a timestamp that ties

```sql
SELECT id, seq, role FROM messages WHERE session_id = 3 ORDER BY created_at;   -- ✗
```

Messages 8 and 9 share a millisecond, so their order is whatever the plan happens to produce. If they swap,
the API request has a tool *result* before its tool *request*, and the provider rejects the conversation.

```sql
ORDER BY seq;                        -- ✓  exact
ORDER BY created_at, id;             -- ✓  when you must sort by time, add a unique tiebreaker
```

**Rule:** a sort key that is not unique is not a sort key. Always append a tiebreaker.

### 6. Two token columns

```sql
-- ✗  cache tokens never recorded → 62% under-billed (Part 18)
input_tokens INTEGER, output_tokens INTEGER

-- ✓
input_tokens INTEGER, output_tokens INTEGER,
cache_read_tokens INTEGER NOT NULL DEFAULT 0,
cache_creation_tokens INTEGER NOT NULL DEFAULT 0
```

### 7. `is_running BOOLEAN`

```sql
-- ✗ a crash strands it true forever; nothing can detect staleness
is_running BOOLEAN DEFAULT false

-- ✓
started_at TIMESTAMPTZ, completed_at TIMESTAMPTZ    -- in flight = completed_at IS NULL
```

### 8. Soft delete with a non-partial `UNIQUE`

```sql
-- ✗ deleting "Scratch notes" means nobody can ever create that title again
CREATE UNIQUE INDEX ON sessions (title);

-- ✓
CREATE UNIQUE INDEX ON sessions (title) WHERE deleted_at IS NULL;
```

Users report this as *"I deleted it but it says the name is taken."*

### 9. `FLOAT` for money

```sql
-- ✗ 0.1 + 0.2 = 0.30000000000000004; errors compound across millions of turns
cost_usd FLOAT

-- ✓ exact decimal arithmetic
cost_usd NUMERIC(12, 6)
```

### 10. `TIMESTAMP` without a time zone

```sql
-- ✗ "was this 14:32 in Shanghai or 14:32 in London?" — unrecoverable once written
created_at TIMESTAMP

-- ✓
created_at TIMESTAMPTZ
```

Of every mistake in this list, this is the only one you cannot fix later, because the information needed to
fix it was never stored.

---

## Part 22 — Design your own agent schema

### The starter schema

Four tables. Enough for a real product, with none of the expensive lessons deferred.

```sql
-- ── 1. SESSION — one conversation ────────────────────────────────
CREATE TABLE sessions (
    id          BIGSERIAL PRIMARY KEY,
    user_id     BIGINT      NOT NULL,
    title       TEXT,
    summary                    TEXT,        -- context compaction (Part 18)
    last_summarized_message_id BIGINT,      -- …and its watermark
    message_count INTEGER    NOT NULL DEFAULT 0,   -- denormalized: display only
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at  TIMESTAMPTZ                 -- tombstone, not DELETE
);
CREATE INDEX idx_sessions_user ON sessions (user_id, updated_at DESC) WHERE deleted_at IS NULL;

-- ── 2. TURN — one user request, prompt → stop. THE BILLING UNIT ──
CREATE TABLE turns (
    id          TEXT PRIMARY KEY,           -- client-generated → retry-safe
    session_id  BIGINT      NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    seq         INTEGER     NOT NULL,
    status      TEXT        NOT NULL,       -- running/complete/failed/interrupted
    model       TEXT,                       -- price varies by model
    input_tokens          INTEGER NOT NULL DEFAULT 0,   -- ─┐
    output_tokens         INTEGER NOT NULL DEFAULT 0,   --  │ all four, from
    cache_read_tokens     INTEGER NOT NULL DEFAULT 0,   --  │ day one
    cache_creation_tokens INTEGER NOT NULL DEFAULT 0,   -- ─┘
    cost_usd    NUMERIC(12,6) NOT NULL DEFAULT 0,       -- charged: never re-derived
    error_code  TEXT,                       -- groupable
    error_message TEXT,                     -- human-readable
    started_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ,               -- NULL = in flight
    UNIQUE (session_id, seq)
);
CREATE INDEX idx_turns_session  ON turns (session_id, seq);
CREATE INDEX idx_turns_inflight ON turns (started_at) WHERE completed_at IS NULL;

-- ── 3. MESSAGE — the replay source. Append-only ──────────────────
CREATE TABLE messages (
    id          BIGSERIAL PRIMARY KEY,
    session_id  BIGINT  NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    turn_id     TEXT    REFERENCES turns(id),      -- groups tool_use with tool_result
    seq         INTEGER NOT NULL,                  -- explicit order, never a timestamp
    role        TEXT    NOT NULL,                  -- user | assistant  (API protocol)
    source      TEXT    NOT NULL,                  -- human | model | tool_result (reality)
    status      TEXT    NOT NULL DEFAULT 'complete',
    stop_reason TEXT,                              -- drives the agent loop
    content     JSONB   NOT NULL,                  -- typed blocks; the truth
    content_version INTEGER NOT NULL DEFAULT 1,    -- version what you serialize
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX idx_messages_seq    ON messages (session_id, seq);
CREATE INDEX        idx_messages_stream ON messages (session_id) WHERE status = 'streaming';

-- ── 4. TOOL_CALL — projected out of content so you can query it ──
CREATE TABLE tool_calls (
    turn_id     TEXT    NOT NULL REFERENCES turns(id) ON DELETE CASCADE,
    tool_use_id TEXT    NOT NULL,           -- provider id: unique WITHIN the turn only
    message_id  BIGINT  REFERENCES messages(id),
    tool_name   TEXT    NOT NULL,
    args        JSONB,
    result_summary JSONB,                   -- bounded; big payloads go elsewhere
    status      TEXT    NOT NULL,           -- pending/running/success/failed
    is_error    BOOLEAN NOT NULL DEFAULT false,
    duration_ms INTEGER,
    started_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ,
    PRIMARY KEY (turn_id, tool_use_id)      -- scoped key
);
CREATE INDEX idx_tool_calls_name    ON tool_calls (tool_name, started_at DESC);
CREATE INDEX idx_tool_calls_failed  ON tool_calls (started_at DESC) WHERE is_error;
```

That gives you correct billing, replayable history, queryable tool telemetry, retry safety, working
pagination, and interrupted-work detection. Add more only when a real need appears:

| Add a table for | When |
|---|---|
| `memories` + `memory_sources` | you extract durable facts about users |
| `llm_calls` | you need per-request latency or cache diagnostics |
| `checkpoints` | a single turn routinely runs longer than a minute |
| `artifacts` | turns produce files (store a URI, never the bytes) |

### The design checklist

**Identity**
- [ ] Can the client name a turn **before** creating it? (retry safety)
- [ ] For every external ID: *unique within what?* Is that scope in the key?

**Accounting**
- [ ] All four token kinds stored separately?
- [ ] Is the model recorded, so cost can be recomputed when prices change?
- [ ] Is the charged number `NUMERIC`, written once, never re-derived?

**Lifecycle**
- [ ] Is "in flight" derived from `completed_at IS NULL`, not a boolean?
- [ ] Is there a startup query that finds interrupted work?
- [ ] Does `status` separate *our* failure from *user cancellation*?

**History**
- [ ] Is message order an explicit integer?
- [ ] Can you rebuild the exact API payload for any past turn?
- [ ] Do `tool_use` and `tool_result` share a group key?
- [ ] Is there a compaction watermark?

**Deletion**
- [ ] Soft or hard — and if soft, is every `UNIQUE` **partial**?
- [ ] Is there a view that applies the filter by default?

**Operations**
- [ ] Does every "pending work" query have a matching partial index?
- [ ] Have you run `EXPLAIN` on your five hottest queries?
- [ ] Is `created_at` a `TIMESTAMPTZ`?

### Three exercises

**1 — Build it.** Create the four tables above. Insert Part 1's dataset into them. Re-run the twelve
queries from Part 19 and confirm you get the printed results. Any difference is a lesson.

**2 — Break it on purpose.** Each of these takes two minutes and teaches more than reading about it:

| Do this | Watch this happen |
|---|---|
| Add `WHERE r.model = '…'` to a `LEFT JOIN` | rows silently disappear |
| Join `messages` to `tool_calls` and `sum()` | totals inflate by 1,482 |
| `NOT IN (SELECT role_id FROM sessions)` | zero rows, no error |
| `UNIQUE (title)` without `WHERE deleted_at IS NULL` | recreating a deleted title fails |
| Set `status='streaming'`, kill the process | the row is stuck forever — then write the recovery `UPDATE` |

**3 — Find the bugs.** Three defects. Name them before reading on.

```sql
CREATE TABLE agent_runs (
    id            SERIAL PRIMARY KEY,
    session_id    INTEGER,
    is_running    BOOLEAN DEFAULT true,
    input_tokens  INTEGER,
    output_tokens INTEGER,
    tool_calls    JSONB,
    cost          FLOAT,
    created_at    TIMESTAMP DEFAULT now()
);
```

1. **`SERIAL` primary key** — a retried request creates a second row and double-charges. Needs a
   client-generated ID (Part 20 #1).
2. **`is_running BOOLEAN`** — a crash strands it `true` forever with no way to detect staleness. Needs
   timestamps (Part 20 #3).
3. **Two token columns** — cache tokens are never recorded, so cost is understated by most of the real
   usage (Part 18).

Bonus: `tool_calls JSONB` makes reliability stats a full scan (Part 20 #5); `cost FLOAT` compounds rounding
errors; `TIMESTAMP` without a zone is unrecoverable; `session_id` has no foreign key.

### What you have learned

The SQL in Parts 18–22 is not advanced. `CREATE TABLE`, a partial index, a composite primary key, a
`LEFT JOIN` — all of it is covered by Parts 4, 6, 7, and 10.

What makes a production schema hard is not syntax. It is knowing that a provider's tool ID is only unique
within one request, that cache tokens are priced 12× apart from fresh ones, that a boolean cannot survive a
crash, and that a summary is useless without a watermark.

That knowledge is not derivable from first principles. It is learned by building something, watching it
break, and writing down why. **Your migration files are where you write it down.** Put the reason at the
top of every one — the symptom that forced the change. Six months later, that sentence will be worth more
than the SQL beneath it.

## Part 23 — Security: injection, privileges, RLS, and PII

Parts 0–22 assumed every query was written by you and every value was trustworthy. Neither is true in an
agent product. This part is about the database as a **boundary** — the last place that can say no.

### The threat model, in one picture

An ordinary web app has one untrusted input: what the user typed. An agent app has four, and three of them
do not look like user input at all:

```
┌─ what the user typed ──────────────────────┐
│  "Review PR #482 for security issues."     │  obviously untrusted
└─────────────────┬──────────────────────────┘
                  │
┌─ what a tool fetched ──────────────────────┐
│  a web page, a file, a diff, an API body   │  ← lands in messages.content
│  attacker-controlled, arrives as           │     with role='user',
│  role = 'user', source = 'tool_result'     │     source='tool_result'
└─────────────────┬──────────────────────────┘
                  │
┌─ what the model wrote ─────────────────────┐
│  tool arguments, generated SQL, file paths │  ← the model was persuaded
│  (tool_calls.args)                         │     by the text above
└─────────────────┬──────────────────────────┘
                  │
┌─ what another user shared ─────────────────┐
│  a shared session, a team memory           │  ← crosses a tenant boundary
└─────────────────┬──────────────────────────┘
                  ▼
            your SQL layer
```

The chain that matters is the second one flowing into the third. A tool fetches a page; the page contains
text instructing the model to run a particular query; the model puts that text in `tool_calls.args`; your
code executes it. Nobody was "hacked" at any single step. This is **prompt injection becoming SQL
injection**, and the only reliable stop is at the database.

Look at `memories` row 3 in [Part 1](#part-1--the-dataset):

> *"PR 482 adds an unsanitized SQL query in the user lookup"*

The dataset has been carrying that sentence since Part 1. This part is what it means.

### Rule 1 — values never become SQL

The fatal pattern, in any language:

```typescript
// ❌ NEVER. sessionId is a string from somewhere.
const rows = await db.query(
  `SELECT * FROM messages WHERE session_id = ${sessionId} ORDER BY seq`
);
```

Give it `sessionId = "1 OR true"` and every message in the database comes back — every tenant, every
conversation. Give it `"1; UPDATE sessions SET user_id = 42"` and worse.

The fix is not escaping. It is never building the string:

```typescript
// ✅ the value travels beside the query, never inside it
const rows = await db.query(
  'SELECT * FROM messages WHERE session_id = $1 ORDER BY seq',
  [sessionId]
);
```

`$1` is a **placeholder** (also called a bind parameter). The driver sends the SQL text and the values as
separate fields of the wire protocol. PostgreSQL parses the query *before* it ever sees the value, so the
value cannot change the query's shape. `1 OR true` becomes a failed integer cast, which is exactly what you
want.

Everything else is a variation:

```sql
-- lists: one placeholder, an array — not string-joined IDs
SELECT id, title FROM sessions WHERE id = ANY($1);          -- $1 = [1, 3]

-- LIKE: build the pattern from the parameter, don't inject it into the pattern
SELECT id, title FROM sessions WHERE title ILIKE '%' || $1 || '%';

-- jsonb: parameterize the path AND the value
SELECT id FROM messages WHERE content @> $1::jsonb;         -- $1 = '[{"type":"tool_use"}]'

-- vectors: the embedding is a value like any other
SELECT id, content FROM memories ORDER BY embedding <=> $1 LIMIT 5;
```

### What placeholders cannot do

**A placeholder can stand for a value. It can never stand for an identifier** — a table name, a column name,
or the direction of a sort. This does not work, and no amount of quoting will make it work:

```sql
SELECT * FROM sessions ORDER BY $1 $2;   -- ❌ syntax error; $1 is a value, not a column
```

Sortable columns come from an allowlist in your code — a fixed map, never the user's string:

```typescript
// ✅ the user picks a key; your code owns the SQL
const SORTABLE = {
  recent: 'last_activity_at DESC',
  cost:   'total_cost_usd DESC',
  title:  'title ASC',
} as const;

const order = SORTABLE[req.sort] ?? SORTABLE.recent;   // unknown key → default, never passthrough
const rows = await db.query(
  `SELECT id, title FROM sessions WHERE user_id = $1 ORDER BY ${order} LIMIT $2`,
  [userId, limit]
);
```

The template literal is safe here **only** because `order` can never be anything but one of three constants
you wrote. That is the entire rule: interpolation is allowed only for values your own code chose.

If you must build identifiers inside the database — in a `DO` block or a function — use `format()` with the
right verbs:

```sql
-- %I quotes an identifier, %L quotes a literal. Never use %s for either.
EXECUTE format('CREATE INDEX ON %I (session_id)', table_name);
```

### Rule 2 — the agent's SQL tool gets its own role

Many agent products ship a `run_sql` tool: the model writes a query, you execute it, the rows come back as a
tool result. Once you do that, **the model is a user of your database**, and it is a user that can be talked
into things by any web page it reads.

Do not try to solve this by inspecting the SQL the model wrote. Query parsing to detect "dangerous" SQL is a
losing game — `pg_sleep`, `COPY … FROM PROGRAM`, `lo_import`, a comment that hides the rest of the line,
nested `WITH` that ends in `DELETE`. Solve it with privileges, which are enforced by the server and cannot be
argued with:

```sql
-- a role that can read three tables and nothing else
CREATE ROLE agent_readonly NOLOGIN;

REVOKE ALL ON SCHEMA public FROM PUBLIC;           -- start from zero, not from "everything"
GRANT USAGE ON SCHEMA public TO agent_readonly;
GRANT SELECT ON sessions, turns, messages TO agent_readonly;

-- explicitly not granted: tool_calls (the agent must not rewrite its own tool history),
-- memories (embeddings + extracted facts), roles (configuration), users (identity)

-- guardrails that apply to every statement this role runs
ALTER ROLE agent_readonly SET statement_timeout = '5s';
ALTER ROLE agent_readonly SET default_transaction_read_only = on;
ALTER ROLE agent_readonly SET idle_in_transaction_session_timeout = '10s';
```

Then run the tool's query as that role, on a connection your application owns:

```sql
BEGIN;
  SET LOCAL ROLE agent_readonly;    -- LOCAL = reverts at COMMIT/ROLLBACK
  -- the model's SQL runs here, with 5 seconds and read-only, no matter what it says
COMMIT;
```

`SET LOCAL` is the important word. Plain `SET ROLE` outlives the transaction and, on a pooled connection,
leaks into whatever the next request does — see the pooling trap below.

Three roles is the usual shape:

| Role | Can | Used by |
|---|---|---|
| `app_migrate` | `CREATE`/`ALTER`/`DROP`, owns the tables | migrations only, at deploy time |
| `app_runtime` | `SELECT`/`INSERT`/`UPDATE`/`DELETE` on its tables | your server, normal requests |
| `agent_readonly` | `SELECT` on a named subset | the model's SQL tool |

The common mistake is running the application as the table owner. Then a bug in one endpoint can
`DROP TABLE messages`, and every safety property above is decoration.

### Rule 3 — a forgotten `WHERE` must not leak another tenant

Every query in Parts 3–19 was written as if one user owned the whole database. Real products are
multi-tenant, and the [Part 22 starter schema](#part-22--design-your-own-agent-schema) already carries
`sessions.user_id` for exactly this reason. What it does not yet have is enforcement.

The problem with enforcing it in application code is that it is one `WHERE` clause per query, forever, on
every path, including the one written at 6pm on a Friday:

```sql
-- correct
SELECT id, title FROM sessions WHERE user_id = $1 ORDER BY last_activity_at DESC;
-- one word missing, and this is a data breach
SELECT id, title FROM sessions ORDER BY last_activity_at DESC;
```

**Row-Level Security** moves that filter into the table itself:

```sql
CREATE TABLE users (
    id         BIGSERIAL PRIMARY KEY,
    email      CITEXT NOT NULL UNIQUE,        -- citext: case-insensitive, so no duplicate signups
    monthly_budget_usd NUMERIC(12,6) NOT NULL DEFAULT 0,   -- enforced in Part 25
    spent_usd          NUMERIC(12,6) NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE sessions FORCE  ROW LEVEL SECURITY;   -- applies to the table owner too

CREATE POLICY sessions_own ON sessions
  USING       (user_id = current_setting('app.user_id')::bigint)   -- which rows are visible
  WITH CHECK  (user_id = current_setting('app.user_id')::bigint);  -- which rows may be written
```

`USING` filters reads, `UPDATE` targets, and `DELETE` targets. `WITH CHECK` validates rows being inserted or
updated — without it, a user could insert a row belonging to someone else and then never see it again.

The child tables inherit the restriction through their parent:

```sql
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;
CREATE POLICY messages_own ON messages
  USING (EXISTS (SELECT 1 FROM sessions s
                 WHERE s.id = messages.session_id
                   AND s.user_id = current_setting('app.user_id')::bigint));
```

That subquery runs per row, so `messages(session_id)` must be indexed — it already is, via
`idx_messages_seq`. **Always `EXPLAIN` a query after enabling RLS on it.** A policy is a filter the planner
has to satisfy; a missing index turns a fast lookup into a sequential scan with a correlated subquery.

Now the forgotten `WHERE` returns zero rows instead of everyone's.

**The pooling trap.** RLS reads `app.user_id` from the *connection*, and a pooled connection is reused by the
next request — a different user. Set it inside the transaction, always with `SET LOCAL`:

```typescript
await db.query('BEGIN');
await db.query('SET LOCAL app.user_id = $1', [userId]);   // dies at COMMIT
// ... all queries for this request ...
await db.query('COMMIT');
```

Set it without `LOCAL` and user B inherits user A's identity the moment the pool hands over the connection.
This is the single most common way a correct RLS setup still leaks.

Background workers legitimately cross tenants (compaction, embedding, cleanup). Give them a role with
`BYPASSRLS` rather than weakening the policy — and keep that role off any code path that serves a request.

### Rule 4 — decide what must never be written down

`messages.content` and `tool_calls.args` are the highest-risk columns in an agent product, because users
paste things into chat that they would never type into a form: API keys, private keys, customer records, an
entire `.env` file "so you can see the config." Tool arguments carry credentials by construction.

Three layers, in order of how much they actually help:

**1. Don't store it.** Redact before the `INSERT`, not after. Once the row exists it is also in your WAL,
your backups, your read replica, and the log line that printed the failing statement.

```sql
-- store the shape, not the secret
UPDATE tool_calls
SET args = jsonb_set(args, '{token}', '"[redacted]"')
WHERE args ? 'token';
```

**2. Store it encrypted, if you truly need it back.** `pgcrypto` encrypts a column with a key your database
never stores:

```sql
CREATE EXTENSION IF NOT EXISTS pgcrypto;

INSERT INTO tool_calls (turn_id, tool_use_id, tool_name, args_encrypted)
VALUES ($1, $2, $3, pgp_sym_encrypt($4, current_setting('app.data_key')));
```

Understand the price before choosing this: **an encrypted column cannot be indexed, searched, sorted, or
joined.** It is a locked box you can open by primary key. If you find yourself wanting `WHERE
args_encrypted LIKE …`, the answer is layer 1.

**3. Encryption at rest** (disk-level, what managed providers enable by default) protects against a stolen
disk and nothing else. It does not protect against a leaked connection string, which is the failure that
actually happens.

Two settings worth checking on day one, because both write user data to plain text files:

```sql
SHOW log_statement;        -- 'all' logs every query, values included → never in production
SHOW log_min_duration_statement;   -- slow-query logging also prints parameters
```

### Rule 5 — "delete" has two meanings, and they conflict

[Field 8](#field-8--soft-delete-why-delete-is-usually-the-wrong-verb) recommended soft delete, and for
product behavior it is right: users undo, support restores, foreign keys stay intact. But when a user
invokes a legal right to erasure, a `deleted_at` timestamp is not a deletion — the data is still there,
still in the backup, still readable by anyone with database access.

Both are needed, and they are different operations on different timelines:

| | Soft delete | Erasure |
|---|---|---|
| Statement | `UPDATE … SET deleted_at = now()` | `DELETE`, and backups age out |
| Purpose | product behavior — undo, restore | legal obligation |
| Latency | instant | a documented window (often 30 days) |
| Reaches backups | no | must |

The workable pattern is soft delete now, hard delete later, by a scheduled job:

```sql
-- runs nightly; the retention window is a business decision, written down in one place
DELETE FROM sessions
WHERE deleted_at < now() - interval '30 days';
-- turns, messages, tool_calls follow via ON DELETE CASCADE (Part 6)
```

For data you cannot practically chase through every backup, **crypto-shredding** is the escape hatch:
encrypt each user's sensitive columns under a per-user key, and erase the key. The ciphertext may survive in
old backups; without the key it is noise. This is the one case where layer 2 above earns its cost.

### The rules that matter most

1. **Values are parameters, never string concatenation.** Identifiers come from an allowlist in your code.
2. **The agent's SQL tool gets a read-only role with a `statement_timeout`** — enforced by the server, not by
   inspecting the model's SQL.
3. **`SET LOCAL`, never `SET`**, for anything identity-related on a pooled connection.
4. **RLS is the backstop for the `WHERE` clause you will eventually forget** — and `EXPLAIN` after enabling
   it.
5. **Redact before `INSERT`.** A secret that reaches a row also reaches the WAL, the replica, and the backup.
6. **Soft delete is product behavior; erasure is a scheduled hard delete.** Ship both.

### The security checklist

- [ ] Zero string-concatenated SQL — grep the codebase for `` `SELECT `` and `` `INSERT ``
- [ ] Sort/filter column names resolved through a fixed map
- [ ] Application connects as a non-owner role; migrations use a separate role
- [ ] `run_sql`-style tools execute under a read-only role inside `SET LOCAL ROLE`
- [ ] `statement_timeout` and `idle_in_transaction_session_timeout` set per role
- [ ] Every tenant-scoped table has RLS enabled **and** `FORCE`d
- [ ] `app.user_id` is set with `SET LOCAL`, inside the request transaction
- [ ] `EXPLAIN` re-run on hot queries after enabling RLS
- [ ] A written list of what is never stored in `content` / `args`, and a redaction step that enforces it
- [ ] `log_statement` is not `all` in production
- [ ] A retention job hard-deletes soft-deleted rows on a documented schedule

---
## Part 24 — Scale: what breaks between 1,000 rows and 100,000,000

Every query in this tutorial is correct. On the eleven-row dataset, every one of them is also fast. This
part is about the queries that stay correct and stop being fast, and about the failure modes that only
appear once more than one worker is running.

The agent-specific pressure is unusual: `messages` and `tool_calls` grow forever, are written far more often
than read, and are updated repeatedly while a turn is in flight. Very few applications have that shape.

> From here on, `tool_calls` means the [Part 22](#part-22--design-your-own-agent-schema) starter schema —
> composite key `(turn_id, tool_use_id)`, arguments in `args`. Part 1's display version used a single `id`
> and `input`. Same table, the shipping shape.

### 1. Pagination: `OFFSET` is a trap with a countdown

[Part 3](#part-3--reading-data-select) taught `LIMIT` and `OFFSET`, which is how everyone starts:

```sql
SELECT id, seq, text_content FROM messages
WHERE session_id = 3 ORDER BY seq DESC LIMIT 2 OFFSET 4;
```

The problem is what the database must do to honor `OFFSET 4`: **produce the first four rows and throw them
away.** `OFFSET 50000` reads and discards fifty thousand rows to return two. Page 1 is instant, page 900 is a
timeout, and the user who scrolls back through a long conversation is the one who finds it.

Keyset pagination — also called cursor or seek pagination — remembers *where you stopped* instead of *how
many you skipped*:

```sql
-- page 1: no cursor yet
SELECT id, seq, text_content FROM messages
WHERE session_id = 3
ORDER BY seq DESC
LIMIT 2;
```

**Result:**

| id | seq | text_content |
|---|---|---|
| 11 | 5 | *(empty — still streaming)* |
| 10 | 4 | The diff adds an unsanitized query. Let me check the caller. |

```sql
-- page 2: pass back the last seq you saw (4), not an offset
SELECT id, seq, text_content FROM messages
WHERE session_id = 3 AND seq < 4
ORDER BY seq DESC
LIMIT 2;
```

**Result:**

| id | seq | text_content |
|---|---|---|
| 9 | 3 | *(empty)* |
| 8 | 2 | Let me read the diff. |

The `WHERE` clause is now an index seek. `idx_messages_seq` on `(session_id, seq)` jumps straight to the
right position, and **page 900 costs exactly what page 1 costs.**

When the sort key is not unique, include a tiebreaker so the cursor cannot stall or skip:

```sql
-- sorting sessions by activity: last_activity_at can tie, id cannot
SELECT id, title, last_activity_at FROM sessions
WHERE user_id = $1
  AND (last_activity_at, id) < ($2, $3)     -- row comparison: the whole tuple, in order
ORDER BY last_activity_at DESC, id DESC
LIMIT 30;
```

That `(a, b) < (x, y)` form is a **row comparison**, and it is the piece people usually write incorrectly as
`a <= x AND b < y`, which silently drops rows. It also matches a composite index on
`(user_id, last_activity_at DESC, id DESC)` exactly.

| | `OFFSET` | Keyset |
|---|---|---|
| Cost of page N | grows linearly with N | constant |
| Jump to page 900 | supported | not supported (by design) |
| Rows inserted while paging | duplicates and skips | stable |
| Right for | small, fixed result sets | feeds, chat history, logs, anything infinite-scrolled |

### 2. N+1: the app is slow and every query is fast

This is the performance bug that profilers hide, because no individual query is slow. The sidebar wants each
session with its most recent message:

```typescript
// ❌ 1 + N queries. With 200 sessions, 201 round trips.
const sessions = await db.query('SELECT id, title FROM sessions WHERE user_id = $1', [userId]);
for (const s of sessions.rows) {
  s.lastMessage = await db.query(
    'SELECT text_content FROM messages WHERE session_id = $1 ORDER BY seq DESC LIMIT 1', [s.id]
  );
}
```

Each query takes 0.4ms and the endpoint takes 300ms, because 200 network round trips cost more than all the
work combined. **The metric that matters is queries per request, not milliseconds per query.**

The fix is `LATERAL` — a join whose right side may reference the left side, which is exactly what "for each
session, the top 1 message" means:

```sql
SELECT s.id, s.title, m.seq, m.text_content
FROM   sessions s
LEFT JOIN LATERAL (
  SELECT seq, text_content
  FROM   messages
  WHERE  session_id = s.id
  ORDER  BY seq DESC
  LIMIT  1                    -- ← the per-session limit an ordinary JOIN cannot express
) m ON true
ORDER BY s.last_activity_at DESC;
```

**Result:**

| id | title | seq | text_content |
|---|---|---|---|
| 3 | Review PR #482 | 5 | *(empty — still streaming)* |
| 4 | Scratch notes | **NULL** | **NULL** |
| 2 | Write README for API | 2 | Here is a README for the auth module... |
| 1 | Fix failing auth tests | 4 | Found it. The test signs a token with exp in milliseconds... |

`LEFT JOIN LATERAL … ON true` keeps session 4, which has no messages at all — the same reason `LEFT JOIN`
existed in [Part 7](#part-7--join). One query, 201 → 1.

Three ways to collapse an N+1, and when each is right:

| Shape | Use when |
|---|---|
| `WHERE id = ANY($1)` — one query, all children, group in code | you want *all* children |
| `DISTINCT ON (session_id) … ORDER BY session_id, seq DESC` | you want exactly one child per parent ([Part 13](#part-13--window-functions)) |
| `LEFT JOIN LATERAL (… LIMIT n)` | you want the top *n* per parent, or parents with none |

### 3. Tables that grow forever: partitioning and retention

`messages` never shrinks. At 100M rows, three things degrade together: index size exceeds memory, `VACUUM`
takes hours, and deleting old data with `DELETE` writes as much WAL as inserting it did.

**Declarative partitioning** splits one logical table into physical children:

```sql
CREATE TABLE messages (
    id          BIGSERIAL,
    session_id  BIGINT      NOT NULL,
    seq         INTEGER     NOT NULL,
    role        TEXT        NOT NULL,
    content     JSONB       NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (id, created_at)          -- ← note: the partition key must be in the key
) PARTITION BY RANGE (created_at);

CREATE TABLE messages_2026_07 PARTITION OF messages
  FOR VALUES FROM ('2026-07-01') TO ('2026-08-01');
CREATE TABLE messages_2026_08 PARTITION OF messages
  FOR VALUES FROM ('2026-08-01') TO ('2026-09-01');
```

A query with `created_at` in the `WHERE` clause touches one partition; the planner calls this **partition
pruning**, and `EXPLAIN` shows the others were never opened. Retention stops being a `DELETE` at all:

```sql
DROP TABLE messages_2026_07;          -- instant, no WAL, no vacuum, no bloat
-- or keep it queryable but detached from the hot set:
ALTER TABLE messages DETACH PARTITION messages_2026_07;
```

**The constraint that decides your partition key.** A unique index on a partitioned table must contain the
partition key. Partitioning by `created_at` therefore turns `UNIQUE (session_id, seq)` — the invariant that
made ordering trustworthy in [Field 3](#field-3--seq-why-order-is-an-integer-not-a-timestamp) — into
`UNIQUE (session_id, seq, created_at)`, which is a weaker promise: two rows could share `(session_id, seq)`
in different months.

That is not a detail to discover in production. Choose deliberately:

| Partition by | Retention | `UNIQUE (session_id, seq)` | Choose when |
|---|---|---|---|
| `RANGE (created_at)` | `DROP` a month — instant | weakened; must include `created_at` | old conversations expire |
| `HASH (session_id)` | ordinary `DELETE` | intact — key includes `session_id` | data is kept, but one table is too big |
| not partitioned | ordinary `DELETE` | intact | **under ~50M rows — start here** |

Partitioning is not free: more planning time, more index maintenance, cross-partition queries that scan
everything. Do not reach for it early. Do decide your key before the table is too big to rewrite.

### 4. Update churn, dead rows, and why `VACUUM` matters here

PostgreSQL never modifies a row in place. `UPDATE` writes a **new** version and marks the old one dead;
`VACUUM` reclaims the space later. Most applications barely notice. An agent application is the exception,
because `tool_calls.status` walks `pending → running → success` and `messages.status` walks
`streaming → complete` — several updates per row, on the highest-volume tables you have.

```sql
-- how much of each table is garbage right now
SELECT relname,
       n_live_tup,
       n_dead_tup,
       round(100.0 * n_dead_tup / nullif(n_live_tup + n_dead_tup, 0), 1) AS dead_pct,
       last_autovacuum
FROM   pg_stat_user_tables
ORDER  BY n_dead_tup DESC;
```

Above roughly 20% dead, every sequential scan is reading a fifth of nothing, and indexes have grown to match.

Two habits keep churn cheap:

**Keep the big column out of the hot row.** An update can be a **HOT update** — new version on the same page,
indexes untouched — only if no indexed column changed *and* the page has room. A row carrying a 40KB `content`
payload fills its page, so every status update lands on a new page and touches every index. This is the
mechanical reason [Pattern 5](#part-20--eight-design-patterns-for-agent-tables) says to keep the raw payload
separate from the fields you query and update.

**Never leave a transaction open.** `VACUUM` cannot reclaim any row version newer than the oldest running
transaction — one forgotten `BEGIN` in a psql window stops cleanup **database-wide**:

```sql
SELECT pid, state, now() - xact_start AS open_for, left(query, 60)
FROM   pg_stat_activity
WHERE  state <> 'idle' AND xact_start < now() - interval '5 minutes'
ORDER  BY xact_start;
```

This is [Part 11](#part-11--transactions)'s "never make a network call inside a transaction" seen from the
storage side: the 45-second model call does not just hold locks, it also freezes garbage collection for
everything.

For a table you update constantly, leave room on each page so HOT updates can land:

```sql
ALTER TABLE tool_calls SET (fillfactor = 85);           -- reserve 15% for new row versions
ALTER TABLE tool_calls SET (autovacuum_vacuum_scale_factor = 0.02);  -- vacuum at 2% dead, not 20%
```

### 5. Loading a lot of rows: `COPY`, not `INSERT`

Backfilling embeddings after a model change ([Part 16](#part-16--pgvector)) means writing every row in
`memories` again. One `INSERT` per row spends its time on round trips:

| Method | 100,000 rows |
|---|---|
| `INSERT` one row per statement | minutes to hours |
| Multi-row `INSERT` (1,000 values per statement) | ~10× faster |
| `COPY` | ~10× faster again |

```sql
COPY memories (session_id, kind, content, embedding, embedding_model)
FROM STDIN WITH (FORMAT csv);
```

`COPY` streams rows over one statement with no per-row parsing. In node-postgres it is `pg-copy-streams`; in
psql, `\copy` reads a client-side file.

Two rules for large loads:

- **Drop the vector index, load, rebuild.** Maintaining an HNSW index during a bulk load is dramatically
  slower than building it once at the end — and the rebuild is better balanced.
- **`ANALYZE` afterward.** The planner works from statistics; after a large load they describe a table that
  no longer exists, and you get a bad plan for a good query.

### 6. Deadlocks: two workers, two rows, opposite order

Everything so far assumed one writer. With a pool of workers claiming tool calls
([Part 15](#part-15--postgresql-specifics)), this happens on its own:

```
Worker A                                  Worker B
BEGIN;                                    BEGIN;
UPDATE sessions   SET … WHERE id = 3;     UPDATE tool_calls SET … WHERE turn_id = 4 …;
                                          UPDATE sessions   SET … WHERE id = 3;   ← waits for A
UPDATE tool_calls SET … WHERE turn_id = 4 …;                                      ← waits for B
                          ▲
        both wait forever; PostgreSQL detects the cycle and kills one:
        ERROR:  deadlock detected (SQLSTATE 40P01)
```

Nothing here is a bug in either worker. The deadlock exists only in their *interleaving*, which is why it
passes every test and appears in production under load.

Two defenses, both required:

**Always take locks in the same order.** Pick one — parent before child, or ascending primary key — write it
down, and apply it everywhere. Worker B updating `sessions` first would have made this impossible.

```sql
-- claiming several tool calls at once: deterministic order, so two workers cannot interleave
SELECT * FROM tool_calls
WHERE status = 'pending'
ORDER BY turn_id, tool_use_id          -- ← the ordering IS the defense
FOR UPDATE SKIP LOCKED
LIMIT 10;
```

**Retry the transaction.** `40P01` (deadlock) and `40001` (serialization failure, promised in
[Part 11](#part-11--transactions)) are both *transient* — the same transaction, retried, usually succeeds:

```typescript
async function withRetry(fn, attempts = 3) {
  for (let i = 0; i < attempts; i++) {
    try { return await fn(); }
    catch (e) {
      if (e.code !== '40001' && e.code !== '40P01') throw e;   // only these two
      await sleep(50 * 2 ** i + Math.random() * 50);           // backoff + jitter
    }
  }
  throw new Error('retries exhausted');
}
```

The retry must wrap the **whole transaction**, including the reads. Retrying only the failed statement
re-uses values from a snapshot that no longer exists.

### 7. Advisory locks: "only one of these at a time"

Sometimes the thing you must not do twice is not a row. Two workers summarizing the same session
([Field 9](#field-9--the-summary-and-its-watermark)) both read the same watermark, both summarize, and one
result is silently discarded — money spent for nothing, and the watermark advances twice.

An **advisory lock** is a lock on a number you choose, with no row behind it:

```sql
BEGIN;
-- try to claim session 3; returns false immediately if another worker holds it
SELECT pg_try_advisory_xact_lock(3);
-- ... summarize, UPDATE sessions SET summary = …, last_summarized_message_id = … ...
COMMIT;   -- lock released automatically
```

**Result:** `true` for the first worker, `false` for the second, which then skips the session instead of
duplicating the work.

Use the `xact` variants (`pg_try_advisory_xact_lock`), which release at `COMMIT` or `ROLLBACK`. The
session-scoped versions survive until explicitly unlocked or the connection closes — and on a pooled
connection, that means the lock outlives the request that took it.

| Mechanism | Locks | Right for |
|---|---|---|
| `FOR UPDATE` | an existing row | "no one else may change this row" |
| `FOR UPDATE SKIP LOCKED` | an existing row, non-blocking | queue workers claiming different jobs |
| `pg_try_advisory_xact_lock(n)` | a number you invent | "only one worker may do this job" — no row required |

### 8. `LISTEN` / `NOTIFY`: stop polling

Two polling loops appear in every agent product: the UI asking "is there a new message?" and the worker
asking "is there a pending tool call?" Both are queries that mostly return nothing, forever, on every
instance.

PostgreSQL delivers events on a channel instead:

```sql
-- writer: after inserting a streaming chunk
NOTIFY message_stream, '{"session_id":3,"message_id":11}';

-- or from inside a statement, when the payload comes from the row
SELECT pg_notify('message_stream', json_build_object('session_id', 3, 'message_id', 11)::text);
```

```sql
-- reader: one dedicated connection, not from the pool
LISTEN message_stream;
```

The notification fires **on commit**, so listeners never see a message that later rolled back — a guarantee
an external queue cannot give you without extra work.

Three constraints to respect: payloads are capped at 8000 bytes (send an ID, not the content); a listener
needs its own connection outside the pool; and if the listener is down when the event fires, the event is
gone. So use `NOTIFY` to say *"wake up and look"*, and let the worker's own query be the source of truth:

```sql
-- woken by NOTIFY, the worker still claims work the durable way
UPDATE tool_calls SET status = 'running', started_at = now()
WHERE (turn_id, tool_use_id) = (
  SELECT turn_id, tool_use_id FROM tool_calls
  WHERE status = 'pending' ORDER BY started_at
  FOR UPDATE SKIP LOCKED LIMIT 1
)
RETURNING turn_id, tool_use_id, tool_name, args;
```

That combination — `NOTIFY` for latency, `SKIP LOCKED` for correctness — is a complete job system, and it is
why many agent products never add Redis.

### 9. Connection pooling when a turn lasts 45 seconds

[Part 17](#part-17--the-ecosystem-architecture) said a pool is mandatory. The agent-specific failure is
subtler than running out of connections: **a connection held across the model call.**

```
❌ checkout ──BEGIN── INSERT ──[ 45s model call ]── INSERT ──COMMIT── release
   one user occupies a pooled connection for 45 seconds; 20 users exhaust a pool of 20

✅ checkout ── INSERT ── release
              [ 45s model call — holding nothing ]
   checkout ── INSERT ── release
```

Same rule as [Part 11](#part-11--transactions), now with a second reason: it is not only locks and vacuum,
it is the connection itself. A pool sized for *concurrent queries* is small; a pool sized for *concurrent
users* is a server on fire.

Sizing is counter-intuitive: **more connections than cores makes throughput worse**, because the connections
compete for the same CPUs and lock manager. `(cores × 2) + effective_spindles` is the usual starting point —
10–20 for a typical server, regardless of how many users you have.

If you put PgBouncer in front, know which mode you are in:

| Mode | Connection returned to pool | Consequence |
|---|---|---|
| `session` | at disconnect | safest; least pooling benefit |
| `transaction` | at `COMMIT` | **the common choice.** Session state does not survive: plain `SET`, `LISTEN`, and session-level advisory locks all break |
| `statement` | after every statement | no multi-statement transactions at all |

Transaction mode is the reason [Part 23](#part-23--security-injection-privileges-rls-and-pii) insists on
`SET LOCAL` for `app.user_id`, and why this part insists on the `xact` advisory-lock variants. Written that
way, your code works identically with or without PgBouncer.

### The scale checklist

- [ ] Every infinite list paginates by keyset, not `OFFSET` — with a unique tiebreaker in the sort
- [ ] No loop issues one query per row; count queries per request, not milliseconds per query
- [ ] Partition key decided **before** `messages` gets large — and its effect on `UNIQUE (session_id, seq)` understood
- [ ] `n_dead_tup` watched on `messages` and `tool_calls`; no transaction stays open across a model call
- [ ] Large payloads live outside the row you update on every status change
- [ ] Bulk loads use `COPY`, drop-and-rebuild vector indexes, and end with `ANALYZE`
- [ ] Every worker takes locks in one documented order, and retries `40001` / `40P01` at the transaction level
- [ ] "Only one worker per session" enforced by `pg_try_advisory_xact_lock`, not by hoping
- [ ] Workers are woken by `NOTIFY` but claim work with `SKIP LOCKED`
- [ ] The pool is sized to cores, and no connection is held across a model call

---
## Part 25 — Operations: changing it, watching it, restoring it

A schema is not finished when it is designed. It is changed weekly, by people in a hurry, while it is
serving traffic. This part is the day-two material: how to change a live table without an outage, what to
look at when something is slow, and what "we have backups" has to mean to be true.

### 1. Migrations that do not take the site down

[Part 17](#part-17--the-ecosystem-architecture) covered what migrations are. This is why the safe ones look
strange.

**The lock queue is the whole problem.** `ALTER TABLE` needs an `ACCESS EXCLUSIVE` lock. If a long-running
`SELECT` is holding the table, the `ALTER` waits — and *every query that arrives after it* waits behind the
`ALTER`, including the fast ones. A migration that takes 2ms of actual work causes a five-minute outage,
because it queued behind one slow report.

```sql
-- ✅ never wait more than 3 seconds for the lock; fail instead of forming a queue
SET lock_timeout = '3s';
ALTER TABLE sessions ADD COLUMN archived_at TIMESTAMPTZ;
```

If it times out, retry in a minute. A failed migration is an inconvenience; a lock queue is an outage.

**Constraints in two steps.** Adding `NOT NULL` or a `CHECK` normally scans the whole table under that
exclusive lock. Split it:

```sql
-- step 1: instant — new and modified rows are checked, existing rows are not
ALTER TABLE turns ADD CONSTRAINT turns_cost_nonneg CHECK (cost_usd >= 0) NOT VALID;

-- step 2: scans the table, but takes only a SHARE UPDATE EXCLUSIVE lock — writes continue
ALTER TABLE turns VALIDATE CONSTRAINT turns_cost_nonneg;
```

**Indexes concurrently.** `CREATE INDEX` blocks writes for its whole build; `CONCURRENTLY` does not. It
cannot run inside a transaction, so it needs its own migration file — and if it fails it leaves an invalid
index behind that must be dropped before retrying:

```sql
CREATE INDEX CONCURRENTLY idx_messages_created ON messages (created_at);

-- after a failure:
SELECT indexrelid::regclass FROM pg_index WHERE NOT indisvalid;
DROP INDEX CONCURRENTLY idx_messages_created;
```

**Renames need five deploys, not one.** `ALTER TABLE … RENAME COLUMN` is instant in the database and
catastrophic in the application, because the old code and the new code are both running during a rolling
deploy. The expand-contract sequence:

```
1. add the new column                 (old code unaffected)
2. write to both columns              (deploy)
3. backfill in batches                (no long transaction — see below)
4. read from the new column           (deploy)
5. drop the old column                (a later deploy, once nothing reads it)
```

Backfills run in batches for the same reason: one `UPDATE` over 50M rows is a single transaction that blocks
`VACUUM` (Part 24) and doubles the table's size in dead rows.

```sql
-- repeat until zero rows are affected
UPDATE messages SET content_v2 = transform(content)
WHERE id IN (SELECT id FROM messages WHERE content_v2 IS NULL LIMIT 5000);
```

| Change | Safe as written? | Do this instead |
|---|---|---|
| `ADD COLUMN` nullable, no default | ✅ instant | — |
| `ADD COLUMN … DEFAULT <constant>` | ✅ instant (PG 11+) | — |
| `ADD COLUMN … DEFAULT now()` | ❌ rewrites the table | add, backfill in batches, then set the default |
| `SET NOT NULL` | ❌ full scan under exclusive lock | `CHECK … NOT VALID` → `VALIDATE` → then `SET NOT NULL` |
| `CREATE INDEX` | ❌ blocks writes | `CREATE INDEX CONCURRENTLY`, own file |
| `RENAME COLUMN` | ❌ breaks the running deploy | expand-contract, five steps |
| `DROP COLUMN` | ✅ instant (metadata only) | but only after nothing reads it |
| changing a column's type | ❌ full rewrite | new column, backfill, swap |

### 2. The five queries you run when something is wrong

Learn these as a set. Together they answer "what is happening right now" and "what has been expensive all
week."

```sql
-- 1. what is running, and for how long
SELECT pid, now() - query_start AS runtime, state, left(query, 80) AS query
FROM   pg_stat_activity
WHERE  state <> 'idle'
ORDER  BY query_start;
```

```sql
-- 2. who is blocking whom (the answer when everything is "slow" at once)
SELECT pid, pg_blocking_pids(pid) AS blocked_by, left(query, 60) AS query
FROM   pg_stat_activity
WHERE  cardinality(pg_blocking_pids(pid)) > 0;
-- last resort, once you know what it is:  SELECT pg_cancel_backend(pid);
```

```sql
-- 3. where the server actually spends its time (needs pg_stat_statements)
SELECT calls,
       round(total_exec_time::numeric, 1) AS total_ms,
       round(mean_exec_time::numeric, 2)  AS mean_ms,
       left(query, 70) AS query
FROM   pg_stat_statements
ORDER  BY total_exec_time DESC
LIMIT  10;
```

The ranking is by **total** time, not mean. A 3ms query called 400,000 times costs more than a 4-second
report run twice, and only one of them is worth your afternoon.

```sql
-- 4. indexes nobody uses — they cost you on every INSERT and UPDATE
SELECT relname AS table, indexrelname AS index,
       pg_size_pretty(pg_relation_size(indexrelid)) AS size, idx_scan AS scans
FROM   pg_stat_user_indexes
WHERE  idx_scan = 0 AND indexrelname NOT LIKE '%_pkey'
ORDER  BY pg_relation_size(indexrelid) DESC;
```

```sql
-- 5. tables being read sequentially when they should be indexed
SELECT relname, seq_scan, seq_tup_read, idx_scan,
       n_live_tup, n_dead_tup
FROM   pg_stat_user_tables
WHERE  seq_scan > idx_scan AND n_live_tup > 10000
ORDER  BY seq_tup_read DESC;
```

Query 5 is how you find the missing index that [Part 14](#part-14--explain) would confirm — `pg_stat` tells
you *where* to look, `EXPLAIN` tells you *why*.

### 3. Backups, and the sentence that makes them real

`pg_dump` ([Part 17](#part-17--the-ecosystem-architecture)) is a logical snapshot: portable, slow to restore,
and it loses everything written after it ran. That is fine for a development copy and insufficient for a
product that charges money.

| | `pg_dump` | PITR (WAL archiving) | Read replica |
|---|---|---|---|
| Restores to | the moment of the dump | **any second you choose** | not a backup at all |
| Data lost | up to 24 hours | seconds | zero — including the `DROP TABLE`, replicated instantly |
| Protects against | disk loss | disk loss **and** a bad `DELETE` | node failure only |

The distinction that costs people their data: **a replica is not a backup.** It faithfully reproduces your
mistake in under a second. Point-in-time recovery — a base backup plus the WAL stream — is what lets you say
"restore to 14:31, just before the migration."

```bash
# what managed providers (RDS, Neon, Supabase) run for you; verify the retention window and TEST it
pg_basebackup -D /backup/base -Fp -Xs -P
# + archive_mode = on, archive_command = '...'   → recovery to any point in the retained window
```

And the sentence:

> **An untested backup is not a backup.** Restore it, on a schedule, into a scratch database, and run one
> real query against the result.

A restore drill takes twenty minutes and is the only thing that distinguishes a backup from a file.

### 4. `now()` is frozen — and it silently zeroes your metrics

`now()` returns the time the **transaction** started, and returns the same value for the rest of it. That
is the correct behavior, and it is why `created_at` values inside one transaction agree with each other.

It also means this measures nothing:

```sql
BEGIN;
  UPDATE turns SET started_at = now() WHERE id = 4;
  -- ... work ...
  UPDATE turns SET duration_ms = EXTRACT(EPOCH FROM (now() - started_at)) * 1000 WHERE id = 4;
COMMIT;
-- duration_ms = 0, always. Both now() calls returned the same instant.
```

```sql
-- what the clock actually does inside one transaction
SELECT now() AS transaction_start, clock_timestamp() AS wall_clock;
```

| Function | Returns | Use for |
|---|---|---|
| `now()` / `CURRENT_TIMESTAMP` | transaction start; frozen | `created_at`, `updated_at`, anything that should agree across a transaction |
| `statement_timestamp()` | start of the current statement | long multi-statement transactions |
| `clock_timestamp()` | actual wall clock, moves | measuring elapsed time |

The dataset's `turns.duration_ms = 9890` is a real measurement, so it was taken with something that moves.
Two ways to get it right: measure in the application (start and end are separate transactions anyway — see
[Part 11](#part-11--transactions)), or use `clock_timestamp()`.

### 5. Enforcing a budget when two turns start at once

`sessions.total_cost_usd` and `turns.cost_usd` record what was spent. Enforcing a cap is a different problem,
and the obvious version has a race:

```sql
-- ❌ two turns starting simultaneously both read $9.80, both proceed, user ends at $11.20
SELECT spent_usd FROM users WHERE id = 7;          -- app compares to the limit
INSERT INTO turns …;
```

Do the check and the write in one statement, and let the row lock serialize them:

```sql
UPDATE users
SET    spent_usd = spent_usd + $2
WHERE  id = $1
  AND  spent_usd + $2 <= monthly_budget_usd        -- ← the check, inside the write
RETURNING spent_usd, monthly_budget_usd;
```

**Zero rows returned means the budget would have been exceeded** — nothing was written, and no separate read
happened that another session could have invalidated. Same shape as the idempotent upsert in
[Part 15](#part-15--postgresql-specifics): make the condition part of the statement, never a step before it.

Belt and braces, so no code path can ever write past the cap:

```sql
ALTER TABLE users ADD CONSTRAINT users_within_budget
  CHECK (spent_usd <= monthly_budget_usd);
```

### 6. Testing SQL

Schema and queries are code, and they are the code least likely to have tests. Three things are worth
testing, in increasing order of value:

**Queries** — run them against a real PostgreSQL, never SQLite or a mock. `jsonb`, window functions,
`SKIP LOCKED`, and pgvector do not exist elsewhere, and the differences appear exactly where the bugs are.
Testcontainers (or a `docker run` in CI, [Part 17](#part-17--the-ecosystem-architecture)) gives every run a
clean server.

**Isolation between tests** — wrap each test in a transaction and roll it back. It is far faster than
truncating tables, and tests cannot pollute one another:

```typescript
beforeEach(async () => { await db.query('BEGIN'); });
afterEach(async () => { await db.query('ROLLBACK'); });
```

One caveat that matters here: code under test which opens its own transaction, or relies on `NOTIFY` firing
at commit, needs the truncate approach instead.

**Migrations** — the artifact most likely to fail at the worst time. Test the *path*, not the destination:
restore a production-shaped dump, run the pending migrations against it, and assert the result. A migration
that works on an empty database and times out on 40M rows has passed every test you had.

Seed fixtures from the dataset in [Part 1](#part-1--the-dataset). It is eleven messages chosen to contain
every awkward case — a session with no role, a session with no messages, a message with two tool calls, a
row still streaming, a failed tool call. A test suite that handles those handles production.

### 7. The operations checklist

- [ ] Every migration sets `lock_timeout` and is safe to retry
- [ ] `NOT NULL` and `CHECK` added as `NOT VALID` → `VALIDATE`; indexes built `CONCURRENTLY`
- [ ] Renames follow expand-contract; backfills run in batches
- [ ] `pg_stat_statements` is enabled, and someone reads it weekly
- [ ] Alerts on: transactions open > 5 min, replication lag, dead-tuple ratio, disk
- [ ] PITR configured — not just `pg_dump`, and not "we have a replica"
- [ ] A restore has actually been performed, by a person, in the last quarter
- [ ] Elapsed time measured with `clock_timestamp()` or in the application, never two `now()` calls
- [ ] Budget and quota checks are single statements with the condition in the `WHERE`
- [ ] Tests run against real PostgreSQL, isolated per test, and migrations are tested against a large dump

---

## Part 26 — Glossary

| Term | Meaning | Why it exists |
|---|---|---|
| **ACID** | atomicity, consistency, isolation, durability | the four transaction guarantees |
| **Aggregate** | function collapsing rows into one value | summarize without writing loops |
| **Alias** | short name for a table or column (`sessions s`) | readable multi-table queries |
| **B-tree** | the default index structure | fast lookups on ordered data |
| **CTE** | named subquery via `WITH` | readable multi-step queries |
| **Cardinality** | number of distinct values in a column | drives index choices |
| **Cascade** | delete children when the parent goes | prevents orphaned rows |
| **Constraint** | a rule the database enforces | survives application bugs |
| **Cosine distance** | angle between two vectors | the standard text similarity measure |
| **Declarative** | describe the goal, not the steps | the core SQL mental model |
| **Denormalization** | deliberate duplication for read speed | avoids expensive aggregates on hot paths |
| **Embedding** | a vector representing meaning | enables semantic search |
| **`EXPLAIN`** | shows the execution plan | the only way to know why a query is slow |
| **Foreign key** | column pointing at another table's PK | how tables relate; enforced |
| **GIN index** | inverted index for jsonb, arrays, text search | "which rows contain X" |
| **HNSW** | graph index for vectors | fast approximate nearest-neighbor search |
| **Idempotent** | running twice equals running once | makes retries and sync safe |
| **Index** | sorted structure for fast lookup | avoids reading every row |
| **Isolation level** | how much concurrent transactions see | correctness under concurrency |
| **JOIN** | combine tables on a relationship | avoids the N+1 problem |
| **`jsonb`** | binary, indexable JSON column | flexible data inside a rigid table |
| **Migration** | versioned schema change file | schema version control |
| **N+1 problem** | 1 query + 1 per result row | the classic performance mistake |
| **Normalization** | store each fact once | prevents data disagreeing with itself |
| **`NULL`** | unknown value | represents genuinely absent data |
| **Partial index** | index over a subset of rows | tiny index, huge speedup |
| **Pool** | reused set of connections | connections are expensive processes |
| **Primary key** | unique row identifier | lets you address one specific row |
| **Query planner** | chooses how to execute SQL | why the same SQL varies in speed |
| **Recall** | fraction of true results found | the accuracy dial in vector search |
| **Referential integrity** | FKs always point at real rows | the core reliability guarantee |
| **RRF** | reciprocal rank fusion | combines vector and keyword rankings |
| **Schema** | the definition of your tables | the stable contract under changing code |
| **Sequential scan** | reading every row | fine when small, fatal when large |
| **`tsvector`** | preprocessed text for search | stemming, stop words, ranking |
| **Transaction** | all-or-nothing group of writes | no partial state after a crash |
| **Upsert** | insert or update on conflict | the foundation of offline sync |
| **`VACUUM`** | reclaims space from dead rows | Postgres keeps old row versions |
| **WAL** | write-ahead log | how committed data survives a crash |
| **Window function** | aggregate that keeps every row | rankings, running totals, neighbors |

### Agent-specific terms (Parts 18–22)

| Term | Meaning | Why it exists |
|---|---|---|
| **Append-only** | rows are added, never rewritten | history must stay replayable |
| **Cache read / cache write tokens** | prompt tokens served from, or written into, the provider's cache | priced 0.1× and 1.25×; collapsing them breaks billing |
| **Compaction** | replacing old messages with a summary | context windows are finite, conversations are not |
| **Denormalization** | storing a value that could be computed | a sidebar list cannot aggregate every message per page load |
| **Fingerprint** | normalized hash of a fact | turns memory dedup into an indexed lookup |
| **Idempotency key** | client-supplied ID that makes a retry a no-op | networks drop responses; users must not be double-charged |
| **Provenance** | stored evidence for a derived fact | "why do you think that about me?" must be answerable |
| **Replay** | rebuilding the exact API payload from stored rows | every model call resends the whole conversation |
| **`seq` / ordinal** | explicit integer position | timestamps collide; order must be exact |
| **Soft delete** | mark rows deleted instead of removing them | conversations are billing and support evidence |
| **`stop_reason`** | why the model stopped | `tool_use` continues the loop; `end_turn` ends it |
| **Streaming status** | a row that exists before its content does | users watch text appear; crashes must be findable |
| **Tombstone** | the timestamp written by a soft delete | records *whether* and *when* the row was deleted |
| **Tool call projection** | tool invocations copied out of JSON into rows | JSON cannot be counted, indexed, or updated cheaply |
| **Turn** | one user request, prompt → stop | the unit a user thinks of as "one request"; the billing unit |
| **Watermark** | pointer to how far a process has consumed | turns O(n²) reprocessing into O(n) |

---

## Part 27 — The learning path

### Order, and why

| # | Stage | Why here |
|---|---|---|
| 1 | `SELECT`, `WHERE`, `ORDER BY` | zero setup; builds feel for the language |
| 2 | Tables, types, constraints | can't design until you know what a column can be |
| 3 | `INSERT` / `UPDATE` / `DELETE` | trivial once table shapes are clear |
| 4 | Keys and relationships | the core idea; everything after depends on it |
| 5 | `JOIN` | meaningless before keys |
| 6 | `GROUP BY` | often combined with joins, so after them |
| 7 | Indexes | needs real queries first, so you know what to speed up |
| 8 | Transactions | only matters once you have multiple related writes |
| 9 | `NULL`, subqueries, CTEs | refinements that make complexity readable |
| 10 | Window functions | needs `GROUP BY` understood for contrast |
| 11 | `EXPLAIN` | the payoff; meaningless before indexes exist |
| 12 | PostgreSQL specifics | dialect features, after standard SQL is solid |
| 13 | pgvector | easy *if* 1–12 are done; confusing if not |
| 14 | **Agent schema design** (Parts 18–22) | needs all of the above; this is where the language becomes judgement |
| 15 | **Security** (Part 23) | you cannot secure a schema you cannot yet design — but do this before you ship, not after |
| 16 | **Scale** (Part 24) | every fix here assumes you can read a plan (11) and design a key (4) |
| 17 | **Operations** (Part 25) | last, because it is about changing a schema that already has users |

### Practice, in order

**Week 1**
1. Start PostgreSQL (`docker run ... pgvector/pgvector:pg17`) and a GUI client (TablePlus, DBeaver, or pgAdmin).
2. Type out the `CREATE TABLE` statements from Part 4. Type them; don't paste.
3. Insert the exact dataset from Part 1.
4. Re-run every query in Parts 3, 7, 8. **Confirm you get the results printed here.** If one differs, find out why — that gap is the lesson.
5. Reproduce the `WHERE`/`ON` trap and the double-counting trap on purpose.

**Week 2**
6. Generate 2 million rows:
```sql
INSERT INTO messages (session_id, turn_id, seq, role, source, content, status, input_tokens, output_tokens, text_content)
SELECT
  (random()*3)::int + 1,
  (random()*3)::int + 1,
  g,
  (ARRAY['user','assistant'])[(random()*1)::int + 1],
  'model',
  '[]'::jsonb,
  'complete',
  (random()*3000)::int,
  (random()*800)::int,
  'generated message ' || g
FROM generate_series(1, 2000000) g;
```
7. Time a filtered query. Add the index. Time it again. **This is the most instructive five minutes in the whole plan.**
8. Run `EXPLAIN ANALYZE` before and after; read both plans.
9. Write a transaction; violate a constraint mid-way; confirm nothing was written.

**Week 3**
10. Write "latest message per session" with `row_number()`.
11. Write a running token total with a window frame.
12. Rewrite your ugliest nested query as a CTE chain.
13. Produce a `Sort ... external merge Disk` on purpose, then fix it with an index.

**Week 4**
14. Query `tool_calls.input` with `->>`, `@>`, and `?`.
15. Expand `messages.content` with `jsonb_array_elements`; build the `tool_calls` insert from it.
16. Add the `tsvector` column; search with `websearch_to_tsquery`.
17. Write an `UPSERT`; run it twice; prove nothing changed the second time.
18. Claim queue work from two terminals at once with `FOR UPDATE SKIP LOCKED`.

**Week 5**
19. `CREATE EXTENSION vector`; create `memories`.
20. Embed a few thousand real text chunks.
21. Run a similarity query; `EXPLAIN ANALYZE` it; **confirm the HNSW index is used**.
22. Break the operator/opclass match on purpose. Watch it fall back to `Seq Scan`. Fix it.
23. Add filters; watch the plan change.
24. Build the hybrid RRF query from Part 16.

**Week 6 — agent schema design (Parts 18–22)**
25. Read Part 18. For every field it explains, find that field in the Part 1 dataset and say out loud what
    it is for. If you cannot, reread that section.
26. Build the four-table starter schema from Part 22 and load Part 1's data into it.
27. Run all twelve queries from Part 19. **Confirm you get the printed results.** Any difference is the
    lesson — same discipline as Week 1.
28. Work through Part 22's "break it on purpose" table. Five bugs, two minutes each. **This is Week 6's
    equivalent of step 7** — the mistakes only teach when you watch them happen.
29. Do Part 22's exercise 3: find the three defects in the `agent_runs` schema before reading the answers.
30. Apply Part 22's checklist to a schema you own. Fix the top three findings.

**Week 7 — production (Parts 23–25)**
31. Write a query with a string-concatenated ID. Pass it `1 OR true` and watch every row come back.
    Rewrite it with `$1` and watch the same input fail as a bad integer. **This is Week 7's step 7.**
32. Create `agent_readonly`, grant it `SELECT` on three tables, set `statement_timeout = '5s'`, then try to
    `UPDATE` and try to run `SELECT pg_sleep(10)` as that role. Both must fail.
33. Enable RLS on `sessions`. Query it with no `app.user_id` set (zero rows), then with one. Now set it with
    plain `SET` instead of `SET LOCAL`, return the connection to the pool, and reproduce the leak yourself.
34. On the 2M-row table from step 6, time `OFFSET 500000` against the keyset equivalent. Then write the N+1
    sidebar loop and its `LATERAL` replacement, and compare **queries per request**, not milliseconds.
35. Cause a deadlock on purpose: two psql windows, two rows, opposite order. Read the `40P01` error, then
    fix it by ordering the locks.
36. Break something on a copy and restore it from a backup — by hand, with a timer running. Whatever that
    takes is your real recovery time.

Steps **7**, **21**, **22**, **28**, **31**, and **36** are where understanding actually happens. Everything
else is scaffolding around them.

### The mistakes that cost the most time

| Mistake | Symptom |
|---|---|
| `UPDATE`/`DELETE` without `WHERE` | catastrophe, no undo |
| `WHERE` on the optional side of a `LEFT JOIN` | it silently became an inner join |
| Aggregating across a one-to-many join | inflated sums (Part 8) |
| Missing index on a foreign key | slow joins |
| `NOT IN` with a `NULL` in the subquery | zero rows, always |
| Float for money | rounding errors that compound |
| `timestamp` instead of `timestamptz` | unrecoverable timezone bugs |
| No `ORDER BY`, assuming order | works until the plan changes |
| N+1 queries | app is slow; every individual query is fast |
| Network call inside a transaction | lock contention, stalled writers |
| pgvector operator/opclass mismatch | silent full scan |
| `ORDER BY` a similarity alias | vector index unused |

**And the agent-specific ones (Parts 18–22):**

| Mistake | Symptom |
|---|---|
| Only `input_tokens` / `output_tokens` | billing understated by most of the real usage |
| Provider's tool ID as a single-column PK | tool call rows silently vanish on a collision |
| `BOOLEAN is_running` | one crash strands the row as "running" forever |
| Soft delete with a non-partial `UNIQUE` | "I deleted it but the name is still taken" |
| Ordering messages by timestamp | a tool result can sort before its tool request → API rejects it |
| No compaction watermark | summarization cost grows quadratically; summaries drift |
| Trimming history mid-turn | provider returns 400 on an orphaned `tool_use` |
| Serialized content with no version column | old rows parse into plausible garbage |
| No `status` on interruptible work | spinners that never resolve, and you never hear about it |
| Denormalizing the number you charge | a billing dispute you cannot win |

**And the ones that only appear in production (Parts 23–25):**

| Mistake | Symptom |
|---|---|
| String-concatenated SQL anywhere | one fetched web page reads every tenant's messages |
| Inspecting the model's SQL instead of restricting its role | it works until the phrasing changes |
| `SET app.user_id` without `LOCAL` | the next request on that pooled connection is someone else |
| RLS enabled, plan never re-checked | a correct policy turning a lookup into a sequential scan |
| Secrets redacted after `INSERT` | they are already in the WAL, the replica, and the backup |
| `deleted_at` treated as erasure | a legal promise your database did not keep |
| `OFFSET` on an infinite list | page 1 is instant, page 900 is a timeout |
| Partitioning decided after the table is huge | a rewrite you cannot take the downtime for |
| Long transaction held across a model call | vacuum stops database-wide; the pool empties |
| Workers taking locks in different orders | deadlocks that pass every test |
| No retry on `40001` / `40P01` | random 500s under load, never reproducible |
| `ALTER TABLE` without `lock_timeout` | a 2ms migration causes a five-minute outage |
| Two `now()` calls to measure elapsed time | every duration is exactly zero |
| A replica mistaken for a backup | the bad `DELETE` arrives there in under a second |
| A backup never restored | you find out during the incident |

### The three layers, one last time

**SQL** (the language) → spoken by **PostgreSQL / MySQL / SQLite** (the databases) → PostgreSQL extended by **pgvector** (adds vector search)

Learn them in that order. The first lasts a career. The second lasts decades. The third takes three days.

### And the fourth layer

Parts 18–22 added something that is not a technology at all: **judgement about what to store.**

The SQL in those parts is not advanced. `CREATE TABLE`, a partial index, a composite primary key — all of
it is covered by Parts 4, 6, and 10. What makes a production schema hard is not syntax; it is knowing that
a provider's tool ID is only unique within one request, that cache tokens are priced 12× apart from fresh
ones, that a boolean cannot survive a crash, and that a summary is useless without a watermark.

None of that is derivable from first principles. It is learned by building something, watching it break,
and writing down why.

### And the fifth: the schema is not the finish line

Parts 23–25 are the same idea applied to the schema once it has users. The SQL there is not advanced either
— `GRANT`, a policy, a keyset `WHERE`, a `lock_timeout`. What is hard is knowing that a page fetched by a
tool is attacker-controlled input to your database, that `OFFSET` degrades on a schedule set by your own
growth, that two correct workers deadlock only in their interleaving, and that a replica reproduces your
mistake faster than you can notice it.

A schema you designed well and cannot safely change is not finished. **Design, secure, scale, operate** —
the four verbs, in that order, on the same six tables.

Your migration files are where you write it down. Put the reason at the top of every one — the symptom that
forced the change. Six months from now, that sentence will be worth more than
the DDL beneath it.
