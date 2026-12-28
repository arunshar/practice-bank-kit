# n013: Solution

The source shows no examples, so there was no source example to check. It has one unclear point. A sentence says that a task is gone "beyond" `created_at + ttl`, while its advice drops the task at equality. The code drops it at equality.

**Clarifying questions:**
1. Which shape is it? I read the signatures of all four levels before I write anything, because the look-back decides how I store the data.
2. Does a task still exist at exactly `created_at + ttl`? I assume that it does not.
3. Does `complete_task` remove the task from the list, or only mark it as done? I assume removal.
4. Does an update restart the ttl? I assume that it does not.
5. Can two calls share a timestamp, and can timestamps decrease? I accept equal ones and reject smaller ones.
6. In shape B, what does `assign_task` return when `finish_time <= timestamp`? I return `False`.

**Brute force:** For shape A, the literal version saves a full copy of the list after every change. With $E$ changes and up to $T$ open tasks, that needs $O(E \cdot T)$ space, and the problem forbids it. The simple version that is allowed keeps one event log per user and replays it for each call:

```python
def replay(events, until):
    state = {}  # a dict keeps creation order
    for when, kind, task_id, text, ttl in events:
        if when > until:
            break
        if kind == "add":
            if ttl is None or until < when + ttl:
                state[task_id] = text
        elif task_id in state:  # an expired add was skipped, so skip its later events
            if kind == "update":
                state[task_id] = text
            else:
                del state[task_id]
    return list(state.items())
```

A read costs $O(E)$ for the events of that user. The current list is `replay(events, now)`, so levels 3 and 4 need no new storage. The source recommends this form, and it is a good choice under the 90-minute limit. The test file uses the same fold as its reference.

For shape B, the brute force is one list of assignment records with start, finish and completion time. Each user call scans that list. The source reports that a scan per user passes the hidden tests.

**Optimal approach (shape A):** Store the life of each task in place of the raw events. The key insight is that a task needs only two facts to answer any look-back. The first is the interval $[start, end)$ on which it exists. The second is the list of its descriptions with their times.

1. **Add:** Append a life with `start = timestamp`. Its `end` is `timestamp + ttl`, or open when there is no ttl. The end is known at once, so no cleanup job is needed.
2. **Update:** Find the newest life of the id in a dictionary. If it exists now, append the time and the new text to its edit lists.
3. **Complete:** Set `end = timestamp`. This can only shorten the interval, because a task that already ended cannot be completed.
4. **Read at time $t$:** Walk the lives in creation order and stop at the first one with `start > t`. Keep the lives with `start <= t < end`. Use binary search to find the last edit at or before $t$.
5. **Reused id:** A new add creates a new life, so the old one stays correct for old times.

Compared with the replay, a read no longer visits each edit. A task with a thousand edits costs one binary search.

**Optimal approach (shape B):** Split the assignments of each user into an active list and an overdue list. Time only moves forward, so an assignment moves from active to overdue at most once.

1. **Tasks:** A dictionary maps each id to a record with a numeric creation number. Search and listing share one helper that selects by `(-priority, sequence)`.
2. **Active list:** Each record is `(finish, start, sequence, task_id)`, and the list stays sorted. It is already in the order that `get_user_tasks` returns.
3. **Expiry on demand:** Before a call uses a user, the front part with `finish <= now` moves to the overdue list. After that, the quota check is the length of the active list.
4. **Completion:** Scan the active list for the task id and take the match that was assigned first.

The overdue list needs no sort. Suppose a call at time $t$ moves some records. They all have $finish \le t$, and every record that stays or arrives later has $finish > t$. So each new group belongs at the end.

**Why it is optimal:** The claims here are limited. A read that returns $k$ entries must spend $\Omega(k)$ time to write them. In shape B, `get_user_tasks` and `get_overdue_assignments` meet this bound apart from the cost of moving expired records, and each record moves only once. In shape A, each change takes $O(1)$ expected amortized time and stores $O(1)$ new entries, and any solution must store the accepted changes to answer every look-back. The shape A read is not optimal, because it also visits tasks that already ended. Follow-ups 1 and 2 remove that cost.

**Complexity (shape A):** Let $G$ be the number of tasks the user created up to the asked time, $k$ the result size, and $v$ the largest number of edits of one task. Ids count as constant size.

| Operation | Time |
|---|---|
| `add_task`, `update_task`, `complete_task` | $O(1)$ expected, amortized |
| `get_task_list` | $O(G + k \log v)$ |

The space is $O(E)$ for $E$ accepted changes.

**Complexity (shape B):** Let $N$ be the number of tasks, $L$ the longest name, $a$ the active assignments of the user, $e$ the records that expire in this call, $h$ all assignments the user ever had, and $k$ the result size.

