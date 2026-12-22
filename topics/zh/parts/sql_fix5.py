# Second review (2026-12-22): found while writing the Chinese lesson text.
D = {'fix': [
 ['Because "is 1 not in {1, unknown}?" is unknown.', 'Because for any other value the question becomes "is 2 not in {1, unknown}?", and the answer to that is unknown, never true.',
  'Part 9: for the value 1 itself the answer is false, not unknown; the unknown case is every value that is not in the list'],
 ['Set it inside the transaction, always with `SET LOCAL`:', 'Set it inside the transaction and local to it: `SET LOCAL`, or its function form `set_config(name, value, true)` when the value arrives as a bind parameter, as in the code below:',
  'Part 23: the code under this sentence was corrected to set_config() in the first review; the sentence now says why'],
 ['| `ADD COLUMN … DEFAULT now()` | ❌ rewrites the table | add, backfill in batches, then set the default |',
  '| `ADD COLUMN … DEFAULT now()` | ✅ instant (PG 11+): `now()` is worked out once, so every existing row gets the same time | — |\n| `ADD COLUMN … DEFAULT gen_random_uuid()` or any other volatile default | ❌ rewrites the table | add the column, backfill in batches, then set the default |',
  'Part 25: now() is STABLE, not volatile, so PostgreSQL 11+ stores one value and does not rewrite; only volatile defaults (gen_random_uuid(), clock_timestamp(), random()) rewrite. Tested on PostgreSQL 16.15 by comparing pg_relation_filenode before and after'],
]}
