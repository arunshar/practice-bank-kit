# c010 solution: Scheduler that runs the highest-priority task and allows cancel

**Clarifying questions:**

- Does a larger number mean a higher priority? I assume yes.
- How are ties broken? I use insertion order.
- What does `execute` do when nothing is active? I return `None`.
- Can an id be used again after it was cancelled or executed? I allow it, and this choice affects the design.
- What happens on a duplicate insert or on a delete of an unknown id? I raise `ValueError` for the first and return `False` for the second.
- Is one thread enough, and is an amortized cost acceptable? The report says that amortized cost is what the interviewer wants.

**Brute force:** Keep a list of tasks and scan it. An append takes $O(1)$ time. `delete` and `execute` both take $O(n)$ time, so $n$ calls can take $O(n^2)$ time. A plain binary heap makes `execute` fast, but `delete` still needs an $O(n)$ scan to find the entry.

**Optimal approach:** The solution uses a max-heap with lazy deletion. Only the top of the heap matters to `execute`, so a cancelled entry can stay inside the heap until it reaches the top.

1. Each insert takes a new ticket number from a counter. The heap stores `(-priority, ticket, task_id)`, because `heapq` is a min-heap.
2. A map `active` stores the current priority and ticket for each active id.
3. `delete` removes the id from `active` and leaves the heap alone.
4. `execute` pops entries until the top entry is live. An entry is live when `active` holds the same ticket for that id.
5. `change_priority` pushes a new entry with a new ticket. The old entry becomes stale because its ticket no longer matches.
6. When more than about half of the heap is stale, the code rebuilds the heap from the live entries.

The key invariant is that each active task has exactly one live entry in the heap. Every other entry is stale. The first live entry that reaches the top is therefore the best active task.

The ticket does two jobs. It breaks ties by insertion order, and it tells an old entry apart from a new entry of the same id. The source notes use a set of cancelled ids, which fails when an id is reused. In Example 3, `a` is cancelled at priority 9 and inserted again at priority 1. If `a` stays in the cancelled set, the new task is lost. If `a` leaves the set, the old entry with priority 9 becomes valid again and runs before `b`.

**Why it is optimal:** Insert $n$ tasks with distinct priorities and then execute $n$ times. The output is the priorities in sorted order. Any algorithm that only compares priorities needs $\Omega(n \log n)$ comparisons in the worst case to sort. So one insert plus one execute must cost $\Omega(\log n)$ amortized, and the heap matches that. This bound covers comparison-based methods only. Integer priorities from a small range allow buckets, which can be faster.

**Complexity:** Let $n$ be the number of active tasks. The rebuild rule keeps the heap at no more than $2n + 64$ entries after each delete, execute or priority change, so its height is $O(\log n)$. Map operations count as expected $O(1)$.

| Call | Amortized | Worst single call |
|---|---|---|
| `insert` | $O(\log n)$ | $O(\log n)$, plus an occasional array resize |
| `delete` | $O(1)$ | $O(n)$ when it triggers a rebuild |
| `execute` | $O(\log n)$ | $O(n \log n)$ when it discards many stale entries |
| `change_priority` | $O(\log n)$ | $O(n)$ when it triggers a rebuild |
| `peek` | $O(1)$, because each discard is charged to an earlier push | $O(n \log n)$ when it discards many stale entries |

Each entry is pushed once and leaves the heap once, so its removal is charged to the call that pushed it. A rebuild of $H$ entries costs $O(H)$ time and removes more than $H/2$ stale entries. Each stale entry came from one delete or one priority change, so that call pays a constant share. Space is $O(n)$.

**Variants:**

1. **Tasks with arguments:** `CallScheduler` stores the function and its arguments in a map under an integer handle. The handle goes into the same scheduler. Each policy becomes one number where larger means sooner: the priority, a constant for first in first out, or `-run_at` for time. The ticket order handles ties in all three cases. A pure first in first out policy needs only a queue and a cancelled marker, so say that you would use a deque there. For the time policy, `run_next(now)` looks at the earliest task and leaves it in place if it is not due. In C++ the stored call would be a `std::function<void()>` that captures its arguments. Ask whether arguments are copied or moved, because a captured reference can outlive its object.

