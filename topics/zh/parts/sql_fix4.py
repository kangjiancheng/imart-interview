D = {'fix': [
 ["await db.query('SET LOCAL app.user_id = $1', [userId]);   // dies at COMMIT",
  "// SET cannot take a bind parameter, so use set_config(): its third argument, true, means LOCAL\nawait db.query(\"SELECT set_config('app.user_id', $1, true)\", [String(userId)]);   // dies at COMMIT",
  "Part 23: `SET LOCAL app.user_id = $1` is a syntax error (utility statements take no parameters); checked on PostgreSQL 16"],
 ["`WITH CHECK` validates rows being inserted or\nupdated — without it, a user could insert a row belonging to someone else and then never see it again.",
  "`WITH CHECK` validates rows being inserted or\nupdated. If you leave it out, PostgreSQL reuses the `USING` expression for writes, so this policy would behave\nthe same; write it out anyway, because the two rules often differ (anyone on the team may read a row, only its\nowner may change it) and then a missing `WITH CHECK` lets a user write rows they can never see again.",
  "Part 23: a policy with only USING is also applied to written rows; the old sentence said otherwise"],
]}
