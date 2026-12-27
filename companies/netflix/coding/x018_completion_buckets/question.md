# x018: Count viewers per movie by completion bucket

**Metadata:** kind: coding | topic: arrays, hashing and prefix sums | roles: Data Engineer | level: not stated | round: onsite, last 10 minutes of a 60-minute round | reported month: Mar 2026 | mentions: 1 | difficulty: easy, in the candidate's words

**Source:** This is a reported Netflix interview (Mar 2026). A trend guide (Apr 2026) from the same source has one joint row for data engineering SQL and event stream coding, with a count of 2. The source gives the full rules and the input format, but no worked input and output pair was visible.

## Problem

A log records people watching movies. Each event holds a user id, a movie id and the percentage of the movie that the user had completed. One user can have many events for the same movie, and only the largest percentage counts for that user and movie.

Three thresholds `t1 < t2 < t3` split the percentages into four buckets.

| Bucket | Rule for the final percentage `pct` |
|---|---|
| 0 | `pct < t1` |
| 1 | `t1 <= pct < t2` |
| 2 | `t2 <= pct < t3` |
| 3 | `pct >= t3` |

For every movie in the log, report how many users land in each bucket. List the movies in ascending id order.

**Function to write:** `count_by_bucket(thresholds, events)`, which returns a list of rows `(movie_id, c0, c1, c2, c3)`.

The reported version reads text and prints text. The first line holds `t1 t2 t3`. The second line holds the number of events `n`. Each of the next `n` lines holds `user_id movie_id pct`. The output has one line `movie_id c0 c1 c2 c3` per movie.

**Function to write:** `answer_from_text(text) -> str`, which takes the whole input text and returns the output lines joined by newlines.

## Examples

The source gives only the sample thresholds `30 50 80`. All the examples below were written for this bank.

**Example 1:**

```text
30 50 80
9
1 10 20
1 10 85
2 10 50
3 10 29
1 7 30
2 7 100
2 7 40
3 7 80
4 7 0
```

```text
7 1 1 0 2
10 1 0 1 1
```

User 1 finishes movie 10 at 85, and user 2 finishes movie 7 at 100, although a smaller event arrives later.

**Example 2:** With thresholds `0 50 100` and events `(1, 5, 0)`, `(2, 5, 99)`, `(3, 5, 100)`, the answer is `[(5, 0, 1, 1, 1)]`. No percentage is below 0, so bucket 0 stays empty.

**Example 3:** With thresholds `30 50 80` and events `(8, 0, 80)`, `(8, 0, 80)`, `(8, 0, 80)`, the answer is `[(0, 0, 0, 0, 1)]`. The repeated events describe one user.

## Constraints

These limits come from the source.

- `0 <= t1 < t2 < t3 <= 100`, and all three are integers.
- $1 \le n \le 2 \times 10^5$.
- User ids and movie ids are integers from 0 to $10^9$.
- `pct` is an integer from 0 to 100.
- The target time is about $O(n)$ or $O(n \log n)$.
- Extra memory should be proportional to the number of distinct user and movie pairs.

## Variants

The candidate reported trouble with one step, which was sorting keys by their values with a lambda. The trend guide also names a lambda sort. Variant 1 practices that step. All the exact wording and all the other variants were written for this bank.

1. **Rank the movies:** Write `movies_by_finishers(thresholds, events)`. It returns the movie ids ordered by the count in bucket 3, largest first. Equal counts are ordered by ascending movie id. For Example 1, the answer is `[7, 10]`.
2. **Any number of thresholds:** Write `count_by_many_buckets(thresholds, events)` for one or more thresholds. Each row is `(movie_id, counts)`, where `counts` is a tuple with one more entry than `thresholds`. For thresholds `[50]` and the events of Example 1, the answer is `[(7, (2, 2)), (10, (1, 2))]`.
3. **Live counts:** Write a class `CompletionTracker(thresholds)`. `record(user_id, movie_id, pct)` adds one event. `counts(movie_id)` returns the current four counts of one movie. `rows()` returns what `count_by_bucket` would return for all events so far. Calls to `counts` may come after every event, so they must not reread old events.
4. **Latest event counts:** Write `count_by_latest(thresholds, events)`, where each event is `(time, user_id, movie_id, pct)`. The event with the largest time decides the final percentage. For thresholds `30 50 80` and events `(5, 1, 2, 10)`, `(3, 1, 2, 90)`, the answer is `[(2, 1, 0, 0, 0)]`.
5. **Sorted log, tiny memory:** Write `count_sorted_stream(thresholds, events)`. The events arrive ordered by movie id and then by user id. The function returns an iterator over the same rows as the base problem. Its extra memory must not grow with the number of events, users or movies.
6. **SQL:** Write `count_with_sql(connection, thresholds)`. The `sqlite3` connection has a table `watch_event(user_id, movie_id, pct)`. The function returns the rows of the base problem, and the counting happens inside the query.

## Follow-ups

The source lists no follow-up for this question. These were added for this bank.

1. The same event can be delivered twice, and events can arrive late or out of order. Does your answer change?
2. The log has 100 million events per day and lives on many machines. How do you compute the counts?
3. One new movie receives most of the events. What happens to your job, and how do you fix it?
4. The analyst wants to change the thresholds often. What would you store?
5. Memory is too small for every pair, and a small error is acceptable. What can you do?
6. How would you use less memory per pair while keeping exact counts?
7. How would you test this code when the round has no way to run it?

## Assumptions

1. **Boundary rule:** A percentage equal to a threshold belongs to the higher bucket. This follows the source rules.
2. **Ties:** Repeated events with the same percentage change nothing.
3. **Movies shown:** A movie appears when it has at least one event, even an event with 0 percent. A movie without events does not appear.
4. **Empty log:** The source starts at one event. Here an empty log is accepted, and it gives an empty list or an empty string.
5. **Thresholds:** The base functions need exactly three thresholds. A wrong count, a value outside 0 to 100, equal values or a decreasing order raises `ValueError`. Variant 2 needs at least one threshold.
6. **Events:** Each event is a tuple or a list of the right length. `events` may be any iterable, including a generator that can be read once.
7. **Bad values:** An id outside 0 to $10^9$, a percentage outside 0 to 100, or a value that is not an `int` raises `ValueError`. Booleans are rejected too.
8. **Event count:** The upper limit on `n` is not enforced.
9. **Text input:** Numbers use only the ASCII digits 0 to 9, and one or more spaces separate them. Windows line endings and blank lines at the end are accepted.
10. **Bad text:** Missing lines, extra lines, a wrong number of fields or a bad number raises `ValueError`.
11. **Text output:** The output has no newline after the last row.
12. **Tracker:** `counts` returns four zeros for a movie without events. A rejected event leaves the tracker unchanged.
13. **Equal times:** In Variant 4, two events of one user and movie can share the largest time. Then the larger percentage counts, so the input order never matters. Times are integers of zero or more.
14. **Sorted log:** In Variant 5, an event that breaks the order raises `ValueError` when the iterator reaches it. Bad thresholds raise it at the call. Events of one user and movie may have their percentages in any order.
15. **SQL table:** In Variant 6, the table holds only valid integers and no NULL. Only the thresholds are checked.
