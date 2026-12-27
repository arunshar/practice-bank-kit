# b040: Task scheduler with seller tiers and turns (solution)

**Clarifying questions:**

1. What do I return when nothing is queued? I will return `None`.
2. Where does a seller go when it ran out and then gets new work? I will put it at the back of the rotation.
3. Does a turn end at once when the seller runs out, or at the next process call? I will end it at once.
4. Can a task ID repeat? I will reject an ID that is still queued.
5. Can the tier of a seller change? I will use the latest tier, starting with the next turn.
6. Are the priorities only 1, 2 and 3? If so, I can replace the heap with three queues.

**Brute force:** Keep all tasks in one list in arrival order, and keep a list of sellers in turn order. Each `process_next_task` call scans the whole list for the tasks of the current seller and picks the smallest priority. With $T$ queued tasks and $S$ sellers with work, one call takes $O(T + S)$ time. The space is $O(T)$. The tests use this kind of model, with a join number per seller in place of the turn order.

**Optimal approach:** The problem has two separate orders, so I give each one its own structure.

- **Between sellers:** A queue called the rotation holds the sellers in turn order. The seller at the front owns the current turn.
- **Inside a seller:** Each seller has three FIFO queues, one for each priority. The next task is the head of the first queue that is not empty.

The key insight is one invariant. Between calls, the rotation holds every seller with queued tasks exactly once, and it holds no other seller. One integer, `remaining`, stores how many places are left in the turn of the front seller. The value 0 means that this turn has not started.

`receive_task` adds the seller to the back only if the seller had no queued task. This one check stops a seller from entering the rotation twice.

`process_next_task` does these steps:

1. It returns `None` when the rotation is empty.
2. It looks at the front seller. If `remaining` is 0, it sets `remaining` to the quota of that seller's tier.
3. It takes the best task of the seller and lowers `remaining` by one.
4. If the seller has no task left, it removes the seller and sets `remaining` to 0.
5. Otherwise, if `remaining` is 0, it moves the seller to the back.

This is the trace of Example 2. The rotation is shown after each call.

```text
receive a1, b1, b2    rotation A B    remaining 0
process -> A a1       rotation B      remaining 0   A ran out, so it leaves
receive a2            rotation B A    remaining 0   A joins at the back
process -> B b1       rotation A B    remaining 0   the quota of B is used
process -> A a2       rotation B      remaining 0   A ran out again
process -> B b2       rotation empty  remaining 0
```

**Heap version:** The usual first answer gives each seller a heap of `(priority, arrival number, task_id)`. It is correct, and it is the right choice when a priority can be any number. With only three priorities, the three queues give the same order without the logarithm. `HeapSellerTaskScheduler` changes only the queue type, because the turn logic does not depend on it.

**Why it is optimal:** Every call takes at least constant time, and each call here takes constant time on average. So no method can be faster by more than a constant factor. The space also matches a lower bound up to a constant factor. The scheduler must be able to return each of the $T$ queued IDs later, so it has to store $T$ of them.

The heap version has its own argument. Give one seller $n$ tasks with distinct priorities and then process them all. The output is the sorted order, and there are $n!$ possible orders. A method that only compares priorities therefore needs at least $\log_2 n! = \Theta(n \log n)$ comparisons in the worst case. The heap takes $O(n \log n)$ time for this input. The bound does not apply to the three queues, because they use the priority as an index.

**Complexity:** Let $T$ be the number of queued tasks and $m$ the number of queued tasks of the seller in the call. Hash table steps are counted at their average cost.

| Class | `receive_task` | `process_next_task` | `cancel_task` | Space |
|---|---|---|---|---|
| `SellerTaskScheduler` | $O(1)$ | $O(1)$ | not offered | $O(T)$ |
| `HeapSellerTaskScheduler` | $O(\log (m + 1))$ | $O(\log (m + 1))$ | not offered | $O(T)$ |
| `LateTurnEndScheduler` | $O(1)$ | $O(1)$ | not offered | $O(T)$ |
| `CancellableScheduler` | $O(1)$ | $O(1)$ | $O(1)$ | $O(T)$ |

The number of stored sellers never matters on its own. A seller is deleted when it runs out, so there are at most $T$ of them. The late variant can hold one extra seller that has just run out. The quota table adds one entry for each tier.

**Variants:**

1. **Any integer priority:** Use one heap per seller. The arrival number breaks ties, and it also stops Python from comparing two task IDs.
2. **Other tiers:** The quota comes from a table, so a new tier is a new entry. The code has no branch on the name `VIP`.
3. **Late end of a turn:** The check for the end of a turn moves to the start of the next process call. The front seller stays in place until then, even when it has no tasks. The two rules differ only when a task arrives between the last task of a turn and the next process call. If all tasks arrive before the first process call, both rules give the same output. I would name both rules and let the interviewer choose.
4. **Cancellation:** A cancelled task can sit in the middle of a queue, and its seller can sit in the middle of the rotation. A `deque` needs linear time to delete there. An `OrderedDict` keeps insertion order and deletes any key in $O(1)$ average time, so it replaces both kinds of queue. A map from the task ID to its seller and bucket finds the task. If the cancelled task was the last one of the front seller, `remaining` must go back to 0.

