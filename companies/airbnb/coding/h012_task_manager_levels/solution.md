# h012: Solution

All source examples pass as written. The source has two inconsistencies. The level 2 example repeats timestamp 6 although timestamps should strictly increase, so the code accepts equal timestamps. The source also mentions an example that shows `None` for a failed update, and the code follows the written contract and returns `False`.

**Clarifying questions:**
1. What does `assign_task` return when `finish_time <= timestamp`? The source does not say. I return `False` and keep the rule on one line, so it is easy to change.
2. Can two calls share a timestamp? I accept equal timestamps and reject a decreasing one.
3. Is an assignment still active at exactly `finish_time`? It is not, because the interval is half-open. It becomes overdue at that same second.
4. Does an update change the creation order? I assume that it does not.
5. How large can the number of tasks and the quotas be? Without limits, I start with a scan for level 2 and add an index only if it is needed.

**Brute force:** Keep one flat list of tasks and one flat list of assignment records with start, finish and completion time. Every call filters the full list and sorts the result. Let $N$ be the number of tasks and $A$ the number of all assignments ever made. Search and listing cost $O(N \log N)$ plus the text matching. Every user call costs $O(A)$ to filter, plus the sort of its output. This is accepted in an assessment that grades only on tests. The test file uses this version as its reference.

**Optimal approach:** Split the assignments of each user into two lists, active and overdue. The key insight is that time only moves forward, so an assignment moves from active to overdue at most once, and the moves happen in finish order.

1. **Tasks:** A dictionary maps each id to a record with a numeric creation number, a name and a priority. The number avoids the text order in which `task_id_10` comes before `task_id_2`.
2. **One ordering helper:** Search and listing both pass their candidates to `_top_ids`. It selects the smallest `limit` keys of the form `(-priority, sequence)`.
3. **Active list:** Each record is a tuple `(finish, start, sequence, task_id)`. The list stays sorted, so it is already in the order that `get_user_tasks` must return.
4. **Expiry on demand:** Before any call uses a user, `expire(now)` cuts off the front part with `finish <= now` and appends it to the overdue list. No timer or global scan is needed.
5. **Quota:** After that step, the length of the active list is the number of used slots.
6. **Completion:** Scan the active list for matching task ids, take the one that was assigned first, and delete it. A completed record never reaches the overdue list.

The overdue list needs no sort. Suppose a call at time $t$ moves some records. They all have $finish \le t$. Every record that is still active, or that is added later, has $finish > t$. So each new group belongs after everything already in the list.

**Why it is optimal:** The claim is limited to the two list queries of levels 3 and 4. A call that returns $k$ ids must spend $\Omega(k)$ time to write them. Both queries take $O(k)$ time plus the cost of moving expired records. Each assignment moves at most once, so all moves together cost $O(1)$ per assignment, apart from one shift of the remaining active list for each call that expires something. The other calls trade speed for simplicity. An index can beat the scan in level 2, and follow-ups 1 to 3 describe better structures for large inputs.

**Complexity:** Let $N$ be the number of tasks, $L$ the longest name, $a$ the active assignments of the user (at most the quota), $e$ the records that expire in this call, and $k$ the result size. Dictionary costs are expected costs, and ids count as constant size.

| Operation | Time |
|---|---|
| `add_task`, `update_task`, `add_user` | $O(1)$ |
| `get_task` | $O(L)$ |
| `list_tasks_sorted` | $O(N \log k)$, or $O(N \log N)$ when the limit is at least $N$ |
| `search_tasks` | the same, plus one substring test for each name |
| `assign_task` | $O(a + e)$, where the search is $O(\log a)$ and the rest is list shifting |
| `get_user_tasks` | $O(a + e)$ |
| `complete_task` | $O(a + e)$ |
| `get_overdue_assignments` | $O(k + a)$, where $k$ already includes the $e$ new records |

The space is $O(N + U + R)$ records for $U$ users and $R$ assignments that were not completed. Completed records are dropped because no method reads them. Keep them in a third list if the interviewer wants an audit trail.

