# o026 solution: ModalLock and FairModalLock

**Clarifying questions:**

- Is the set of modes fixed, or can any string be a mode?
- Does "in request order" apply to each thread or to groups with the same mode?
- Water holds the lock and nobody waits. May a new water thread join at once?
- What should a release do when the lock is idle or held in another mode?
- May one thread acquire twice? May another thread release?
- Do we need timeouts or cancellation?

**Brute force:** Give every request a ticket and keep all unfinished requests in one list. A waiter wakes on every change and scans the list. It may enter when no earlier unfinished request has another mode. With $n$ unfinished requests, one check costs $O(n)$. If every release wakes all waiters, one release can cost $O(n^2)$ work. This version is easy to trust, so the randomized test uses the same rule as its model.

**Optimal approach:**

*Part 1.* Keep the current mode and the number of holders under one `threading.Condition`. An acquire waits while the lock is held in another mode. The last release calls `notify_all`. It must wake everybody, because several waiters may share the mode that wins. Each waiter must check the state again after it wakes, because another mode may have taken the lock first. `wait_for` does that check in a loop.

*Part 2.* Think of the waiting line as groups. Neighbors in the line with the same mode form one group, and a group enters as a unit. The state is the current mode, the holder count and a queue of groups that have not entered yet.

- **Acquire:** If nobody waits, and the lock is idle or already in my mode, I enter. Otherwise I join the last group if it has my mode, or I start a new group behind it. Then I sleep until my group is admitted.
- **Release:** I lower the holder count. If it reaches zero, I take the first group from the queue, set the mode, add the whole group size to the holder count, mark the group as admitted and wake it.

The key insight is that the releasing thread **hands the lock over**. It counts the next group as holders before those threads are awake. The lock is never idle while someone waits. A newcomer therefore cannot slip in between the release and the wake-up. The rule for newcomers also becomes short: if the queue is not empty, wait.

Each group has its own `Condition`, and all of them share one mutex. A release then wakes only the group that can run.

*Trace of level 2:*

| Time | Call | Holders | Queue after the call |
|---|---|---|---|
| 0 | `a0W` | water: 0 | empty |
| 1 | `a1L` | water: 0 | land(1) |
| 2 | `a2W` | water: 0 | land(1), water(2) |
| 4 | `r0W` | land: 1 | water(2) |
| 5 | `r1L` | water: 2 | empty |
| 6 | `a3L`, `a4L` | water: 2 | land(3, 4) |
| 7 | `r2W` | land: 3, 4 | empty |
| 9 | `r3L`, `r4L` | idle | empty |
| 10 | `a0W`, `r0W` | idle | empty |

**Why it is optimal:** There are two separate claims.

*It allows as much sharing as the rules permit.* Take a request $r$ and an earlier request $q$ with another mode. By fairness, $r$ cannot succeed before $q$ has succeeded. The two modes cannot overlap, so $r$ must also wait until $q$ has been released. Every correct lock must therefore hold $r$ back while such a $q$ is unfinished. This lock holds $r$ back only in that case. If all earlier unfinished requests have the mode of $r$, then no other mode holds the lock and no other mode is ahead in the line. In that state $r$ is already admitted.

*It does little work.* A thread that sleeps needs at least one wake-up to continue. Here the lock sends exactly one to each blocked acquire. All other work in a call is a constant number of steps.

**Complexity:** Let $n$ be the number of waiting threads, $g$ the number of waiting groups and $k$ the size of the group that enters.

| Call | Work under the mutex |
|---|---|
| `ModalLock.acquire` | $O(1)$ for each check, and one check for each wake-up |
| `ModalLock.release` | $O(1)$, or $O(n)$ for the last holder, because it wakes everybody |
| `FairModalLock.acquire` | $O(1)$ |
| `FairModalLock.release` | $O(1)$, or $O(k)$ for the last holder |

The $O(k)$ cost is one unit for each blocked acquire, so it is $O(1)$ amortized per acquire. Space is $O(n)$. In `TimedFairModalLock`, a waiter that gives up may remove its group from the middle of the queue, which costs $O(g)$. The time that a caller spends blocked depends on how long the holders keep the lock.

**Variants:**

1. **Level 1:** Same-mode threads 0 and 2 share the lock. Land waits until time 7, because `ModalLock` lets thread 2 pass it.
2. **Level 2:** Thread 2 now waits behind land. Thread 1 enters at time 4 instead of time 7.
3. **Level 3:** The line is `land(1), water(2, 3), land(4, 5), water(6), land(7)`. A single "someone else waits" flag is not enough here. The groups need an order.
4. **Level 4:** Threads 1 to 4 form one group and all enter at time 2. A release that wakes one thread fails this level.
5. **Level 5:** Modes are compared only for equality, so a third mode needs no new code. A version with one flag for water and one for land fails.
6. **Giving up:** `TimedFairModalLock` removes the waiter from its group, and it removes the group when the group is empty. Then it runs the admission step again. Suppose that water holds the lock and the line is `land, water`. When land gives up, the waiting water group must enter at once and share with the current holders.

