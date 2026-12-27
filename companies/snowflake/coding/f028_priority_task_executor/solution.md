# f028: solution

**Clarifying questions:**

1. Does a larger or a smaller priority value run first? I assume larger.
2. How does the timestamp break a tie, and what happens when the timestamps match too? I assume earlier first, then insertion order.
3. Is the timestamp only a tie-break, or is it the earliest time at which the task may run? I assume a tie-break.
4. Does `executeTask` return the ID, or does it perform the work? I assume that it returns the ID.
5. What should it do when nothing is left? I assume that it returns `None`.
6. May a task ID run again if it is added after it executed? The stated rule skips it, so I assume no.

**Brute force:** Keep every request in a list. On each `executeTask`, scan the list for the best request whose ID has not executed. With $n$ stored requests, `addTask` costs $O(1)$ and `executeTask` costs $O(n)$. A full drain costs $O(n^2)$ when most IDs are distinct.

**Optimal approach:** Use a heap for the order and a set for the IDs that already executed.

- Each request becomes the tuple `(-priority, timestamp, ticket, task_id)`. Python's `heapq` pops the smallest tuple, so the negative sign puts the largest priority first. The ticket is a counter that grows with each request, and it settles full ties by insertion order.
- `executeTask` pops requests until it finds an ID outside the set. It adds that ID to the set and returns it.
- `addTask` pushes the request. It drops the request at once if the ID already executed, because that request could only be skipped later.

The key insight is that we do not need to find and delete the other requests when a task executes. They can stay in the heap, and we throw each one away when it reaches the top. This is called lazy deletion. The heap decides who is next, and the set decides who is still allowed to run.

**Trace of example 1:** The heap pops `("a", 9, 30)`, and `"a"` joins the set. It then pops `("b", 7, 20)`, and `"b"` joins the set. The third call pops `("a", 5, 10)`, sees that `"a"` is in the set, finds an empty heap and returns `None`.

**Why it is optimal:** Take $n$ requests with distinct IDs and distinct priorities. Adding all of them and then executing all of them returns the IDs in sorted order. Any method that learns the order only by comparing priorities therefore needs $\Omega(n \log n)$ comparisons for these $2n$ calls. The heap uses $O(n \log n)$ in total, so it matches the bound up to a constant factor. The bound covers comparison-based methods only. If priorities came from a small fixed range, buckets could be faster.

**Complexity:** Let $n$ be the number of stored requests and $u$ the number of executed IDs. The bounds treat hash operations as $O(1)$ expected time.

| Operation | Time |
| --- | --- |
| `addTask` | $O(\log n)$ |
| `executeTask` that skips $k$ requests | $O((k+1) \log n)$ |
| Any sequence with $m$ adds and $q$ executes | $O(m \log m + q)$ |

Space is $O(n + u)$. One `executeTask` call can be slow when it skips many requests, but each request is popped at most once. Each add therefore pays for its own later removal, so the amortized cost per call is $O(\log m)$.

**Variants:**

1. **Configurable directions:** Store one sign for priority and one sign for timestamp, and multiply when the tuple is built. The rest of the code does not change. This is why it helps to normalize the direction in one place.
2. **Limited storage:** `CompactTaskExecutor` keeps only the best request for each waiting ID. This is safe because the best request of an ID is always popped before its other requests, and after that the others are all skipped. The class stores a heap plus a map from ID to heap position. A better request replaces the old entry and moves up. A worse request is ignored. With $w$ waiting IDs, each call costs $O(\log w)$ expected time, and the heap holds $w$ entries. The price is a heap written by hand, so I would offer the lazy version first.

**Follow-ups:**

1. **Failed runs:** This is a contract choice, so ask first.
   - If a failure uses up the ID, add the ID to the set before the work starts. This gives at most one attempt. It suits work that is unsafe to repeat, such as a payment.
   - If a failure does not use up the ID, add the ID only after the work succeeds. Another waiting request can then try again, so the work should be safe to repeat.
   - In `TaskRunner` the failed request itself is dropped. If it went back with the same priority, a broken task would return to the top and block everything behind it. A real system would add a retry limit and a growing delay.
   - The compact variant does not fit the second contract, because it has already discarded the other requests that could serve as retries.
2. **Cost:** The table above gives the answer. The worst single call happens when one ID was added $n$ times, one other ID has the lowest priority, and the repeated ID has just executed. The next call pops $n - 1$ stale entries and then the good one. The total over the full run is still $O(m \log m + q)$.
3. **Memory over months:** The rule says that an ID never runs twice, so in general the object must remember every executed ID. The rule needs a limit before memory can be freed. One option is to promise uniqueness only for a time window, such as seven days, and expire old IDs. Another is to have IDs grow in order, so that one low-water mark covers all older IDs. A Bloom filter saves memory, but a false positive would skip a task that never ran, so it is wrong here unless an exact lookup confirms the answer.
4. **Threads:** Put one lock around both methods, because the pop and the update of the set must happen as one step. Otherwise two workers could pop two requests for the same ID, both see that it is absent, and both run it. To let workers wait for tasks, use a condition variable: `addTask` notifies, and a worker waits in a loop until it gets an ID. The work itself must run outside the lock.
5. **Crash after the return:** Use three states: waiting, leased and done. `executeTask` gives the worker a lease with a deadline, and the worker confirms when it finishes. If the deadline passes, the task becomes waiting again. A slow worker may then overlap with its replacement, so this gives at-least-once execution and the work must be safe to repeat. The states must live in durable storage to survive a crash of the whole process.
6. **Timestamp as a start time:** Use two heaps. The first is ordered by timestamp and holds requests that are not due. The second is ordered by priority and holds requests that are due. `executeTask(now)` first moves every request with a timestamp of at most `now` to the second heap, and then it pops as before. Each request moves once, so the amortized cost stays $O(\log n)$.

**Pitfalls:**

- Coding before the four open details are settled leads to a rewrite. Ask about them in the first two minutes.
- A tuple without the ticket falls through to the task ID on a full tie. That gives the wrong order, and it raises `TypeError` when the IDs cannot be compared.
- An `if` in place of the `while` loop skips only one stale request, so the method can return an ID twice.
- Forgetting to mark the ID as executed gives the same bug. Two requests for one ID expose it.
- Checking for duplicates only in `addTask` is wrong. The copies may all arrive before the first one executes.
- A test such as `if task_id:` treats the IDs `0` and `""` as missing. Compare with `None`.
- Finishing the code without running it was reported as a serious miss in this round. Keep at least five minutes for tests.

**How to say it in the interview:**

1. "Before I code, I want to fix four details: priority direction, the timestamp tie-break, the return value, and what happens when nothing is left."
2. "The simple version scans a list on every execute, which is linear. I can do better with a heap and a set of executed IDs."
3. "The heap key is priority, then timestamp, then an insertion counter, so the order is fully defined. When a task executes I leave its other requests in the heap and skip them when they reach the top."
4. "An add is logarithmic. One execute may skip many requests, but every request is popped once, so the amortized cost is logarithmic too."
5. "Now I will run tests: two requests for one task next to a competing task, a full tie, an empty executor, and an add after the task executed."
6. "If execute performs the work, I need to know whether a failure uses up the ID. That decides whether I mark the ID before or after the work."
