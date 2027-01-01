# k014: Solution

The source shows no example values, so there is nothing to check against it. The code follows the written rules and the Assumptions in `question.md`. All example values were checked by the tests.

**Clarifying questions:**
1. What does a failed call return, and what does `getTask` return for an unknown id? I assume `False` and `None`.
2. Does an assignment that starts in the future count as active now? The written rule checks only the end time, so I follow that and mention the other reading.
3. Do the times in the calls ever go backward? I do not rely on their order.
4. In which order should the active and expired tasks appear? I assume start time, then the order of the assign calls.
5. Is the substring match case-sensitive? I assume that it is.
6. How many tasks and assignments are there? Without limits, I start with a scan for level 2.

**Brute force:** Keep one flat list of all assignment records with a completed flag, and filter it in every call. Let $R$ be the number of assign calls that succeeded and $N$ the number of tasks. An assign, complete or list call costs $O(R)$ plus the sort of its output. A priority listing sorts all tasks in $O(N \log N)$ and cuts the result. This may well be enough for a small assessment. The test file uses it as the reference.

**Optimal approach:** Keep the uncompleted assignments of each user in one list, sorted by end time. The key insight is that the state depends only on comparing the query time with the end time. So at any time $t$ the list splits into two parts. The front part is expired, and the rest is active. Binary search finds the split point, and nothing has to be moved when time passes.

1. **Tasks:** A dictionary maps each id to `(name, priority)`.
2. **Priority listing:** One method selects the `n` smallest keys of the form `(-priority, id)` among the tasks that match. The listing without a filter calls it with the empty string.
3. **Assignment record:** Each record is `(end, start, sequence, task_id)`, where `end = start + ttl`. The sequence number makes every record unique, even for copies of one task.
4. **Quota check:** Take the active part at `start_time` and compare its length with the quota. If there is room, insert the new record at its sorted position.
5. **Completion:** Look through the active part for the task id, and take the match with the smallest `(start, sequence)`. Delete it from the list. A completed record is never read again.
6. **Listings:** Take the active or the expired part, and sort it by `(start, sequence)`.

The split works for any query time, so the calls may arrive in any time order. A design that moves expired records to a second list would give wrong answers when a later call uses an earlier time.

**Why it is optimal:** The claims are limited to the listings.
- A listing that returns $k$ ids must spend $\Omega(k)$ time to write them. The assignment listings spend $O(\log m + k \log k)$ in the base class. The extra cost over $k$ is one binary search and a sort by start time.
- Suppose that only the unordered task table is kept. Then a listing must look at all $N$ tasks, because a task that was not read could have the highest priority. The scan is therefore needed in the base class.
- `FrequentListingTaskManager` keeps an extra order. Its listing without a filter takes $O(n)$ time, which matches the output size.

**Complexity:** Let $m$ be the number of uncompleted assignments of the user, $a$ the number that have not expired at the given time, and $x$ the number that have. Let $n$ be the requested size, at most $N$. Strings count as constant size, and dictionary costs are expected costs.

| Operation | `TaskManager` | `FrequentListingTaskManager` |
|---|---|---|
| `create_task`, `update_task` | $O(1)$ | $O(N)$, from shifting a list |
| `get_task`, `add_user` | $O(1)$ | the same |
| Listing without a filter | $O(N \log n)$ | $O(n)$ |
| Listing with a substring | $O(N \log n)$ | $O(N)$ at worst, and it stops at the `n`-th match |
| `assign_task`, `complete_task` | $O(\log m + a)$ | the same |
| `list_active_tasks` | $O(\log m + a \log a)$ | the same |
| `list_expired_tasks` | $O(\log m + x \log x)$ | the same |

The insertion in `assign_task` shifts only records with a later end. They have not expired at `start_time`, so the shift is part of the $O(a)$ term. The same holds for the deletion. When the times of the calls never decrease, $a$ is at most the quota. The space is $O(N + U)$ for $N$ tasks and $U$ users, plus one record for each uncompleted assignment.

