# k038 solution

**Clarifying questions:**

- Part A: Is the loss a mean or a sum over the batch? Is there a bias term or regularization?
- Part A: Which distance does k-means use, and what happens to an empty cluster?
- Part B: What are the columns, and is the timestamp unique for a user?
- Part B: Must the preceding event meet the same condition as the chosen event?
- Part B: What should a user with too few events show, and what about an event with no predecessor?

**Brute force:**

For Part B, a correlated subquery can count, for each event, how many of the user's qualifying events are newer. The n-th most recent event has a count of $n - 1$. Without an index this compares pairs of events, so it can cost $O(E^2)$ for $E$ events. It also becomes hard to read once ties need a second column.

For Part A, the direct loops are already the intended method.

**Optimal approach:**

*Logistic step.* For $m$ rows with $d$ features, let $p_i = \sigma(w \cdot x_i + b)$. The gradient is

$$\nabla_w L = \frac{1}{m}\sum_i (p_i - y_i)\,x_i, \qquad \partial_b L = \frac{1}{m}\sum_i (p_i - y_i).$$

Then subtract the learning rate times the gradient. Compute the loss from the logit $z$ as $\log(1 + e^{-|z|})$ plus $\max(-z,0)$ when $y = 1$, or plus $\max(z,0)$ when $y = 0$. The code then never takes $\log 0$. The shorter form $\max(z,0) - zy + \log(1 + e^{-|z|})$ is equal for a finite logit, but it gives `nan` if the logit overflows to infinity.

*k-means.* Assign every point to the nearest centroid, and add the point to that cluster's running sum. Divide each sum by its count. An empty cluster keeps its old centroid.

*Cosine similarity.* Divide each vector by its largest absolute entry, and then by its length. Take the dot product of the results. The first division stops the length from overflowing. Return 0.0 for a zero vector.

*Query.* The key idea is to number each user's qualifying events from newest to oldest. A CTE does the numbering with `ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY event_time DESC, event_id DESC)`. The chosen event has number $n$, and the event before it in time has number $n + 1$. A `LEFT JOIN` of the CTE to itself on those two numbers puts both on one row.

```sql
WITH ranked AS (
    SELECT event_id, user_id, event_time, amount_cents,
           ROW_NUMBER() OVER (
               PARTITION BY user_id ORDER BY event_time DESC, event_id DESC
           ) AS rn
    FROM events
    WHERE event_type = 'trade' AND status = 'completed'
)
SELECT cur.user_id, cur.event_id, cur.amount_cents, prev.event_id,
       cur.amount_cents - prev.amount_cents,
       CAST(strftime('%s', cur.event_time) AS INTEGER)
         - CAST(strftime('%s', prev.event_time) AS INTEGER)
FROM ranked AS cur
LEFT JOIN ranked AS prev
       ON prev.user_id = cur.user_id AND prev.rn = cur.rn + 1
WHERE cur.rn = ?
ORDER BY cur.user_id;
```

**Why it is optimal:**

- **Logistic step:** A full-batch gradient depends on every feature value. With zero weights, for example, changing one value $x_{ij}$ changes gradient entry $j$, because $p_i - y_i$ is not zero. So any exact method must read all $md$ values, and the loop does a constant amount of work for each.
- **k-means and cosine:** The code is the direct method. The cosine reads each entry a constant number of times. I make no optimality claim for the k-means assignment step, and faster methods exist that skip distance checks.
- **Query:** It scans the events once and orders the qualifying rows by user and time. An index can supply that order. I make no claim that the database picks the best plan.

**Complexity:**

- Logistic step: $O(md)$ time and $O(d)$ extra space.
- k-means iteration with $k$ centroids: $O(mkd)$ time and $O(kd + m)$ space.
- Cosine similarity: $O(d)$ time and $O(d)$ extra space.
- Query: $O(E \log E)$ time and $O(E)$ space when the database sorts the rows. The join then depends on the plan. SQLite can build a temporary index for it, so check `EXPLAIN QUERY PLAN`.

**Variants:**

