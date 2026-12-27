# u062: Schema and SQL for tournament match records

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE, full-stack or frontend | level untagged | round phone screen, final part | reported May 2026 | mentions 1 | difficulty untagged

**Source:** a reported Uber interview (May 2026). The candidate's report says only that the screen ended with several database questions about match records. The source page expands this into the full statement below. It gives no example rows. The first part of the same screen is u012 in this bank.

## Problem

You store the records of tournaments and their matches. Two players meet in each match, and one of them wins.

Design a relational schema. Give the columns, the primary keys, the foreign keys and the indexes that you need. Then write SQL for three queries, and explain how each index is used.

1. **Latest matches:** For one player, return the 20 most recent matches. Each row shows the opponent, a win or a loss, the time and the tournament.
2. **Bracket:** For one tournament, return every match of every round, with the two players and the winner.
3. **Best win rates:** For a time range, return the K players with the highest share of won matches. The caller may ask for only those players with at least N matches.

The source accepts standard SQL. In this bank, the SQL lives inside Python functions that take an open `sqlite3` connection:

- `create_schema(conn)` creates your tables in a new database.
- `add_player(conn, player_id, name)`, `add_tournament(conn, tournament_id, name, created_at)` and `add_match(conn, match_id, tournament_id, round_no, match_no, played_at, winner_id, loser_id)` store one record each.
- `recent_matches(conn, player_id, limit=20)` returns `(match_id, played_at, tournament_id, tournament_name, opponent_id, result)`, newest first. The result is `'W'` or `'L'`.
- `tournament_bracket(conn, tournament_id)` returns `(round_no, match_no, match_id, player_1, player_2, winner_id)`, by round and then by match number.
- `top_players(conn, start, end, k, min_matches=1)` returns `(player_id, wins, games, win_rate)`, best first.

The tests call only these functions and the variants, so any schema that gives the right answers passes most of them. Two tests also read the SQLite query plans, and they expect each function to send one query. They fail when query 1, query 2 or variant 2 reads a whole table or sorts, or when query 3 does not search by time.

## Examples

The source has no examples, so all rows here are mine.

Players: 1 Ana, 2 Ben, 3 Cam, 4 Dee. Tournaments: 10 Spring Cup, 20 Summer Cup.

| match_id | tournament_id | round_no | match_no | played_at | winner_id | loser_id |
|---|---|---|---|---|---|---|
| 101 | 10 | 1 | 1 | 2026-03-01 10:00:00 | 1 | 2 |
| 102 | 10 | 1 | 2 | 2026-03-01 11:00:00 | 4 | 3 |
| 103 | 10 | 2 | 1 | 2026-03-02 10:00:00 | 4 | 1 |
| 201 | 20 | 1 | 1 | 2026-06-01 10:00:00 | 1 | 3 |
| 202 | 20 | 1 | 2 | 2026-06-01 10:00:00 | 2 | 4 |
| 203 | 20 | 2 | 1 | 2026-06-02 10:00:00 | 1 | 2 |

```text
recent_matches(conn, 1)
(203, '2026-06-02 10:00:00', 20, 'Summer Cup', 2, 'W')
(201, '2026-06-01 10:00:00', 20, 'Summer Cup', 3, 'W')
(103, '2026-03-02 10:00:00', 10, 'Spring Cup', 4, 'L')
(101, '2026-03-01 10:00:00', 10, 'Spring Cup', 2, 'W')

tournament_bracket(conn, 10)
(1, 1, 101, 1, 2, 1)
(1, 2, 102, 3, 4, 4)
(2, 1, 103, 1, 4, 4)

top_players(conn, '2026-01-01 00:00:00', '2027-01-01 00:00:00', 3)
(1, 3, 4, 0.75)
(4, 2, 3, 0.666...)
(2, 1, 3, 0.333...)

top_players(conn, '2026-01-01 00:00:00', '2027-01-01 00:00:00', 3, min_matches=4)
(1, 3, 4, 0.75)
```

## Constraints

- The source gives no table sizes. Ask for them, and assume that a full table scan per request is too slow.
- Ids, round numbers, match numbers, `limit`, `k` and `min_matches` are positive 64-bit integers.
- Times are UTC text in the form `YYYY-MM-DD HH:MM:SS`.

## Variants

The minimum of N matches comes from the source and is part of query 3. The variants below are mine.

1. **Keep ties:** `top_players_with_ties(conn, start, end, k, min_matches=1)` returns `(place, player_id, wins, games, win_rate)`. Players with the same win rate and the same number of matches share a place, as in 1, 2, 2, 4. Return every player whose place is at most `k`.
2. **Next page:** `older_matches(conn, player_id, last_played_at, last_match_id, limit=20)` returns the matches that come after the given last row of the previous page, in the format of query 1.
3. **Head to head:** `head_to_head(conn, player_id, opponent_id)` returns `(wins, losses)` for the first player against the second one.
4. **Correct a time:** `change_match_time(conn, match_id, played_at)` fixes the time of a stored match. Every query must then see the new time.

## Follow-ups

The first follow-up comes from the source. The others are mine.

1. How does each index serve its query, and what does it cost on writes?
2. What would you change if the best win rates are requested very often, over long ranges?
3. How would you store a match that is scheduled but not played, and a bye?
4. How do you correct a match whose winner was recorded wrongly?
5. A player with one match and one win has a rate of 100 percent. Is that ranking fair?

## Assumptions

- **Finished matches only:** A stored match has exactly one winner and one loser. There are no draws, and no scheduled matches are stored.
- **Equal times:** When two matches of a player have the same time, the higher `match_id` comes first.
- **Time range:** A match counts when `start <= played_at < end`. When `start` equals `end`, the answer is empty. A `start` after `end` raises `ValueError`.
- **Equal win rates:** The player with more matches comes first, as in the source. The lower `player_id` comes first after that, which is my choice, because the source leaves this tie open.
- **Players without a match in the range:** They have no win rate, so they do not appear. `min_matches` also counts only the matches in the range.
- **Bracket rows:** Each match gives one row, and `player_1` is the smaller id. The page returns two rows per match, one per player.
- **Unknown ids in queries:** The answer is empty, or `(0, 0)` for head to head.
- **Bad records:** A repeated id, a repeated place in a bracket, an unknown player or tournament, or a player against himself raises `ValueError`, and nothing is stored.
- **Later connections:** A write must obey the same rules on a new connection to a saved database. SQLite turns foreign keys off on each new connection, and it cannot turn them on inside an open transaction. A write in that state raises `RuntimeError` and stores nothing.
- **Bad arguments:** A value that is not a positive integer, `True` or `False`, or a wrongly written time raises `ValueError`. So does `head_to_head` with one player given twice.
- **What the schema does not have to check:** A player could be entered twice in one round, or could enter round 2 without a win in round 1. The bracket logic of the application must prevent this.
