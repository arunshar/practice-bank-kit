# u062: Solution

**Clarifying questions:**

- Does a match always have two players and one winner, or can there be draws, teams and byes? I assume two players and one winner.
- Are only finished matches stored? I assume so.
- How do ties break, both for equal times and for equal win rates?
- Does the time range include its end? I use $[start, end)$, so that consecutive ranges never count a match twice.
- How large are the tables, and how often does each query run compared with new matches?

**Brute force:** One table has a row per match with `winner_id` and `loser_id`, and it has no useful index. Every query then reads all $M$ matches. The latest 20 matches cost $O(M + p \log p)$ for a player with $p$ matches and a full sort. The other two queries also start with an $O(M)$ scan.

**Optimal approach:** The schema has four tables.

| Table | Columns | Keys |
|---|---|---|
| `players` | `player_id`, `name` | primary key `player_id` |
| `tournaments` | `tournament_id`, `name`, `created_at` | primary key `tournament_id` |
| `matches` | `match_id`, `tournament_id`, `round_no`, `match_no`, `played_at` | primary key `match_id`, foreign key to `tournaments`, unique `(tournament_id, round_no, match_no)` |
| `match_players` | `match_id`, `player_id`, `opponent_id`, `is_win`, `played_at` | primary key `(match_id, player_id)`, foreign keys to `matches` and `players` |

The key insight is to store a match twice in `match_players`, once from each player's side. "All matches of player 7" is then one condition on one column. With `winner_id` and `loser_id` in one row, the same question needs two searches and a merge.

The second insight is to copy `played_at` into `match_players`. An index can only sort by columns of its own table. The page keeps the time only in the match table and indexes `(player_id, match_id)`. That index finds the player's rows, but the database must join and sort all of them before it can keep 20. With the copy, the index `(player_id, played_at, match_id)` is already in the right order, and the database stops after 20 entries.

The copies need protection, and plain constraints give it:

- `UNIQUE (match_id, is_win)` allows at most one winner row and one loser row per match, so a match has at most two rows.
- The foreign key `(match_id, opponent_id)` to `(match_id, player_id)` says that the opponent has a row in the same match. Together with `player_id <> opponent_id`, this means that a match with any row has exactly two rows, and that they name each other.
- The foreign key `(match_id, played_at)` to `matches`, with `ON UPDATE CASCADE`, keeps the copied time equal to the original.

**How the indexes are used:** I read these plans from `EXPLAIN QUERY PLAN` in SQLite.

1. **Latest matches:** The index `(player_id, played_at, match_id, opponent_id, is_win)` goes to the player and is read backwards from the newest entry. It covers every column that the query needs from `match_players`. Two primary key lookups per row add the tournament. There is no sort.
2. **Bracket:** The unique index `(tournament_id, round_no, match_no)` returns the matches of one tournament already in bracket order. An index that starts with `match_id` then finds the players. The condition `player_id < opponent_id` keeps one of the two mirrored rows.
3. **Best win rates:** The index `(played_at, player_id, is_win)` finds the time range and holds all needed columns, so the table is not touched. The groups and the final order still need temporary sorts, because the entries come in time order.

**Why it is optimal:** Query 1 reads $L$ index entries for $L$ result rows, and query 2 reads about two player rows per match. Any method must write out its result, so both are within a constant factor of the output size, apart from the index descents. For query 3 I claim no strict lower bound. It reads each player row in the range once, and it can go faster only with totals stored in advance (see follow-up 2).

**Complexity:** Let $M$ be the number of matches, $L$ the limit, $m$ the matches in one tournament, $r$ the player rows in the time range and $g$ the number of players among them.

| Query | Time | Extra memory |
|---|---|---|
| Latest matches | $O(L \log M)$ | $O(1)$ |
| Bracket | $O((m + 1) \log M)$ | $O(1)$ |
| Best win rates | $O(\log M + r \log r + g \log g)$ | $O(r)$ |
| Insert a match | $O(\log M)$ for each index entry | $O(1)$ |

The lookups of players and tournaments add the same kind of logarithm. PostgreSQL can group with a hash table, which makes the grouping step $O(r)$ expected.