- **Preceding event of any type:** Run `LAG` over all events first, then filter to qualifying rows and number them. A `WHERE` clause runs before window functions in the same `SELECT`, so filtering too early would hide the other events.
- **Running total:** Use `SUM(amount_cents) OVER (PARTITION BY user_id ORDER BY event_time, event_id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)`. The default frame is a `RANGE` frame, which gives tied ordering values the same total. The unique `event_id` in the order already avoids ties here, and `ROWS` states the intent.
- **Other ML warm-ups:** k-means and cosine similarity are in `solution.py`.

**Follow-ups:**

1. **A second form:** Use `LAG` in ascending order to carry the previous id, amount and time onto each row. Number the rows in descending order in the same CTE, then keep `rn = ?`. This needs no self-join. It computes `LAG` for every row, although only one row per user survives. `nth_recent_trade_change_second_form` holds it.
2. **Ranking functions:** `ROW_NUMBER` gives distinct numbers, so exactly one row is n-th when the order is unique. `RANK` gives tied rows the same number and then leaves a gap. `DENSE_RANK` gives the same number and leaves no gap. With either one, a user can get several rows or none for a given n, if the order has no tie-breaker.
3. **Index:** A partial index fits: `CREATE INDEX i ON events(user_id, event_time DESC, event_id DESC, amount_cents) WHERE event_type = 'trade' AND status = 'completed'`. In a local SQLite 3.53 plan, it covers the query and removes the sort for the window. With ascending time and id, the plan still sorts those two terms. The plan also keeps a temporary index for the join and a sort for the final `ORDER BY`. The cost is slower writes and more storage.
4. **PostgreSQL:** The window functions, the CTE, `LEFT JOIN` and the named `WINDOW` clause work the same way. Store the time as `timestamptz` and compute the gap with `EXTRACT(EPOCH FROM (cur.event_time - prev.event_time))`, because `strftime` does not exist there. Parameters use the driver's style, such as `%s` in psycopg, in place of `?`. `DISTINCT ON` picks the first row per user, but it does not pick the n-th by itself. I did not run the query on PostgreSQL.
5. **L2 and large logits:** Add $\lambda w$ to the weight gradient and $\frac{\lambda}{2}\lVert w\rVert^2$ to the loss, and usually leave the bias out. For large logits, branch the sigmoid on the sign of $z$ and use the loss form above.
6. **Empty cluster:** Keeping the old centroid is simple. Another choice is to move it to the point that is farthest from its own centroid. Say which one you use.

**Pitfalls:**

- Writing only `GROUP BY` with `MAX(event_time)` finds the newest time, and it does not extend to the n-th event.
- You cannot filter on a window result in the `WHERE` clause of the same `SELECT`. Wrap it in a CTE or a subquery.
- An inner join drops users whose chosen event has no predecessor.
- Ordering by time alone makes the result depend on the plan when two times are equal.
- Filtering the status after numbering gives the wrong n-th event.
- In the ML part, forgetting to divide by $m$ changes the step size. Updating a weight inside the sample loop turns the batch step into a different method.

**How to say it in the interview:**

1. "I will finish the ML method first and keep it to about 15 minutes."
2. "I will state the shapes, the loss and the edge cases, then write the loop and check one small case by hand."
3. "For the query, one output row means one user. I will confirm the condition, the tie rule and the missing-row rule."
4. "A CTE keeps the qualifying events. It partitions by user, orders by time and id descending, and numbers the rows."
5. "I keep row n and left join row n + 1, which is the previous event. Then I subtract."
6. "I will test a user with too few events, a user with exactly n and a timestamp tie."

**What the source says about the round:**

- The window function half is the most common failure point. Interviewers appear to test whether you can go beyond `GROUP BY`.
- Explain the plan aloud. Name the partition columns, the ordering columns and what the inner CTE returns. Reasoning matters more than perfect syntax on the first try.
- The suggested spoken plan is a CTE partitioned by user and ordered by time, a row number filter for the N-th event, and a self-join for the difference.
- The ML half is short and clear, so finish it cleanly and move on. A logistic regression gradient step is called the most common warm-up.
- For practice, drill rolling sums, rankings inside a partition and differences with `LAG`. The source names public SQL window exercises and a set of hard public SQL problems.

**Note on the source:** The source gives no examples or exact prompts, so there is no source example to check. The source also gives two time budgets for Part A, about 20 minutes and under 15 minutes.