| Operation | Time |
|---|---|
| `add_task`, `update_task`, `add_user` | $O(1)$ |
| `get_task` | $O(L)$ |
| `list_tasks_sorted` | $O(N \log k)$, or $O(N \log N)$ when the limit is at least $N$ |
| `search_tasks` | the same, plus one substring test for each name |
| `assign_task`, `get_user_tasks`, `complete_task` | $O(a + e)$ |
| `get_overdue_assignments` | $O(k + a)$, where $k$ already includes the $e$ new records |
| `get_user_tasks_at` | $O(h + k \log k)$ |

The space is $O(N)$ for the tasks plus one record for each user and each assignment.

**Variants:**
- **Mixed run:** `get_user_tasks_at` reads all records of the user. An active or overdue record was active on $[start, finish)$. A completed record was active on $[start, completion)$. This works only because `complete_task` keeps the record together with its completion time. A version that deletes completed records passes the overdue level but fails this one.
- **Tasks in the look-back:** If the harness also asks for the name or the priority at a past time, give each task the edit lists of shape A.

**Follow-ups:**
1. **Few open tasks, long past:** Keep a second dictionary for each user that holds only the open tasks in creation order. Completion removes an entry. A heap ordered by expiry time removes the expired ones before every add and every read. Each heap entry points to one life of a task, so an old entry never removes a newer task with the same id. The current list then costs $O(k)$ plus the cleanup, and each task is cleaned up once.
2. **Frequent look-backs:** Store every life in an interval tree, with an end of infinity while it is open, and ask for all intervals that contain $t$. That takes $O(\log G + k)$ time, plus a sort by creation order and the binary searches. A simpler choice is a checkpoint of the open ids after every $B$ changes. A read starts at the last checkpoint and replays at most $B$ changes.
3. **Endless history:** First ask how far back a look-back must reach. Lives that ended before that limit can be dropped or moved to disk. For a life that is still open, keep the last edit at or before the limit and all later ones.
4. **Out-of-order changes:** The return values are the main problem, because a late add could change an answer that was already given. For small delays, buffer the changes and apply them in time order. For larger ones, insert each event into a sorted log, replay it, and define clearly which old answers may change.
5. **Many listings:** Keep an ordered set with keys `(-priority, sequence)`. An update removes the old key and inserts the new one in $O(\log N)$. A listing then reads the first $k$ keys.
6. **Threads:** The quota check and the insertion must be one atomic step. Otherwise two threads can both see the last free slot. One lock around each method is correct and simple. With a database, I would lock the user row in the transaction that counts and inserts.

**Preparation notes from the source:** This is the same idea as the time-to-live and look-back levels of the in-memory database assessment. The hidden tests mostly check normal use, so a wrong storage choice costs more than a small slip, because it forces a rewrite at level 3 or 4. Practice level 1 until it takes at most 15 minutes, and prepare the `replay` helper in advance.

**Pitfalls:**
- Deleting an expired or completed task from the store loses the data that the look-back needs.
- Overwriting the description gives the newest text for every past time.
- In a replay, an update of a skipped, expired task must be ignored. Without that check it raises `KeyError` or brings the task back.
- Checking `now > created_at + ttl` for expiry keeps a task for one moment too long.
- A dictionary keyed only by `task_id` mixes up users in shape A, and it mixes up old and new tasks that share an id.
- Sorting on the id as text puts `task_id_10` before `task_id_2`.
- The default separators of `json.dumps` add spaces. The source shows a plain f-string, which works for simple names but gives broken JSON when a name holds a quote.
- A slice such as `ids[:max_results]` with `-1` returns all but the last id. Check for zero or less first.
- Completing the first match in the active list is wrong, because that list is in finish order. The rule asks for the earliest start.

**How to say it in the interview:** The assessment has no interviewer, so use this order as a plan. It also works as a talk track in a live round.
1. "I read the signatures of all levels first. A ttl means shape A, and a quota means shape B."
2. "Level 4 asks about the past, so I never delete or overwrite. Each task keeps the time it started, the time it ended, and its edits with their times."
3. "A task with a ttl gets its end time when it is created. Every read then uses the same test, which is start at or before t, and t before the end."
4. "The current list is a look-back at the current time, so level 4 adds almost no code."
5. "For shape B, each assignment is its own record, because one task can be assigned twice. The quota counts only active records, and completion picks the earliest start."
6. "I test the exact expiry time, one moment before it, a reused id, and two changes at one timestamp. If time runs short, I submit each finished level, because one candidate advanced with 750 of 1000 points. That is one report and not a known cutoff."