**Variants:**

1. **Keep ties:** `RANK()` over the same order gives tied players one place, and the outer query keeps places up to $k$. `LIMIT` would cut a tie at an arbitrary point.
2. **Next page:** The condition `(played_at, match_id) < (last_played_at, last_match_id)` continues inside the same index. `OFFSET` would read and drop all earlier rows, and new matches would shift the pages.
3. **Head to head:** The query filters the player's index entries by opponent, so it costs $O(p)$ for $p$ matches. An index on `(player_id, opponent_id)` would help if this query is frequent.
4. **Correct a time:** One `UPDATE` on `matches` is enough, because the cascade changes both copies.

**Follow-ups:**

1. **Index use and cost:** The use is described above. Each match writes one row in `matches`, two rows in `match_players` and an entry in every index of those tables. Match records are usually read more often than written, so I accept this cost. If writes dominate, I would drop the copied time first and accept the sort in query 1.
2. **Frequent requests over long ranges:** Keep a table `player_day(day, player_id, wins, games)` and update it in the transaction that inserts the match. A year then needs at most 366 rows per player. The partial days at both ends still come from `match_players`. A correction must also update this table.
3. **Scheduled matches and byes:** Add a `status` column to `matches` and let `played_at` be NULL until the match ends. The players of a later round are unknown at first, so a separate `match_slots(match_id, slot_no, player_id)` table can hold the known ones. A bye is a match with one filled slot and the status `bye`. The win rate still reads only `match_players`, so neither case changes it.
4. **Wrong winner:** Delete both `match_players` rows and insert the two correct ones in one transaction. A single `UPDATE` that flips both flags fails, because uniqueness is checked row by row. PostgreSQL also allows it when the unique constraint is `DEFERRABLE`.
5. **Small samples:** The minimum N is the simple answer. A smoother choice ranks by the lower end of a confidence interval, such as the Wilson interval, so that 1 of 1 ranks below 90 of 100. Another choice adds a few imaginary average matches to every player.

**What differs in PostgreSQL:** I ran the SQL only in SQLite.

- Use `BIGINT`, `BOOLEAN` and `TIMESTAMPTZ`. Then write `SUM(CASE WHEN is_win THEN 1 ELSE 0 END)`, because `SUM` does not accept a boolean.
- Integer division also truncates there, so one side needs a cast. I would cast to `DOUBLE PRECISION` before the division.
- PostgreSQL enforces foreign keys by default. SQLite needs `PRAGMA foreign_keys = ON` on every connection, so the code sets and checks it before each write.
- An index can carry the extra columns with `INCLUDE (opponent_id, is_win)`.
- PostgreSQL does not index the referencing side of a foreign key by itself. Here the primary key and the indexes already start with the columns that matter.

**Pitfalls:**

- The page names its player index as if it held the time, but the index holds `match_id`. Ids follow time only when matches are entered in the order of play.
- `ORDER BY played_at DESC` without a second key gives an unstable order when times are equal, and pages can then repeat or lose rows.
- The minimum belongs in `HAVING`, after the time filter. A lifetime count answers a different question.
- `BETWEEN` includes both ends, so a match at midnight counts in two ranges.
- SQLite does not save the foreign key setting in the database file. A reopened database without the `PRAGMA` accepts unknown players, and a corrected time does not reach the copies.
- SQLite reads a negative `LIMIT` as no limit, so the code rejects it.
- A bracket join without `player_id < opponent_id` returns every match twice.

**How to say it in the interview:**

1. "I will first confirm that a match has two players, one winner and a finished time."
2. "I store tournaments, matches and one row per player per match, because two of the three queries are about players."
3. "I copy the match time into the player rows, so that one index gives the latest 20 without a sort. A foreign key with a cascade keeps the copy right."
4. "The bracket reads a unique index on tournament, round and match number, which is also a rule that the data must obey."
5. "For the win rate I filter by time, group by player, apply the minimum with `HAVING`, and break ties by matches played and then by id."
6. "The price is extra writes per match. If the ranking is requested all the time, I add daily totals per player."
