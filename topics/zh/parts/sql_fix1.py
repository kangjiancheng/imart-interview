D = {"fix": [
 [
  "SELECT 0.1::real + 0.2::real AS float_result,\n       0.1::numeric + 0.2::numeric AS numeric_result;",
  "SELECT 0.1::double precision + 0.2::double precision AS float_result,\n       0.1::numeric + 0.2::numeric AS numeric_result;",
  "Part 4: on PostgreSQL 12+ the old query (real + real) prints 0.3, so the printed result was wrong; double precision shows the error"
 ],
 [
  "| 0.30000001192092896 | 0.3 |",
  "| 0.30000000000000004 | 0.3 |",
  "Part 4: real result on PostgreSQL 16"
 ],
 [
  "| 1 | 1 | 1 | 0 | 1 | 6 | 5 |",
  "| 1 | 1 | 1 | 0 | 1 | 6 | 6 |",
  "Part 13: dense_rank of the zero-token rows is 6"
 ],
 [
  "| 3 | 1 | 3 | 0 | 3 | 6 | 5 |",
  "| 3 | 1 | 3 | 0 | 3 | 6 | 6 |",
  "Part 13"
 ],
 [
  "| 5 | 2 | 1 | 0 | 1 | 6 | 5 |",
  "| 5 | 2 | 1 | 0 | 1 | 6 | 6 |",
  "Part 13"
 ],
 [
  "| 7 | 3 | 1 | 0 | 1 | 6 | 5 |",
  "| 7 | 3 | 1 | 0 | 1 | 6 | 6 |",
  "Part 13"
 ],
 [
  "| 9 | 3 | 3 | 0 | 3 | 6 | 5 |",
  "| 9 | 3 | 3 | 0 | 3 | 6 | 6 |",
  "Part 13"
 ],
 [
  "| 11 | 3 | 5 | 0 | 5 | 6 | 5 |",
  "| 11 | 3 | 5 | 0 | 5 | 6 | 6 |",
  "Part 13"
 ],
 [
  "- `dense_rank()` gives them all **5** — it counts *distinct* values (421, 380, 287, 240, 190, 0), so 0 is the 5th... wait, the 6th distinct value. Careful: distinct values in descending order are 421(1), 380(2), 287(3), 240(4), 190(5), 0(6) — so `dense_rank` is 6.\n\nCorrected `size_dense` column: all zero-token rows are **6**, and message 10 (190 tokens) is **5**.",
  "- `dense_rank()` gives them all **6** — it counts *distinct* values in descending order: 421 (1), 380 (2), 287 (3), 240 (4), 190 (5), 0 (6). Ties share a number and no number is skipped, so message 10 (190 tokens) is 5 and every zero-token row is 6.\n\nHere `rank()` and `dense_rank()` happen to agree, because the tie is at the very end. Put a tie in the middle and they differ, as the table below shows.",
  "Part 13: the explanation contradicted its own table"
 ]
]}