The source also shows a solution for the fair lock. It uses one `Condition` and wakes all waiters at each change of mode. A woken waiter enters if its group is at the front. I ran a retyped copy of it against the timeline and randomized tests, and it passed them. The difference is cost. Each change of mode wakes all $n$ waiters, so clearing $g$ groups takes up to $O(n g)$ wake-ups. Its rule for newcomers is also longer, because the lock can be idle while threads are still waiting.

**Follow-ups:** (the questions are mine)

1. **Can a thread wait forever?** Not if every holder releases after a finite time and the scheduler runs every ready thread. When a thread joins the line, a finite number of groups stand ahead of it. No newcomer can join those groups, because only the last group grows. The current holders cannot grow in number either, because newcomers wait when the queue is not empty. Each group finishes, so the thread's turn comes. `ModalLock` has no such guarantee.
2. **How many threads wake?** The last release wakes exactly the group that enters. With one shared `Condition`, it wakes everybody, and most of them go back to sleep. That is the thundering herd problem. For the interview, one `Condition` is a fine first version. Offer the split as an improvement.
3. **Acquiring twice in one thread:** With `ModalLock`, a second acquire in the same mode works. With `FairModalLock` it can deadlock. The thread holds water, land starts to wait, and the thread asks for water again. It now waits behind land, and land waits for the thread's first hold. Asking for a different mode while holding the lock deadlocks in both classes. To support reentry, store a count for each thread and let a thread that already holds the lock pass. That is an exception to the fairness rule, so agree on it first.
4. **Exceptions:** Wrap the pair in a context manager that releases in a `finally` block. The wait itself needs care too. If an exception ends the wait before admission, leave the group. If it ends the wait after admission, the thread is already counted as a holder, so give that hold back. `TimedFairModalLock` handles both cases, and a test triggers each one.
5. **Comparison with a reader-writer lock:** Readers share, and a writer excludes everybody, including other writers. In a modal lock every mode shares with itself. To get a fair reader-writer lock, mark the write mode as exclusive. An exclusive request never joins a group and never joins the holders.
6. **Cost of strict order:** If water and land requests alternate, every group has one thread, and nothing runs in parallel. One option is to let same-mode requests pass a waiting group for a limited time or a limited count. That gives larger groups and a bounded delay, but it breaks the stated rule. I would ask for the real workload and measure before I choose.
7. **Testing:** Fixed sleeps are a weak point of the supplied harness, because a slow machine can miss a 10 ms window. My tests wait until the expected state appears, with a long deadline. They also wait until a blocked thread is really waiting, which fixes the arrival order. A model predicts the holders after each step of a random schedule. A separate stress test runs threads freely and checks only that modes never overlap.
8. **Different machines:** Memory is no longer shared, so a lock service must keep the queue and the holders. A holder can crash, so each hold needs a lease that expires. A slow holder may continue after its lease has expired. The protected resource should therefore check a fencing token, which is a number that grows with each grant.

**Pitfalls:**

- **`if` in place of a loop:** A woken thread must check again before it enters `ModalLock`. `wait_for` does this.
- **`notify` in place of `notify_all`:** It wakes one thread of a group and leaves the rest asleep. In `ModalLock` the sleeping threads could have shared the lock. If the woken holder then waits for one of them, the program deadlocks.
- **Checking only the holders:** A fair acquire must also look at the queue. Otherwise water joins water while land waits.
- **Joining an old group:** With the line `land, lava`, a new land request must go behind lava.
- **Idle gap:** If the lock becomes idle before the next group is counted, a fast newcomer can take it.
- **`None` as the idle mark:** If `None` means idle, then `acquire(None)` breaks the lock. This code uses the holder count to tell whether the lock is idle, and it rejects modes that are not strings.
- **Release in the wrong mode:** Check the mode before you lower the count. A silent mistake here lets two modes overlap later.
- **`threading.RLock` or one lock per mode:** A lock per mode keeps threads of the same mode apart, which is the opposite of the task.

**How to say it in the interview:**

1. "I will restate the rule first. The same mode shares, different modes exclude each other, and the fair version serves modes in request order."
2. "For `ModalLock` I need a mode, a holder count and one condition variable. The last release wakes everybody, and each waiter checks again."
3. "This can starve land when water keeps coming, so the fair version needs a line. I will keep a queue of groups, where neighbors with the same mode share a group."
4. "A newcomer enters only if nobody waits and the mode fits. Otherwise it joins the last group or starts a new one."
5. "The last release hands the lock to the first group and counts those threads as holders right away. So there is no gap for a newcomer."
6. "I will trace level 2 by hand and then run the tests one level at a time. After that I can talk about timeouts, exceptions and wake-up cost."
