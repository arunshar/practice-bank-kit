# h001: Solution

**Clarifying questions:**
1. If a payment is due at time 10 and I cancel it at time 10, which one happens first? I assume that the payment runs first.
2. What happens when a payment is due and the account has too little money? I assume that it fails and is never retried.
3. What order do equal totals and equal due times use? I assume account id for the ranking and creation order for the payments.
4. After a merge, what does the deleted id return, and can it be opened again? I assume that its old balances stay visible and that a new account with that id starts empty.
5. Does the merge carry over pending events or cancel them? The rotations differ on this, so I read the contract of the version in front of me.

**Brute force:** Keep all events in one list and scan it on every call to find the next due one. Save a full copy of all balances after every change, and scan the copies to answer `get_balance`. Let $A$ be the number of accounts, $P$ the number of payments ever scheduled and $E$ the number of balance changes. Each executed payment costs $O(P + A)$, a balance change costs $O(A)$, a past balance costs $O(E)$, and the copies use $O(A \cdot E)$ space. The test file uses this version as its reference. Reports say that slow code is accepted when it passes the tests, so it is also a fair fallback under time pressure.

**Optimal approach:** The bank only has to be correct at the moment when somebody looks at it, so no timer is needed. Every public method first runs `_settle(timestamp)`, which executes all events that are due by now. Then the method does its own work.

1. **Due payments:** A min-heap holds `(due time, creation number, payment id)`. The number breaks ties, and it must be an integer. As strings, `"payment10"` sorts before `"payment9"`.
2. **Payment records:** A dictionary maps each payment id to its account, amount and status. Cancelling only changes the status. The heap entry stays behind, and `_settle` skips it when it comes up.
3. **Balance log:** Each id has an append-only log of `(time, balance)`. Calls and events both arrive in time order, so the log is sorted, and binary search finds the last entry at or before `time_at`. A payment that runs late is logged at its due time.
4. **Merge:** A payment points to an account object and does not store the account id. A merge adds the two totals, removes `id2` from the open accounts, and sets `merged_into` on its object. No payment has to be touched. When a payment needs its owner, it follows the `merged_into` links and shortens them on the way, as in a union-find structure.
5. **Deleted and reused ids:** The merge writes a `None` entry into the log of `id2`. A new account with the old id is a new object, so old payments never lead to it.

**Why it is optimal:** The heap cost cannot be beaten by a comparison-based method, up to a constant factor. Take one account with enough money and schedule $P$ payments of amount 1 with distinct due times. Then ask for the balance at each of these due times. Each answer tells how many payments were due by then, which is the rank of that due time. All ranks together give the sorted order, and sorting $P$ values needs $\Omega(P \log P)$ comparisons in the worst case. This solution handles that sequence in $O(P \log P)$. The argument does not cover integer tricks such as bucketing by time. It also does not cover `top_spenders`, where a different trade-off exists (see follow-up 1).

**Complexity:** Let $H$ be the length of one id's log and $C$ the number of accounts ever created.

| Operation | Time |
|---|---|
| Settling | $O(\log P)$ and one owner lookup for each payment that leaves the heap, and each payment leaves once |
| Owner lookup | $O(\log C)$ amortized with path shortening alone, and one step when no merge happened |
| `create_account`, `deposit`, `transfer` | $O(1)$ expected, plus settling |
| `schedule_payment` | $O(\log P)$, plus settling |
| `cancel_payment`, `get_payment_status` | one owner lookup, plus settling |
| `top_spenders` | $O(A \log n)$ for $1 < n < A$, or $O(A \log A)$ for all accounts, plus settling |
| `merge_accounts` | $O(1)$ expected, plus settling |
| `get_balance` | $O(\log H)$, plus settling |

The space is $O(C + P + E)$.

**Variants:** All four classes share one private `_Ledger`, which holds the clock, the open accounts, the logs, the ranking and the merge. Each class adds only its own events.
- **Variant 1, `ActivityBank`:** `transfer` takes the money and puts a refund event in a queue. The window is fixed and the clock never goes back, so refunds become due in creation order. A plain first-in, first-out queue is enough, and each step is $O(1)$. `accept_transfer` marks the transfer as finished, so the later refund event does nothing. Both sides of a transfer are account objects, so a merge carries over both directions with no extra code. This includes a transfer between the two merged accounts.
- **Variant 2, `ScheduledWorkspaces`:** The caller picks the run time, so this version needs the heap. The merge must settle first and cancel second. Here a planned transfer counts as cancelled when either of its two account objects has `merged_into` set. This check gives the right result even when the retired id is opened again. `balance_history` reads the log from the position where the current account was opened, and it keeps the last balance of each instant. It costs time linear in the number of entries that it reads.
- **Variant 3, `CashbackWorkspaces`:** Every spend waits equally long, so the queue works again. A finished spend stays in the dictionary, because its status can still be asked after a merge. The cashback is `amount * 2 // 100`, which avoids floating point.