**Follow-ups:**

1. **Longest wait:** "Suppose that $k$ sellers are ahead when my seller joins. Each of them can finish at most one turn before mine, because it then goes behind me. A turn has at most two tasks, so my first task runs within $2k + 1$ process calls. New work for the other sellers cannot change this." A random test checks this bound while the sellers ahead keep getting urgent work. The bound covers the first task of the seller only. A low-priority task can wait much longer.
2. **Old tasks with priority 3:** "They can wait forever, because the rule inside a seller is strict. I would ask whether that is acceptable. If it is not, I would add aging, so a task gains one priority level after each fixed waiting time. Inside one bucket the head has waited longest, so I still compare only the three heads. The call stays $O(1)$." The turns between sellers do not change.
3. **Several workers:** "I put one lock around both methods, because a process call reads and changes the rotation, the quota and a queue together. The critical section is short, so one lock is a good start. The worker runs the task outside the lock. Idle workers wait on a condition variable, and `receive_task` wakes one of them." Then name the limit. The scheduler fixes the order in which tasks start. Two tasks of one seller can run at the same time and finish in the other order. If that is not allowed, a seller stays out of the rotation while one of its tasks runs.
4. **Tasks of different length:** "The rule counts tasks, so a seller with long tasks gets more machine time. I would switch to deficit round robin. Each seller has a credit, and each turn adds an amount that depends on its tier. The seller runs tasks while its credit covers their cost, and it carries the rest to its next turn. A seller that runs out loses its credit, so it cannot save it up." This needs a cost estimate for each task. Without one, I would charge the measured time after the task finishes.
5. **Crash and restart:** "I write each accepted task to a durable log before I confirm it. I also log each hand-out and each completion. After a restart I replay the log, which rebuilds the queues, the rotation and the remaining quota, because the scheduler is deterministic. A task that was handed out but not completed goes back into the queue." A task can then run twice, so the handler has to be idempotent. This means that a second run has no extra effect. Snapshots keep the replay short.
6. **Tests:** "I start with two tiers and equal priorities. Then I test a VIP seller that runs out after one task, a seller that comes back, and a new seller that arrives right after a turn ends. I also test an empty scheduler and a tier change inside a turn. Last, I run random calls against a slow model that scans lists." A small number of sellers and a short backlog make sellers run out often, and most turn bugs appear there.

**Pitfalls:**

- Adding the seller to the rotation in every `receive_task` call puts it there twice, and it then gets extra turns.
- Forgetting to reset `remaining` when a VIP seller runs out makes the next seller inherit the leftover place. A STANDARD seller gets one task either way, so the bug stays hidden. A VIP seller gets one task when it should get two.
- Using one global heap keyed by priority breaks the turns between sellers.
- Pushing `(priority, task_id)` on the heap breaks ties by ID, and Python raises an error when the IDs cannot be compared.
- Indexing a list with `priority - 1` accepts priority 0 without an error, because index -1 is the last bucket.
- Changing `remaining` when a tier changes in the middle of a turn is easy to get wrong. Reading the quota only at the start of a turn avoids this.
- Checking `if current:` for the current seller fails for a seller ID of 0 or an empty string.
- Updating the tier before the whole task is checked leaves a change behind when the task is rejected.
- In Python, `x in some_set` does not raise an error when `x` is itself a set. The code calls `hash` on both IDs first, so a bad ID cannot fail after the seller has joined the rotation.

**Practice plan:** The source suggests four hand traces. They cover two tiers, equal priorities, a seller that runs out during its turn, and a seller that gets new work later. After each call, check four things: the priority order, the arrival order, the places left in the turn, and that no seller is in the rotation twice.

**How to say it in the interview:**

1. "There are two orders here. One is inside a seller, by priority and arrival. The other is between sellers, by turns. I will use one structure for each."
2. "Four policies are open. I will return `None` when nothing is queued, put a returning seller at the back, reject an ID that is still queued, and apply a tier change from the next turn. Is that fine?"
3. "A heap per seller works, with priority and arrival number as the key. Priorities are only 1 to 3, so three FIFO queues per seller give the same order in constant time."
4. "The rotation is a deque, and my invariant is that it holds every seller with work exactly once. A seller joins only when it goes from no tasks to one task. I also keep the places left in the current turn."
5. "Processing takes the best task of the front seller. The turn ends when the seller runs out or the quota is used. In the first case the seller leaves, and in the second it goes to the back."
6. "Now I trace a VIP seller that runs out after one task and comes back behind a STANDARD seller. Both methods take constant time on average, and the space grows with the number of queued tasks."
