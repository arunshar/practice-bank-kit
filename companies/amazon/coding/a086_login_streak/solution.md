# a086: Solution

The source showed only a short summary. It gave no example with an expected output, so there was no source answer to check. Everything below is original.

**Clarifying questions:**

1. Do you want one overall answer, or one answer per user? I will compute runs per user and return the overall maximum.
2. Does a gap of more than one day mean that the dates differ by more than 1? I will assume so, which means that one missed day resets the run.
3. Can a user log in twice on the same day? I will count that as one day.
4. Are the records in date order? I will assume that they are not.
5. Are the dates already in one agreed time zone? I will assume that they are plain calendar dates.

**Brute force:** For every record, step forward one day at a time and scan the whole list to see whether the same user logged in on that day. One scan costs $O(n)$. There are $n$ starting points and up to $n$ steps from each, so the worst case is $O(n^3)$ time with $O(1)$ extra space.

**Optimal approach:** Convert each date to a day number, which is an integer that grows by 1 per calendar day. Consecutive dates become consecutive integers, so month lengths and leap years need no special code. Then keep one set of day numbers per user. The set also removes duplicates.

The key insight is that each run has exactly one first day. A day $d$ is a first day when $d - 1$ is not in the set. Count forward only from first days, and skip every other day.

1. Put each record into `days[user]` as a day number.
2. For each user and each day $d$ in the set, skip $d$ if $d - 1$ is present.
3. Otherwise walk $d + 1, d + 2, \dots$ while the days are present, and record the length.
4. Return the largest length, or 0 if there were no records.

There is a simpler alternative. Sort each user's distinct days and scan once. Add 1 when the difference from the previous day is 1, and otherwise restart at 1. It costs $O(n \log n)$ time. It is easy to trace by hand, so it is a good choice when the interviewer wants a dry run and does not ask for linear time.

**Why it is optimal:** Each walk stays inside one maximal run, and each run is walked once from its first day. The walks therefore visit each distinct day once, so the total work after grouping is linear.

No correct algorithm can skip a record. Take $n \ge 2$ records that all hold the same user and the same day, so the answer is 1. Suppose that an algorithm answers without reading one of them. That record could hold the next day, and the answer would then be 2. The algorithm sees the same data in both cases, so it is wrong in one of them. The lower bound is $\Omega(n)$, and the set solution meets it in expected time.

**Complexity:** Let $n$ be the number of records and $m$ the number of distinct (user, day) pairs, so $m \le n$. The time is $O(n)$ expected, because set operations take expected constant time. The space is $O(m)$. Dates have a fixed length of 10 characters, and user ids are treated as short.

**Variants:**

1. **One answer per user:** `longest_streak_by_user` runs the same scan and keeps one maximum per user. The base function takes the maximum of its values. The cost does not change.
2. **Report the run itself:** `longest_streak_details` compares the key (negative length, first day, user id) and keeps the smallest one. The tie rule then does not depend on set order. The cost does not change.
3. **Forgive missed days:** `longest_streak_with_missed_days` sorts each user's days. Two neighbors at days $p < d$ have $d - p - 1$ missed days between them, and the run continues when that number is at most the allowance. The cost is $O(n + m \log m)$. An allowance of 0 gives the base problem.
4. **Current streak:** `current_streak` starts at `today` if it is present and at the day before otherwise, and then walks backward. It costs $O(n)$ because it reads the log once. With the sets already stored, only the backward walk remains.
5. **Live log:** `StreakTracker` stores a run length at both ends of each run. A new day $d$ joins the run that ends at $d - 1$ and the run that starts at $d + 1$. The new length is left + 1 + right, and only the two outer ends need an update. Each record takes expected $O(1)$ time. A repeated day must be ignored, because the lengths stored inside a run may be out of date.

**Follow-ups:**

1. **What changes if the records arrive in date order?** Keep the last day and the current run length for each user. A difference of 0 is a duplicate, a difference of 1 extends the run, and anything larger resets it. The time is $O(n)$ and the space is $O(u)$ for $u$ users. This is better than the set when the log is long and the users are few.
2. **How would you handle timestamps and time zones?** Store each login as a UTC instant, and convert it to a calendar date in one agreed zone before the streak logic runs. The product owner has to choose between the user's home zone and one global zone, because the choice changes the answers. Convert with a real time zone database, because dividing seconds by 86,400 gives UTC days and ignores local offsets and daylight saving. A user who travels can skip or repeat a local date, so I would fix a home zone per user.
3. **What if the log does not fit on one machine?** Partition the records by a hash of the user id, so that all days of one user reach the same worker. Remove duplicates of (user, day) before the shuffle to reduce traffic. Each worker returns its best run, and a final step takes the maximum. If one user had too many records for one worker, split by date range as well. Each piece then returns its best run, its run at the left edge and its run at the right edge, and neighboring pieces are joined at the edges.
4. **How would you answer this in SQL?** Number each user's distinct dates in order. Inside one run, the date and the row number both grow by 1, so their difference is constant and identifies the run.

   ```sql
   WITH days AS (
     SELECT DISTINCT user_id, login_date FROM logins
   ), keyed AS (
     SELECT user_id,
            julianday(login_date)
              - ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY login_date) AS run_key
     FROM days
   ), runs AS (
     SELECT COUNT(*) AS length FROM keyed GROUP BY user_id, run_key
   )
   SELECT COALESCE(MAX(length), 0) AS longest FROM runs;
   ```

   This is the SQLite form, and I ran it against the Python solution on random data. In PostgreSQL, `login_date` would be a `DATE` column and the key would be `login_date - CAST(ROW_NUMBER() OVER (...) AS integer)`. I did not run the PostgreSQL form.
5. **How would you test it without running it?** Trace Example 1 by hand first, because it covers order, a gap and two users. Then check the empty log, one login, a duplicate day, a month end, 29 February and a year boundary. When a machine is available, compare the result with a slow calendar walk on random small logs.

**Pitfalls:**

- Mixing users in one set joins Ana's Monday to Ben's Tuesday. The user must be part of the key.
- Comparing the day-of-month numbers fails at the end of a month. Subtract real dates.
- After sorting without removing duplicates, a difference of 0 looks like a break and wrongly resets the run.
- Updating the best length only when a run breaks loses a run that reaches the end of the data.
- Counting forward from every day, without the first-day check, costs $O(m^2)$ on one long run.
- `date.fromisoformat` accepts forms such as `20260503` in Python 3.11 and later. The code checks the exact shape first.

**How to say it in the interview:**

1. "I will treat a streak as one user's consecutive calendar days, count repeated logins on a day once, and return the best length over all users. Is that what you want?"
2. "The brute force looks up the next day by scanning the log each time, and that is cubic in the worst case."
3. "I will turn dates into day numbers and keep a set per user, so the next-day check takes constant expected time."
4. "I only start counting at a day whose previous day is missing. Each run is counted once, so the total is linear."
5. "Let me trace it. Ana has days 1, 2, 3 and 5. Day 1 starts a run of 3, days 2 and 3 are skipped, and day 5 starts a run of 1. Ben has a run of 2, so the answer is 3."
6. "I would also test an empty log, a duplicate day and a leap day. If you prefer less memory on sorted input, I can keep only the last day and the current count per user."
