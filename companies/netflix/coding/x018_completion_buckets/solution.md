# x018: Count viewers per movie by completion bucket, solution

**Clarifying questions:**

- Is each result a count of users or a count of events? The problem counts users, so repeats must collapse first.
- Which event wins for one user and movie, the largest or the latest? The base problem uses the largest.
- Does a percentage equal to a threshold go up or down? It goes to the higher bucket.
- Should a movie without events appear? It cannot appear here, because the input has no movie list.
- Does the whole log fit in memory, and is it already sorted?

Below, $n$ is the number of events, $p$ is the number of distinct user and movie pairs, $m$ is the number of movies, and $k$ is the number of thresholds. So $m \le p \le n$.

**Brute force:** For each pair, scan the whole log to find its largest percentage. Then add one to the right bucket. This takes $O(p \cdot n)$ time, which is $O(n^2)$ when most pairs are different. With $n = 2 \times 10^5$ it needs up to $4 \times 10^{10}$ steps.

**Optimal approach:** Work in two passes.

1. Read the events once and keep the largest percentage of each `(user_id, movie_id)` pair in a dictionary.
2. Go over the dictionary once. Find the bucket of each final percentage and add one to that slot of the movie.
3. Sort the movie ids and output one row for each.

The key insight is that a user must be counted once, but the bucket is known only after all events of that user and movie. The first pass turns events into users, and the second pass turns users into counts. Counting in one naive pass would count the same user in several buckets.

The bucket number equals the number of thresholds that are less than or equal to `pct`. `bisect_right(cuts, pct)` returns exactly that number. An `if` chain with `<` works just as well for three thresholds, and it is easier to write on a whiteboard.

This is the state after each pass for movie 10 of Example 1, with thresholds 30, 50 and 80.

| User | Events | Largest | Bucket |
|---|---|---|---|
| 1 | 20, 85 | 85 | 3 |
| 2 | 50 | 50 | 2 |
| 3 | 29 | 29 | 0 |

The row is therefore `10 1 0 1 1`.

**Why it is optimal:** Take a log where all pairs are different, and suppose an algorithm skips one event. Changing the percentage of that event from 0 to 100 moves its user from a low bucket to bucket 3, because $t_3 \ge 2$. The correct answer changes, but the output of the algorithm does not. So every correct algorithm reads all $n$ events in the worst case, and the time is $\Omega(n)$. The two passes match this bound in expectation.

The final sort adds $O(m \log m)$. An algorithm that only compares ids needs $\Omega(m \log m)$ comparisons to order $m$ different ids, because it must separate $m!$ input orders. The ids are at most $10^9$, so a radix sort with two passes of 15 bits could replace it and give $O(n + 2^{15})$ expected time. This is not worth writing in an interview.

Exact one-pass counting also needs memory that grows with the number of pairs. Consider one movie and $U$ possible users, and suppose two different user sets of size $s$ leave the program in the same state. Send one more event for a user who is in only one of the sets. The correct totals are now $s$ and $s + 1$, but the program gives the same answer for both. So each set needs its own state, and the program needs at least $\log_2 \binom{U}{s}$ bits. For $s = 2 \times 10^5$ and $U = 10^9$, that is more than 12 bits per user.

**Complexity:**

| Version | Time | Extra space |
|---|---|---|
| Base problem | $O(n + m \log m)$ expected | $O(p)$ |
| Rank the movies | $O(n + m \log m)$ expected | $O(p)$ |
| Any number of thresholds | $O(n + p \log k + m \log m + mk)$ expected | $O(p + mk)$ |
| Live counts | $O(1)$ expected per `record` and per `counts` | $O(p)$ |
| Latest event counts | $O(n + m \log m)$ expected | $O(p)$ |
| Sorted log | $O(n)$ | $O(1)$ |

`answer_from_text` also keeps the whole text in memory, which is $O(n)$. A production version would read one line at a time.

**Variants:**

- **Rank the movies:** This is the step that the candidate forgot. With a dictionary `d`, `sorted(d, key=lambda k: (-d[k], k))` returns the keys by descending value, and it breaks ties by ascending key. Iterating over a dictionary gives its keys, so no unpacking is needed. The shorter form `sorted(d, key=d.get, reverse=True)` leaves ties in insertion order. It meets the tie rule only when the dictionary was filled in ascending id order, so the explicit key is safer.
- **Any number of thresholds:** The first pass does not change. The binary search replaces the `if` chain. Percentages are integers from 0 to 100, so a table of 101 bucket numbers would make each lookup constant.
- **Live counts:** The tracker stores the current bucket of each pair and the four counts of each movie. When a pair reaches a higher bucket, one is subtracted from the old slot and one is added to the new slot. A lower or equal bucket changes nothing. The exact percentage is not needed, because the largest bucket is the bucket of the largest percentage.
- **Latest event counts:** Keep `(time, pct)` for each pair and compare the tuples. The time is compared first and the percentage breaks ties, so the result does not depend on the input order. A user can now move down, for example after starting the movie again.
- **Sorted log:** All events of one pair are neighbors, and so are all users of one movie. The code keeps one running maximum and four counts. It closes a user when the pair changes, and it outputs a row when the movie changes. It must also close the last user and the last movie after the loop.
- **SQL:** The first query step takes `MAX(pct)` for each user and movie. The second step counts with `SUM(CASE ...)` for each movie. In PostgreSQL the same query works, but the driver placeholders differ. For example, psycopg writes `%(t1)s` where `sqlite3` writes `:t1`. PostgreSQL also accepts `COUNT(*) FILTER (WHERE pct < 30)`, and SQLite supports it from version 3.30. SQLite does not enforce column types by default, while PostgreSQL rejects text in an integer column. The PostgreSQL form was not run here.

