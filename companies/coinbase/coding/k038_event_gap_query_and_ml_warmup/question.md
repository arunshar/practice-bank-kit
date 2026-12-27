# k038: MLE domain round with a short ML method and an analytical SQL query

Kind: coding (the SQL runs in sqlite3) | Topic: ML coding from scratch | Roles: MLE | Level: not stated | Round: onsite coding, domain round, 60 minutes | Reported: Dec 2025 | Mentions: 1

Source: a reported Coinbase interview (Dec 2025).

## Problem

The round has two parts, and you must finish both.

**What the source gives:** Only a summary was available. It names the kind of task in each part. It does not give the exact prompts, the table schema or any data. The exact tasks, signatures and rules below are practice versions.

**Part A (about 20 minutes):** Implement one classical ML method from a specification. The source places it in the same family as the classical ML items of the online assessment. It gives a logistic regression update step, a k-means iteration and a similarity computation as examples. Practice all three with standard-library Python.

1. `logistic_step(weights, bias, features, labels, learning_rate)` does one full-batch gradient descent step on the mean binary cross-entropy. It returns `(new_weights, new_bias, loss)`. The loss is measured before the update. There is no regularization.
2. `kmeans_iteration(points, centroids)` assigns each point to its nearest centroid by Euclidean distance. It then moves each centroid to the mean of its points. It returns `(labels, new_centroids)`, and labels are 0-based centroid indices.
3. `cosine_similarity(a, b)` returns the cosine of the angle between two vectors.

**Part B (about 40 minutes):** Write an analytical SQL query of medium difficulty. The source says that recent prompts needed a window function (`ROW_NUMBER`, `LAG` or `SUM() OVER (PARTITION BY ...)`) together with a subquery or a CTE. It says that a typical query takes, for each user, the X-th most recent event that meets a condition. It then joins that event to the one before it and computes a difference.

The practice table is below.

```sql
CREATE TABLE events (
    event_id     INTEGER PRIMARY KEY,
    user_id      INTEGER NOT NULL,
    event_time   TEXT    NOT NULL,  -- 'YYYY-MM-DD HH:MM:SS', UTC
    event_type   TEXT    NOT NULL,  -- for example 'trade', 'deposit', 'login'
    status       TEXT    NOT NULL,  -- for example 'completed', 'failed'
    amount_cents INTEGER NOT NULL
);
```

A **qualifying event** has `event_type = 'trade'` and `status = 'completed'`.

`nth_recent_trade_change(conn, n)` takes an open `sqlite3.Connection`. For each user, it finds the n-th most recent qualifying event, where n = 1 is the newest. It compares that event with the user's qualifying event just before it in time. It returns a list of tuples, ordered by `user_id`:

`(user_id, event_id, amount_cents, prev_event_id, amount_delta_cents, seconds_since_prev)`

The delta is the current amount minus the previous amount.

## Examples

The source shows no examples. All of the data below was written for this bank.

**Part A, logistic step:** `weights=[0.0]`, `bias=0.0`, `features=[[1.0], [-1.0]]`, `labels=[1, 0]`, `learning_rate=1.0` gives `new_weights=[0.5]`, `new_bias=0.0`, `loss=ln 2` (about 0.693147).

**Part A, k-means:** `points=[[0, 0], [0, 2], [10, 0]]`, `centroids=[[0, 0], [9, 0]]` gives `labels=[0, 0, 1]` and `new_centroids=[[0.0, 1.0], [10.0, 0.0]]`.

**Part A, similarity:** `a=[1, 0]`, `b=[1, 1]` gives about 0.707107.

**Part B, table rows:**

| event_id | user_id | event_time | event_type | status | amount_cents |
|---|---|---|---|---|---|
| 1 | 1 | 2025-01-01 09:00:00 | trade | completed | 100 |
| 2 | 1 | 2025-01-01 10:00:00 | trade | completed | 250 |
| 3 | 1 | 2025-01-01 10:30:00 | trade | failed | 999 |
| 4 | 1 | 2025-01-01 11:00:00 | login | completed | 0 |
| 5 | 1 | 2025-01-01 12:00:00 | trade | completed | 175 |
| 6 | 2 | 2025-01-02 08:00:00 | trade | completed | 500 |
| 7 | 3 | 2025-01-03 08:00:00 | deposit | completed | 900 |

With `n=1` the result is `[(1, 5, 175, 2, -75, 7200), (2, 6, 500, None, None, None)]`.

With `n=2` the result is `[(1, 2, 250, 1, 150, 3600)]`.

## Constraints

- Part A takes lists of finite numbers. All rows have the same length. A wrong shape, an empty input or a value that is not finite raises `ValueError`.
- Part A labels for the logistic step are 0 or 1. The learning rate is positive and finite.
- `n` is a positive integer. Any other value raises `ValueError`.
- Two events with the same `event_time` are ordered by `event_id`, and the larger id is the more recent one.
- A user with fewer than `n` qualifying events gets no row.
- If the chosen event is the user's oldest qualifying event, the row stays and its last three fields are `None`.
- Part B must compute its result in SQL. The window functions need SQLite 3.25 or newer.

## Variants

1. The ML part can be a logistic regression update step, a k-means iteration or a similarity computation (all three come from the source).
2. `nth_recent_trade_gap_to_any_event(conn, n)`: the chosen event is still the n-th most recent qualifying one. The event before it can have any type and status. Return `(user_id, event_id, prev_event_id, prev_event_type, seconds_since_prev)`. This variant was written for this bank.
3. `running_trade_totals(conn)`: for every qualifying event, return `(user_id, event_id, total_cents)`. The total covers that user's qualifying events up to and including this one. Order the rows by user, time and id. The source names this kind of per-user running sum, and the exact task was written for this bank.

## Follow-ups

The source shows no follow-up questions. These were written for this bank.

1. Write the base query a second way (`nth_recent_trade_change_second_form`), and compare the two.
2. What changes between `ROW_NUMBER`, `RANK` and `DENSE_RANK` when two events share a timestamp?
3. What index would you add, and what would it save?
4. What differs in PostgreSQL?
5. How would the logistic step change with L2 regularization or with a very large logit?
6. What should k-means do with an empty cluster?

## Assumptions

- **Schema:** The source gives none. I use the `events` table above.
- **Condition:** The source says only "a condition". I use completed trades.
- **Preceding event:** The source does not say whether it must meet the condition. The base problem says it must, and Variant 2 drops that rule.
- **Difference:** The source does not name it. I return both the amount change and the time gap in seconds.
- **Too few events:** The user is left out.
- **No previous event:** The row stays, with `None` in the previous-event fields.
- **Timestamp ties:** The larger `event_id` counts as more recent. A tie gives a gap of 0 seconds.
- **Time budget:** The source states about 20 minutes for Part A and also advises finishing it in under 15. Plan for 15 and treat 20 as the limit.
- **k-means ties:** A point at equal distance from two centroids takes the lower index.
- **Empty cluster:** Its centroid keeps the old position.
- **Zero vector:** The cosine similarity is 0.0 if either vector has zero length.
