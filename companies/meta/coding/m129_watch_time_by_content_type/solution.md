# m129: Solution

**Clarifying questions:**

- Is the mean taken over users who watched that category, or over every user? The statement says users with a valid event in that category.
- Does a 0 ms event make a user count? It is valid, so it does.
- What happens to an event whose content has no flag? I skip it and say so.
- Are there duplicate events that need removal? I count every event.
- How should the two decimals round a tie? I round halves up.
- Does all of this fit in memory? $10^6$ events fit easily.

**Brute force:** Collect the set of users. For each user and each category, scan all events, check each duration, look up the flag and add. This takes $O(U \cdot N)$ time for $U$ users. It reaches about $10^{12}$ steps when every event has its own user.

**Optimal approach:** Read the events once and keep one running sum per user in each of two dictionaries. A user enters a dictionary only through a valid event. The size of a dictionary is therefore the correct denominator, with no extra bookkeeping. At the end, divide the sum of each dictionary's values by its size, and return 0 for an empty one.

The order matters. Filter first, then group by user, then average the group sums. A mean over events gives a different and wrong number.

**Why it is optimal:** Any correct algorithm has to read every event in the worst case, because the duration of an unread event could change an average. It also has to learn the flags of the content it sees. This method does a constant expected amount of work per input line, so it matches the cost of reading the input.

**Complexity:** Time is $O(N + M)$ expected, because dictionary operations take constant expected time. The aggregation needs $O(U + M)$ extra space. The text reader also holds the parsed events, which adds $O(N)$. A streaming reader avoids that if it gets the flags first.

**Variants:** The source shows none.

**Follow-ups:**

1. **Every active user in the denominator:** Divide both sums by the size of the union of the two user sets. A user who only watched human-made content then lowers the AI average. Ask which metric the team wants. One measures depth among watchers, and the other measures reach as well.
2. **Data split across machines:** Each machine returns its per-user sums. Add them by user id, and average only at the end. Averaging the machines' averages is wrong, because machines hold different numbers of users. If the events are partitioned by `user_id`, no user spans two machines. Each machine can then send only a sum and a user count per category.
3. **SQL:** Filter the valid rows, join to the content table, group by category and user, then average the group sums. A `NULL` duration fails `BETWEEN`, so missing values drop out. An inner join drops unflagged content. A category with no rows returns no row, so the caller fills in 0.

```sql
WITH per_user AS (
    SELECT c.is_ai, v.user_id, SUM(v.duration) AS total
    FROM views AS v
    JOIN content AS c ON c.content_id = v.content_id
    WHERE v.duration BETWEEN 0 AND 200000
    GROUP BY c.is_ai, v.user_id
)
SELECT is_ai, AVG(total) FROM per_user GROUP BY is_ai;
```

In PostgreSQL, `is_ai` is a real `BOOLEAN`, and `AVG` over these integer sums returns `NUMERIC`. `ROUND(AVG(total), 2)` then rounds halves away from zero, which matches the report for these non-negative values. A raw text column needs a `CASE` with a regular expression before the cast. SQLite stores the flag as 0 or 1.

4. **Events larger than memory:** Hash the events by `user_id` into files, so that each user lands in one file. Process one file at a time and keep only a sum and a user count for each category. An external sort by `user_id` works too.

**Pitfalls:**

- Averaging over events instead of over per-user sums.
- Dividing by all users when the category has fewer watchers.
- Dropping a valid 0 with a truthiness test such as `if not duration:`.
- Treating 200000 as invalid.
- Applying the 200000 cap to a user's sum. The cap is for one event.
- Treating the string `"false"` as a true flag.
- Dividing by zero when a category has no users.
- Printing with float formatting, which shows an exact 0.125 as `0.12`. The code rounds with integers.

**How to say it in the interview:**

1. "I will restate the metric: clean the events, sum per user and category, then average over the users present in that category."
2. "I have two open points, which are content with no flag and the tie rounding. Here is what I will assume."
3. "The flags become a dictionary, and one pass over the events fills two per-user sum dictionaries."
4. "That is linear in events plus content, and the memory grows with users."
5. "I will test 0, 200000, 200001, `NA`, a user with only one category, and an empty category."
6. "At larger scale I would partition by user, or write the same two-level aggregation in SQL."
