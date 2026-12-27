# d054 solution

**Read this first:** The example and the written rules disagree. `complete` waits only on `charge`, and `charge` succeeds at time 100. The example still shows `complete` as `PENDING` after `RUN 100`.

The written rules alone also make the refund unreachable. Here is the argument. `complete` cannot depend on the refund node, so only tasks stand above it. The first `RUN` therefore finishes all of them and reaches `complete`. The refund node's task finishes in that same `RUN` at the earliest, so the elapsed time is at most $0$. $0$ is not strictly greater than a timeout of zero or more. The order therefore completes before any refund can be due.

Some rule is missing. This bank chooses that `complete` runs only in a `RUN` that started with its predecessors already succeeded, and that a due refund goes first. `solve(text, False)` gives the written rules only, and a test records what they print for the example.

**Clarifying questions:**

- What keeps `complete` pending at time 100? Does it need a later `RUN`, or an outside event such as a delivery confirmation?
- If a refund is due and completion is ready in the same `RUN`, which wins?
- Does the refund clock start at the order start time or at the task's completion time?
- Can a `timeout_refund` node have more than one predecessor?
- Can tasks follow `refund` or `complete`, and should they still run?
- Can `RUN` times go backwards or repeat?

**Brute force:** On each `RUN`, scan all nodes, run any node that is allowed to run, and repeat until a whole scan changes nothing. With predecessor lists, one scan costs $O(V+E)$. A chain defined in reverse order needs $V$ scans, so one `RUN` costs $O(V(V+E))$.

**Optimal approach:** Keep for each node a count of predecessors that have not succeeded. Keep a list of tasks whose count is zero. Running a task lowers the count of each child, and a child that reaches zero joins the list. Each node succeeds at most once, so each edge is followed at most once over the whole life of the order.

The two special nodes need no list. After the list of tasks is empty, check the refund count and the elapsed time. Then check `complete`. For the bank rule, record before running any task whether the `complete` count is already zero. After a refund or a completion, run the list again for tasks that follow the winner.

**Why it is optimal:** The program must read all $V$ nodes and $E$ edges, which takes $\Omega(V+E)$ time. Each `GET` prints $V$ statuses, so it needs $\Omega(V)$ time. The method meets both bounds, and a `RUN` with no new work costs $O(1)$.

**Complexity:** Creation is $O(V+E)$, including the cycle check and the two branch checks. All `RUN` operations together cost $O(V+E+R)$ for $R$ runs. Each `GET` costs $O(V)$. Space is $O(V+E)$. These counts treat hashing an id as constant time.

**Variants:**

- **Written rules only:** Pass `False` for `complete_waits_for_next_run`. No order can then be refunded, for the reason shown at the top.
- **Another reading of the gap:** `complete` could be held for as long as the refund clock is running. That also matches the example. In the example's workflow the order could then never complete, so this bank does not use it.

**Follow-ups:**

1. **Failing tasks and double charges:** Add `FAILED` and `RETRYING` states with an attempt limit and backoff with random delay. Send an idempotency key, for example the order id plus the node id, with every external call. The receiver returns the first result for a repeated key. After a timeout the outcome is unknown, so query it or retry with the same key.
2. **Crashes:** Store the order status, each node status, completion times and the workflow version in a database. Commit each node transition in one transaction. Write the outgoing command into an outbox table in the same transaction, and let a relay send it. Delivery is then at least once, so receivers must deduplicate. On restart, load unfinished orders and recompute the counts.
3. **Refunds on time at scale:** When the task before the refund succeeds, store a deadline. A scheduler reads due deadlines from an index on that column, or from a delay queue, and calls `RUN`. The first refundable second is completion time plus timeout plus one, because the comparison is strict. Workers claim rows in small batches and shard by order id.
4. **Two workers:** Make the final status change a compare-and-set, such as `UPDATE orders SET status = 'REFUNDED' WHERE id = ? AND status = 'PROCESSING'`. Only one such update changes a row, and only that worker requests the refund. A lock or a per-order queue also works inside one process.
5. **Changing definitions:** Give each definition a version and pin each order to the version it started with. New orders use the new version. Moving a live order needs an explicit mapping of old nodes to new ones.

**Pitfalls:**

- Using `>=` for the timeout. The elapsed time must be strictly greater.
- Starting the clock at the order start time.
- Checking `complete` before the refund, which makes the refund lose at time 111.
- Passing over the nodes only once in definition order. A child may be defined before its parent.
- Printing nodes in execution order. The output uses definition order.
- Recursing down a long chain and hitting Python's recursion limit.

**How to say it in the interview:**

1. "Let me restate the node types and the two final states, then check the example against the rules."
2. "At time 100 the rules would run `complete`, but your output shows it pending. What rule holds it back?"
3. "I will model each node as pending or succeeded, and the order as processing, completed or refunded."
4. "A count of unfinished predecessors per node tells me what is ready, so I never rescan the graph."
5. "Inside one run I finish tasks, check the refund, then check completion. I will test elapsed equal to the timeout and one second more."
6. "In production I would persist transitions, guard the final status with compare-and-set, and schedule the refund deadline."
