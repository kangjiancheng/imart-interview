D = {'fix': [
 ["**One `DELETE` removed 13 rows across 5 tables.**", "**One `DELETE` removed 11 rows across 5 tables.**", "Part 5: 1 + 1 + 4 + 3 + 2 = 11, as the table above the sentence shows"],
 ["'auth':2 'caus':10 'ci':7 'fail':5 'find':8 'fix':12\n", "'auth':2 'caus':10 'ci':7 'fail':5 'find':8 'fix':12 'test':3\n", "Part 15: PostgreSQL also returns 'test':3 (checked on PostgreSQL 16)"],
 ['"failing" became `fail`, "cause" became `caus`.', '"failing" became `fail`, "tests" became `test`, "cause" became `caus`.', "Part 15"],
 ["| 1 | 1 | The auth tests are failing in CI. Find the cause and fix it. | 0.0607927 |", "| 1 | 1 | The auth tests are failing in CI. Find the cause and fix it. | 0.098500855 |", "Part 15: ts_rank for the two-word query is 0.0985 on PostgreSQL 16 (0.0608 is the value for a one-word match)"],
 ["| 1 | Fix failing auth tests | 0.478 |", "| 1 | Fix failing auth tests | 0.560 |", "Part 15: pg_trgm similarity is 0.56 on PostgreSQL 16"],
 ["- Adding a column with a non-constant default can rewrite the whole table on older versions. Check before doing it to a large one.", "- Adding a column with a volatile default (`random()`, `clock_timestamp()`) rewrites the whole table on every version; before PostgreSQL 11, any default did. A constant default is instant. Check before doing it to a large table.", "Part 17: the rewrite is not limited to older versions when the default is volatile"],
]}