**Variants:** `TaskQuerySystem` solves the senior version. Three points differ.
- **Whole tasks expire:** A heap of `(expires_at, sequence, task_id)` gives the next task to expire. Every method first removes all tasks that are due. The heap can hold an entry for a deleted task whose id was used again, so the code compares the sequence number before it removes anything.
- **Slots come back:** Each task knows its assignees. Deletion and expiry use the same `_remove` method, so every path gives the slots back.
- **Past counts:** Each user has a log of `(time, new count)`. The answer for a past time is the last entry at or before it, found by binary search in $O(\log c)$ for $c$ changes. The candidate described searching for an entry after the query time, and that would return a later count.

The log must use `expires_at` as the time of an expiry. Suppose a task expires at 10 and the next call comes at 50. If the log says 50, a question about time 20 gets the wrong count. The log stays in time order because tasks expire in heap order, and each expiry is later than the previous call.

Create and expiry cost $O(\log H)$ for a heap of $H$ entries, which can include entries of deleted tasks. Delete and expiry also cost $O(1)$ for each assignee who loses a task. `list_tasks` sorts in $O(N \log N)$.

**Follow-ups:**
1. **Many listings:** Keep a balanced tree or another ordered set with keys `(-priority, sequence)`. An update removes the old key and inserts the new one in $O(\log N)$. A listing then reads the first $k$ keys in $O(\log N + k)$. A plain sorted Python list also works at moderate size, but each insertion shifts $O(N)$ entries.
2. **Faster substring search:** Build an index from every group of three letters to the tasks that contain it. A query intersects the sets for its own groups and then checks the real names, because the index can give false matches. Filters shorter than three letters still need a scan. Each rename must update the index.
3. **Very large quota:** `assign_task` and `complete_task` shift or scan $O(a)$ entries. Use an ordered set for the active records, plus one queue for each pair of user and task in start order. A completion takes the front of that queue after it skips expired entries. Both calls then cost $O(\log a)$ amortized.
4. **Threads:** The quota check and the insertion must happen as one step. Otherwise two threads can both see one free slot. A single lock around each method is correct and simple. A lock for each user allows more parallel work, but then the clock and the task table need their own protection. With a database, I would lock the user row in the transaction that counts and inserts.
5. **Endless history:** First ask how long overdue records must stay visible. Then add a limit and a page token to the query, and move old records to disk. The list is in finish order, so a page starts at a position found by binary search.
6. **Timestamps out of order:** The early move to the overdue list breaks, because a record that is overdue at 20 was still active at 15. For small delays, buffer the calls and sort them before applying. For real questions about the past, keep every record with start, finish and completion time, and evaluate it at the asked time as the brute force does.

**Pitfalls:**
- Sorting on the id as text puts `task_id_10` before `task_id_2`.
- Deleting expired assignments in level 3 loses the data that level 4 needs.
- Using `finish < now` for expiry keeps the slot taken for one second too long.
- Completing the first match in the active list is wrong, because that list is in finish order. The rule asks for the earliest start.
- Sorting on `(priority, sequence)` with `reverse=True` also reverses the creation order.
- The default separators of `json.dumps` add spaces. Removing spaces with `replace` afterwards damages the names.
- A slice such as `ids[:max_results]` with `-1` returns all but the last id. Check for zero or less first.
- A set of task ids cannot represent the same task assigned twice to one user.

**How to say it in the interview:**
1. "I will read all four levels for the data model first, but I will code and test one level at a time."
2. "Tasks go in a dictionary with a numeric creation number. Search and listing share one ordering helper."
3. "An assignment is its own record with a start and a finish, because the same task can be assigned twice. I keep each user's active records sorted by finish, then start."
4. "Before I use a user's data, I move the records that have reached their finish time to an overdue list. Time only moves forward, so each record moves once and that list stays sorted."
5. "The quota is the length of the active list. Completion picks the match with the earliest start, which may not be the first one in the list."
6. "I will test one second before the finish time, the finish time itself, two-digit ids, and overlapping copies of one task. I would also like to confirm what happens when the finish time is not after the start."