**Follow-ups:**
1. **Many ranking calls:** Keep the accounts in an ordered structure keyed by `(-total, id)`, such as a balanced tree. An update then costs $O(\log A)$, and a ranking call costs $O(\log A + n)$. Caching the sorted list until a total changes is a cheap middle step. For an assessment I would keep the simple version.
2. **Combined past after a merge:** I would record each merge as `(time, id2)` on `id1`. For a `time_at` before the merge, the answer is the balance of `id1` plus the balance of `id2` at that time. A merged account can itself have absorbed others, so I would walk that tree with a loop. This keeps both logs unchanged, and it costs one binary search for each account in the tree. I would first ask which meaning the contract wants, because statements that were already sent to `id1` would no longer match.
3. **Old ids:** There are three reasonable policies. The id can be unknown, it can be an alias of the surviving account, or it can be blocked for good. This solution treats it as unknown for new calls and keeps its past readable. An alias needs one more dictionary from id to account object, and `_current` already finds the survivor. In a real product I would block reuse, because an old id in a customer's records must not lead to a stranger's account.
4. **Many threads or servers:** On one machine, one lock around each public method is correct. The read methods need the lock too, because they also settle. To scale out, split accounts by id across partitions. A transfer between partitions then needs a two-phase commit, or a hold followed by a confirm step. Variant 1 already has that second shape.
5. **Crash safety:** Append every accepted command to a durable log before replying, and rebuild the state by replaying the log. The class depends only on its inputs, so a replay gives the same state and the same payment ids. Give each client request a unique id, so that a retry does not move money twice.
6. **Out-of-order timestamps:** The sorted logs and the settling step both depend on time order. If the delay is limited, I would buffer calls and release them in time order. If it is not limited, a late call can change answers that were already given. The product then has to choose between rejecting the call and booking a correction at the current time.
7. **Growing history:** Keep only the last entry for each timestamp, which does not change any answer that can still be asked. Then agree on a retention period, move older entries to cheaper storage, and keep one opening balance at the cut.
8. **Time plan:** The source advises one full timed run that reaches Level 4, because time is the main difficulty. I would spend about 15 minutes on Level 1 and include the balance log there. I would spend 10 minutes on Level 2, 25 on Level 3 and 30 on Level 4, which leaves 10 minutes as a buffer. One candidate who passed only Levels 1 and 2 did not expect to advance. The source also says that C++ costs noticeable time compared with Python, and that a faulty custom comparator can use up the time for Level 3. After each new level I would rerun the tests of all earlier levels.

**Pitfalls:**
- A method that skips settling returns old data. The ranking and the status query are easy to forget.
- A refused call must still settle first. Run `_settle` before the missing-account check.
- Keeping only current balances forces a rewrite at Level 4. Write the log in Level 1.
- Logging the current time for a late payment breaks `get_balance`. Log the due time.
- `bisect_left` returns the state before the changes at `time_at`. The task needs `bisect_right` minus one.
- A payment that stores the deleted id crashes after a merge. If the id was opened again, the payment charges the wrong account.
- In Variant 2, cancelling before settling loses a transfer that was due at the merge time. The source says that the tests check this order.
- In Variant 1, a refund must not count as activity, and a second acceptance must return `False`. The source calls Level 4 the hardest part of this version, because the merge must carry waiting transfers in both directions.
- Sorting the ranking with `reverse=True` on `(total, id)` also reverses the ids. Use the negative total instead.
- A test such as `if not balance` treats a balance of 0 as missing. Compare with `None`.
- A recursive owner lookup can pass Python's default recursion limit of 1000 after a long chain of merges. The code uses a loop, and a test runs a chain of 5,000 accounts.

**How to say it in the interview:** The assessment has no interviewer, so this talk track suits a later review or a live version of the problem.
1. "I will first settle the unclear rules. A payment due now runs before the current call, and a payment without enough money fails for good."
2. "I do not need timers. Each method first settles everything that is due by its timestamp, so the state is correct whenever somebody reads it."
3. "A heap ordered by due time and creation number gives me the next payment. If every event waits equally long, a plain queue does the same job."
4. "I log every balance change from Level 1 on, with the time when it really happened. A past balance is then one binary search."
5. "Payments point to account objects. A merge links the old object to the new one, and everything that was pending follows. When the contract says cancel, the same link tells me that the transfer is dead."
6. "I test the edges: cancelling at the due time, a merge at the due time, a transfer between the merged pair, and an id that is opened again."