**Follow-ups:**

1. **Duplicates and late events:** The base answer does not change. The maximum gives the same result for any order, and a repeated event has no effect. So a retry is safe without a separate deduplication step. If results are published per day, a late event can still change an old row. I would recompute a window of recent days or merge the late events into the stored maxima, and then replace the affected movie rows. The latest-event variant stays independent of order only because it uses the event time and a fixed tie rule.
2. **Many machines:** Each machine first computes the maximum per pair on its own events. Then the partial maxima are shuffled by `(movie_id, user_id)` and combined. Then each machine counts buckets per movie, and the small count rows are added by `movie_id`. The first step cuts the network traffic when users send many events per movie. For daily data I would store one table of maxima per pair and merge each new day into it.
3. **One very popular movie:** If the job shuffles by `movie_id` alone, one machine receives most of the data and the job waits for it. Shuffling by the pair spreads that movie over many machines, because its users differ. The final sum by movie receives at most one row of four counts per machine and movie, so it is small. No random salt is needed, because the user id already spreads the keys.
4. **Changing thresholds:** Store a histogram with 101 counts per movie, one for each final percentage. Any set of integer thresholds is then a sum over ranges. With running totals, each bucket is one subtraction. The histogram must be built from the final percentage of each pair, so a live version also needs the exact percentage of each pair.
5. **Approximate counts:** A user reaches at least threshold $t$ exactly when some event of that user has `pct >= t`. Let $D_0$ be the number of distinct users of the movie, and let $D_i$ be the number of distinct users with an event at or above $t_i$. Then $c_0 = D_0 - D_1$, $c_1 = D_1 - D_2$, $c_2 = D_2 - D_3$ and $c_3 = D_3$. A HyperLogLog sketch estimates each $D_i$ in a few kilobytes, and sketches from different machines can be merged. The risk is that a small difference between two large estimates can have a large relative error. Another choice is to hash the user ids, keep a fixed 1 percent of users, and scale the counts up. Small movies are then unreliable.
6. **Less memory per pair:** With fixed thresholds, the bucket needs only 2 bits, while a percentage needs 7 bits. Two ids up to $10^9$ need 30 bits each, so one 64-bit integer can hold both ids and the bucket. Sorted arrays of such integers use far less memory than a Python dictionary of tuples. If the log can be sorted on disk, the sorted version needs almost no memory.
7. **Testing without running:** I would trace one small log by hand. It would hold a value on each threshold, a smaller event after a larger one, one user in two movies, and a user with 0 percent. I would then state the check that the four counts of a movie add up to its number of distinct users.

**Pitfalls:**

- Counting events in place of users is the main mistake. A user who sends 20, 60 and 90 must count once.
- A condition such as `if pct > best.get(key, 0)` drops a user whose only event has 0 percent. The code uses -1 as the default.
- `bisect_left` puts a value equal to a threshold in the lower bucket, which is wrong here.
- A dictionary keyed only by user mixes different movies.
- Movie ids kept as text sort as `10` before `9`. Convert them to integers first.
- `defaultdict(lambda: [0, 0, 0, 0])` is safe, but `dict.fromkeys(movies, [0, 0, 0, 0])` shares one list between all movies.
- Reading a missing movie from a `defaultdict` creates it. The tracker uses `get`, so a query never adds a movie.
- In the sorted version, forgetting the final output loses the last movie.

**How to say it in the interview:**

1. "I want to count users and not events, so I first need one final percentage per user and movie. You said that the largest one counts."
2. "I will keep a dictionary from the user and movie pair to the largest percentage. That is one pass over the events."
3. "Then I go over the pairs, find the bucket, and add one to a list of four counts for that movie. A value equal to a threshold goes to the higher bucket."
4. "Finally I sort the movie ids and print the rows. The time is linear plus the sort of the movies, and the memory is one entry per pair."
5. "Let me trace a small case with a value on a threshold, a repeated user and a 0 percent event."
6. "At a larger scale, the maximum can be computed in parts and merged. I would shuffle by the pair, so one popular movie does not overload one machine."
