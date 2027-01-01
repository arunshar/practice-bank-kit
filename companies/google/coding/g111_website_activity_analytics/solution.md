# g111 solution

**Clarifying questions:**

- What starts and ends a session? Is it only `login` and `logout`, or also a gap with no activity?
- What should a login with no logout count as?
- Can one user have several sessions, and do I add them up?
- Do I average over all users, or only over users with a finished session?
- Are the records sorted by time? Can there be duplicates?
- Are all timestamps in one time zone and one format?
- How should two events in the same second be ordered?

**Brute force:** For each activity, scan all records and collect the users. For each logout, scan all records again to find the matching login. With $n$ records and $a$ different activities, the first part costs $O(an)$. The second part costs $O(n^2)$, and it is easy to get wrong when logins repeat.

**Optimal approach:**

- For unique users, keep one set of user ids per activity. A set ignores repeats, so the set size is the answer.
- For time on site, group the logins and logouts by user. Sort each group by time.
- Walk each group once and remember one value, the login time of the open session.
- A login sets that value only when it is empty. A logout adds the difference and empties it.
- The code first groups the events of one second together. This makes the same-second rule independent of input order.

**Why it is optimal:** Counting unique users must read every record, because an unread record could name a new user. So $\Omega(n)$ time is needed, and the sets reach it in expected $O(n)$ time. For time on site, the sort is the only step above linear time. A log that is already in time order needs no sort, and one pass with a dictionary of open sessions is $O(n)$. I do not claim a lower bound for unsorted input.

**Complexity:**

- Unique users takes $O(n)$ expected time. It uses space proportional to the number of distinct (activity, user) pairs.
- Time on site takes $O(n + \sum_u m_u \log m_u)$ expected time, where $m_u$ is the number of login and logout events of user $u$. This is at most $O(n \log n)$.
- Time on site uses $O(n)$ space.

**Variants:**

- **Users with a finished session:** Divide the total time by the number of such users. It answers "how long is a measured visit per user". This is the default here.
- **All users:** Divide by every user in the records. It treats an unmeasured visit as zero, so it understates the time. On the source records the two answers are 1800 and 600 seconds.

**Follow-ups:**

1. **No logout:** Use an inactivity timeout. Sort all events of a user, and start a new session when the gap to the previous event exceeds a limit such as 30 minutes. A session then lasts from its first event to its last. The limit is a product choice, so I would ask for it. A visit with one event has length zero, which is a known weakness. Client heartbeat events reduce it.
2. **Too large for one machine:** Partition the records by `user_id`, so all events of a user reach one worker. Each worker returns its total seconds and its user count. The final step adds both and divides once. Averaging the workers' averages would be wrong when their user counts differ. For unique users, partitioning by user also means that the per-activity counts can simply be added. If an approximate count is enough, a HyperLogLog sketch per activity uses fixed memory and two sketches can be merged.
3. **Live stream:** Keep state per user and sort late events within an allowed lateness window. A watermark (a time before which no more events are expected) tells when a second is final. Unfinished sessions expire after a timeout, so memory stays bounded. Events later than the window go to a correction job.
4. **SQL:** `UNIQUE_USERS_SQL` is a `GROUP BY` with `COUNT(DISTINCT user_id)`. `TIME_PER_USER_SQL` in `solution.py` follows the same rules as the Python code. It uses window functions to find whether a session was open and when it began. In an interview, I would first write the short version for a clean log, shown below, and then say what it misses.

```sql
-- Clean log only: logins and logouts alternate and no two share a second.
WITH paired AS (
    SELECT user_id, ts, activity,
           LEAD(ts)       OVER (PARTITION BY user_id ORDER BY ts) AS next_ts,
           LEAD(activity) OVER (PARTITION BY user_id ORDER BY ts) AS next_activity
    FROM events
    WHERE activity IN ('login', 'logout')
)
SELECT user_id,
       SUM(CAST(strftime('%s', next_ts) AS INTEGER)
           - CAST(strftime('%s', ts) AS INTEGER)) AS seconds
FROM paired
WHERE activity = 'login' AND next_activity = 'logout'
GROUP BY user_id;
```

This short query counts the latest of several repeated logins, while the bank rule counts the earliest. To average over all users, divide the sum of `seconds` by `SELECT COUNT(DISTINCT user_id) FROM events`.

**A join to practice:** The report says the SQL section covered joins and aggregation. This query averages over all users. It assumes that `per_user` holds the result of `TIME_PER_USER_SQL`.

```sql
SELECT AVG(COALESCE(p.seconds, 0)) AS average_seconds
FROM (SELECT DISTINCT user_id FROM events) AS u
LEFT JOIN per_user AS p ON p.user_id = u.user_id;
```

**PostgreSQL differences (not run):** Replace `CAST(strftime('%s', x) AS INTEGER)` with `EXTRACT(EPOCH FROM x)::bigint`. Store `ts` as `timestamp`. Replace `MAX(activity = 'login')` with `MAX((activity = 'login')::int)`, and replace `MAX(activity = 'logout')` with `MAX((activity = 'logout')::int)`.

**Pitfalls:**

- Comparing only the time of day breaks a session that crosses midnight. Parse the whole timestamp.
- Using `.seconds` on a `timedelta` drops whole days.
- Pairing records in input order breaks on out-of-order logs.
- Taking last logout minus first login counts the time between two sessions.
- Counting rows instead of distinct users inflates the first result.
- Dividing by zero happens when no session is finished.
- Sorting tuples of (time, activity) puts `login` before `logout` in the same second. That loses the second of two touching sessions.

**How to say it in the interview:**

1. "I will restate the two results, and then agree on what a session is."
2. "I propose login to the next logout, summed per user. Unfinished sessions add nothing. Do you want the average over measured users or all users?"
3. "Unique users is one pass with a set per activity."
4. "For time, I group by user, sort by parsed timestamp and keep one open login time."
5. "Let me dry-run the sample. User 1 gets 1800 seconds, and users 2 and 3 never log out."
6. "The sort makes this $O(n \log n)$ at most. Next I would cover same-second events, timeouts and very large logs."

If time runs out, name each edge case that the code does not handle and say how you would handle it. The report says this discussion was accepted.

**Preparation drills from the report:**

- Write small Python analytics functions in a plain document with no IDE help.
- Practice grouping records by user and by activity with dictionaries and sets.
- Rehearse explaining edge cases that are not finished, and dry-run a small event stream.