**Variants:**
- **Command processor:** `run_commands` splits a line with `shlex.split`, which handles quotes. A table maps each command name to a method and to its argument types. Integers are checked against the ASCII digits before `int` is called, because `int` also accepts underscores and digits from other scripts. An apostrophe in a name needs double quotes around the name, because a bare one opens a quoted part. A bare backslash disappears from the text, so a name with a backslash is safest in single quotes.
- **Strict window:** `require_started=True` adds the filter `start <= time` to the active part. The expired part needs no change, because an expired assignment has already started. If the call times never decrease, every recorded start is at or before the query time. The filter then removes nothing, so both readings agree. A random test checks this.
- **Very many listing calls:** The subclass keeps `(-priority, id)` for all tasks in a sorted list. An update deletes the old key and inserts the new one. This is worth it only when listings are much more common than updates.

**Follow-ups:**
1. **Sort or heap:** Sorting on every call gives correct results. The source does not confirm whether it is fast enough, but it reports only about 10 tests for each level. I would start with a sort or with `heapq.nsmallest`, which needs no stored heap. A stored heap fits this problem badly. It shows only its top element, so a listing has to pop `n` entries and push them back. An update leaves an old entry behind, and a substring filter may force many pops. If listings dominate, a sorted structure is the better choice.
2. **Shared logic:** The listing without a filter is the filtered listing with an empty substring, because every name contains the empty string. One method then holds the order and the tie-break.
3. **Quota at every moment:** A check at `start_time` alone is not enough with the strict window. Take a quota of 1 and an assignment on $[10, 20)$. A new one on $[5, 15)$ passes the check at 5, but both are active at 10. To prevent this, take all assignments that overlap the new interval. Sort their starts and ends, sweep over them, and find the largest overlap. Reject the call if that number already equals the quota. This costs $O(a \log a)$. The base rule asks only for the check at `start_time`, so I would confirm before adding it.
4. **History:** Store the completion time and keep the record. An assignment was then active at $t$ when $start \le t < \min(end, completed)$. The simple form scans all records of the user. An interval tree over these ranges answers in $O(\log R + k)$ for $k$ results.
5. **Many expired records:** The binary search still finds the active part quickly, so assigning and completing stay fast. Only `list_expired_tasks` grows. I would add a limit and a cursor to it. The output order is by start, so paging needs the expired records in an order that matches the cursor. Ordering the page by `(end, sequence)` avoids the sort. I would also agree on a retention time and move old records to disk.
6. **Threads and servers:** The quota check and the insertion must be one atomic step. Otherwise two calls can both see the last free slot. In one process, one lock for each user protects the assignments, and the task table has its own lock. All users share the user table and the counter of assign calls, so these two need a lock as well. With a database, one transaction locks the user row, counts the active rows and inserts the new one. All data of a user can live in one partition, because no assignment call touches two users.
7. **Time plan:** I would read all four levels first, for about 5 minutes. Levels 1 and 2 should take about 20 minutes together, and level 3 about 25. Level 4 should take about 20. That leaves about 20 minutes for boundary tests. I would store each assignment as its own record from the start, because level 4 needs that.

**Pitfalls:**
- Using `time <= end` for the active state keeps a slot taken for one moment too long.
- A dictionary from task id to assignment loses the second copy of a task.
- Deleting expired records in level 3 loses the data that level 4 lists.
- Completing the first match in a list sorted by end time is wrong, because the rule asks for the earliest start.
- Sorting `(priority, id)` with `reverse=True` also reverses the ids, so ties come out wrong.
- A slice such as `ids[:n]` with `n = -1` returns all but the last id.
- Counting completed assignments against the quota blocks the user forever.
- A boolean or a float id can match an integer key, because `True == 1` and `1.0 == 1` in Python. The code rejects both types.

**How to say it in the interview:**
1. "I will read all four levels first, because the copies in level 4 decide the data model. I will then code and test one level at a time."
2. "Tasks go in a dictionary. Both listings share one method that orders by priority from high to low, then by id."
3. "Each assign call creates its own record with a start, an end and a call number. The end is the start plus the lifetime."
4. "For each user I keep the uncompleted records sorted by end time. At any time, the expired ones are at the front and the active ones follow, so one binary search splits them."
5. "The quota check uses the size of the active part at the start time. Completion picks the match with the earliest start and removes it."
6. "I will test the exact end time, two copies of one task, a full quota and a slot that becomes free. I would also like to confirm whether a future assignment counts as active."