**Follow-ups:**

1. **Change a priority:** Push a new entry with a new ticket and update the map. The old entry is skipped later. The source notes suggest comparing the popped priority with the latest priority. That check fails when the priority goes from 5 to 1 and back to 5, because the first entry looks valid again. The task then runs ahead of its place, and its duplicate entry stays in the heap. The ticket check avoids both problems.
2. **Stricter bounds:** `StrictTaskScheduler` uses a binary heap plus a map from id to heap index. `delete` moves the last entry into the hole and sifts it up or down. Every call then makes $O(\log n)$ comparisons and moves in the worst case, and no stale entries exist. Hash map operations are still expected $O(1)$, and a growing array or map still has rare $O(n)$ resizes. In C++, a `std::set` of `(-priority, ticket, id)` plus a map from id to its key gives $O(\log n)$ insert, delete and extract. With `std::map` as the second map, that bound is worst case with no resizes. The price is more pointer chasing and one allocation per node. Lazy deletion has a cheaper cancel, so I would keep it unless a latency spike on one call matters.
3. **Memory:** Without cleanup, a cancelled low-priority task stays in the heap until it reaches the top, and that may never happen. I rebuild when stale entries exceed the active count plus 64. This keeps memory proportional to the active tasks and adds only $O(1)$ amortized work per cancel. A timer that rebuilds at fixed intervals also works, but it gives no bound between two runs. If the pause of a rebuild is a problem, use the strict version.
4. **Cost argument:** Every heap entry pays for its own push and its own removal at insert time. An `execute` that discards 10,000 stale entries spends work that 10,000 earlier calls already paid for. The most expensive single call is that `execute`, or a `peek` that meets the same stale entries first.
5. **Threads:** One lock around the heap and the map is the right first version, because every call changes both. A blocking `execute` waits on a condition variable while no task is active, and `insert` notifies one waiter. The wait must sit in a loop, because another worker may take the task first. It also needs a shutdown flag, so that waiting workers can exit. Run the task function outside the lock. A delete that arrives after a worker took the task returns `False`, so the caller knows that the cancel came too late.

**Pitfalls:**

- A set of cancelled ids breaks when an id is reused. Compare tickets.
- Without a ticket in the tuple, equal priorities make Python compare the ids. Mixed id types then raise `TypeError`.
- Recording a delete of an unknown id in a cancelled set would cancel a future task with that id.
- `execute` must loop over stale entries. A single `if` returns a cancelled task when two stale entries sit on top.
- `len(heap)` counts stale entries, so use the size of the map for the number of active tasks.
- In the strict version, the entry that fills a hole may need to move up. Sifting only down breaks the heap order.
- A NaN priority compares false with everything and corrupts a heap, so the code accepts integers only.

**How to say it in the interview:**

1. "I will confirm the rules first: a larger number runs first, ties go to the older task, an empty scheduler returns `None`, and ids can be reused."
2. "A heap gives me the best task quickly, but cancelling inside a heap needs a scan. I only care about the top, so I can cancel in a map and clean the heap later."
3. "Each insert gets a ticket. The map holds the current ticket for each id, and an entry counts only if its ticket matches. This also handles reused ids and priority changes."
4. "Each entry is pushed once and removed once, so the cost is $O(\log n)$ amortized. One `execute` can be slow if many cancelled tasks sit on top."
5. "I rebuild the heap when more than about half of it is stale, so memory follows the number of active tasks."
6. "If you need a limit on every call, I would track positions in the heap, or use a balanced tree in C++. I will now test a cancel, a tie, a reused id and the empty case."

**Note on examples:** The source gave no sample data, so there was no source example to check. The three examples are mine, and the tests run each of them.
