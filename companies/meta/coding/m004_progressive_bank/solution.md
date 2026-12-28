# m004: Solution

**Clarifying questions:**
1. If a payment is due at time 10 and I cancel it at time 10, which one happens first? I assume that the payment runs first.
2. What happens when a payment is due and the account has too little money? I assume that it is dropped and never retried.
3. Do scheduled payments count in `top_spenders`? The reported rule counts only transfers, so I keep a flag for the other reading.
4. After a merge, what does `get_balance` return for the deleted id at an earlier time? I assume that its old balance is still visible.
5. Can timestamps repeat, and can they go backward? I assume that they can repeat and never go backward.

**Brute force:** Keep all open payments in a list and scan it on every call to find the next due one. Save a full copy of all balances after every change, and scan the copies to answer `get_balance`. Let $A$ be the number of accounts, $P$ the number of open payments and $E$ the number of balance changes. Each executed payment costs $O(P + A)$, a balance change costs $O(A)$, a past balance costs $O(E)$, and the copies use $O(A \cdot E)$ space. The test file uses this version as its reference.

**Optimal approach:** The bank only has to be correct at the moment when somebody looks at it. So no timer is needed. Every public method first runs all payments that are due by its own timestamp, and then it does its own work.

1. **Due payments:** A min-heap holds `(due time, creation number, payment id)`. The number breaks ties, and it must be an integer. As strings, `"payment10"` sorts before `"payment9"`.
2. **Open payments:** A dictionary maps each open payment id to its owner and amount. Cancelling deletes the dictionary entry only. The heap entry stays behind, and the sweep skips it when it reaches the top.
3. **History:** Each account id has an append-only log of `(time, balance)`. The sweep runs older events before the current call, so each log stays sorted by time. `get_balance` then uses binary search for the last entry at or before `time_at`.
4. **Late work, correct time:** A payment due at 5 may be processed by a call at 100. The log entry must say 5. Otherwise a question about time 5 gets the wrong answer.
5. **Merge:** Add the balance and the outgoing total, change the owner of each open payment, and append a `None` entry to the log of the deleted id. The `None` entry also makes a reused id work, because its new entries simply follow.

**Why it is optimal:** The heap cost cannot be beaten by a comparison-based method, up to a constant factor. Take one account with enough money and schedule $P$ payments of amount 1 with distinct due times. Then ask for the balance at each of these due times. Each answer tells how many payments were due by then, which is the rank of that due time. All ranks together give the sorted order, and sorting $P$ values needs $\Omega(P \log P)$ comparisons in the worst case. This solution handles that sequence of $2P$ scheduling and balance calls in $O(P \log P)$. The argument does not cover integer tricks such as bucketing by time. It also does not cover `top_spenders`, where a different trade-off exists (see follow-up 1).

**Complexity:** Let $H$ be the length of one account's log, and let $K$ be the number of open payments of `id2`. In `PendingTransferBank`, $K$ counts the open transfers that `id2` sends or is due to receive. A Python set can keep its larger table after many removals, so looping over it can cost more than $O(K)$.

| Operation | Time |
|---|---|
| Sweep | $O(\log P)$ for each payment that leaves the heap, and each payment leaves once |
| `create_account`, `deposit`, `transfer`, `cancel_payment` | $O(1)$ expected, plus the sweep |
| `schedule_payment` | $O(\log P)$, plus the sweep |
| `top_spenders` | $O(A)$ for $n = 1$, $O(A \log n)$ for $1 < n < A$, or $O(A \log A)$ for all accounts, plus the sweep |
| `merge_accounts` | $O(1 + K)$ expected if the event sets stay compact, plus the sweep |
| `get_balance` | $O(\log H)$, plus the sweep |

In this table, $P$ also counts cancelled payments that are still in the heap. The space is $O(A + P + E)$.

**Variants:** `PendingTransferBank` reuses the same structure.
- `transfer` takes the money from the source and puts a refund event in the heap at `timestamp + window`.
- `accept_transfer` removes the open transfer from the dictionary, pays the receiver and adds to the outgoing total. The refund event is then skipped later.
- The sweep refunds what is still open, and it logs the refund at the end of the window.
- A merge must rewrite both sides. The deleted account can be the source of one waiting transfer and the target of another.
- The two banks repeat some simple code on purpose, because an assessment asks for one class. In a real code base I would move the shared parts into one ledger class.

**Follow-ups:**
1. **Many ranking calls:** Keep the accounts in an ordered structure keyed by `(-outgoing, id)`, such as a balanced tree. An update then costs $O(\log A)$, and a ranking call costs $O(\log A + n)$. A Python heap does not support this directly, so for an assessment I would keep the simple version. Caching the sorted list is a cheap middle step. The cache must be cleared when a total changes and also when an account is created or removed.
2. **Many threads or servers:** On one machine, one lock around each public method is correct, because every method can change state in its sweep. That includes `get_balance`. To scale out, split accounts by id across partitions. A transfer between partitions then needs a two-phase commit, or a hold followed by a confirm step. The pending-transfer variant already has that second shape.
3. **Crash safety:** Append every valid command to a durable log before replying, including one that returns `False` or `None`, because it still moves the clock and runs due events. Rebuild the state by replaying the log. The class depends only on its inputs, so a replay gives the same state. Give each client request a unique id, so that a retry does not move money twice. Payments do not run twice, because replay rebuilds the same set of open payments.
4. **Out-of-order timestamps:** The sorted logs and the sweep both depend on time order. If the delay is limited, I would buffer calls and release them in time order. If it is not limited, a late call can change answers that were already given, so the product has to choose between rejecting it and booking a correction at the current time.
5. **Growing history:** Keep only the last entry for each timestamp, which does not change any answer that can still be asked. Then agree on a retention period, move older entries to cheaper storage, and keep one opening balance at the cut.
6. **Time plan:** The reported advice is to finish levels 1 to 3 in about 50 minutes and to keep 40 minutes for level 4. I would write the history log in level 1, because adding it later means editing every method that changes a balance. Another plan is 15 to 20 minutes per level with a buffer at the end. I would read all four levels first and submit after each one.

**Reported round notes:**

- The reported bar in the second quarter of 2026 was close to all tests passing. Several candidates were rejected with 35 of 44 tests.
- At least one candidate moved on without a complete level 4. A second report also says that a full level 3 and part of level 4 can pass, so the reports disagree. Plan for all tests.
- Candidates believe that a failed assessment starts a one-year wait for software engineers. This is not confirmed.
- For the shape-placing theme, the source suggests trying every position with a list of cell offsets per shape. For array reduction, it suggests plain simulation.
- For the other themes, practice code that appends every change to a log and can rebuild its state from that log.

**Pitfalls:**
- A method that skips the sweep returns stale data. `cancel_payment` and `top_spenders` are easy to forget.
- A `None` result still moves the clock and runs due payments. Run the sweep before the missing-account check.
- Logging the current time for a late payment breaks `get_balance`.
- `bisect_left` returns the state before the changes at `time_at`. The task needs `bisect_right` minus one.
- After a merge, a payment that still names the deleted id causes a crash. If the id was opened again, the payment charges the wrong account.
- Sorting the ranking with `reverse=True` on `(outgoing, id)` also reverses the ids. Use the negative total instead.
- A test such as `if not balance` treats a balance of 0 as missing. Compare with `None`.

**How to say it in the interview:** The assessment has no interviewer, so this talk track suits a later review or a live version of the problem.
1. "I will first settle the unclear rules. A payment due now runs before the current call, and a payment without enough money is dropped."
2. "I do not need timers. Each method first runs everything that is due by its timestamp, so the state is correct whenever somebody reads it."
3. "A heap ordered by due time and creation number gives me the next payment. A dictionary holds the open ones, so cancelling is one deletion."
4. "I log every balance change from level 1 on, with the time when it really happened. A past balance is then one binary search."
5. "A merge adds the totals, moves the open payments to the new owner, and marks the old id as deleted in its log."
6. "I test the edges: cancelling at the due time, two payments that compete for the same money, and an id that is opened again after a merge."
