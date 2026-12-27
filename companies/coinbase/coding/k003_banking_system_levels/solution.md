# k003: Solution

**Clarifying questions:**
1. Does spending include scheduled payments that ran? I assume that it does, and that deposits do not count.
2. If a payment is due at time 10 and I cancel it in an operation at time 10, which one happens first? I assume that the payment runs first.
3. In which order do payments with the same time run? I assume the order of creation.
4. After a merge, are the old ids deleted, frozen or redirected? I delete them by default and support all three.
5. What happens to waiting payments of a merged user? I assume that they move to the merged user.
6. If A paid B and both are merged, does the record appear once or twice? I return it once.

**Brute force:** Sort all users on every ranking call. Scan every payment to find the next due one. At a merge, copy both histories and rewrite each payment that names an old user. Let $A$ be the number of users, $P$ the number of payments and $E$ the number of records. A ranking costs $O(A \log A)$, each executed payment costs $O(P)$, and a merge costs $O(P + E \log E)$. With $10^5$ operations of the wrong mix, this is billions of steps. The test file uses this version as its reference.

**Optimal approach:** The key insight is to refer to a user through an object and not through a name. A merge then changes a few links, and no payment or record has to be rewritten.

1. **Ranking:** I keep one sorted list of `(-spending, user id)`. A user's entry is removed and inserted again when the spending changes, and both positions come from binary search. The first `k` entries are the answer, with the tie rule already applied.
2. **Due payments:** A min-heap holds `(execute_at, creation number, payment id)`. The number is an integer, because the string `"payment10"` sorts before `"payment9"`. Canceling only changes the status, and the heap entry is skipped when it reaches the top.
3. **History:** All records go into one bank-wide log. Each user stores the positions of its records. A position is also the identity of a record, so it removes duplicates and gives the time order.
4. **Merge:** A new user object gets the summed balance and spending. It points to its two parts, and both parts point to it. The upward links form a union-find forest, so a waiting payment that still refers to an old part finds the live user. The downward links form a tree, and a history call collects the positions from the whole tree.
5. **Old ids:** Under "redirect", an old id follows the upward links. Under "freeze", its object still holds exactly the records up to the merge, because later records go to the new object.

**Why it is optimal:** Scheduling needs $\Omega(P \log P)$ comparisons in the worst case for any comparison-based method. To see this, schedule $P$ payments with distinct times and call `tick` once with the largest time. The bank must run them in time order, so the returned list sorts the $P$ times. The heap reaches this bound with $O(P \log P)$. A history call must output its $h$ records, so $\Omega(h)$ is needed there, and a ranking call must output $k$ pairs. The ranking call meets its bound. The history call does not, because it also sorts the positions and visits $m$ merged users. I do not claim that the ranking update is optimal. Its list insertion moves up to $A$ entries in memory, and a balanced tree avoids that (see follow-up 1).

**Complexity:** Let $h$ be the length of one returned history and $m$ the number of merges below that user.

| Operation | Time |
|---|---|
| `add_user` | $O(\log A)$ comparisons, plus one list insertion |
| `deposit`, `get_balance` | $O(1)$ expected |
| `transfer` or one executed payment | $O(\log A)$ comparisons, plus one list removal and one insertion |
| `get_ranking(k)` | $O(k)$ |
| `schedule_payment` | $O(\log P)$, plus the payment itself when it is already due |
| `cancel_payment` | $O(1)$ expected |
| `tick` | $O(\log P)$ for each payment that leaves the heap, and each one leaves once |
| `merge_users` | $O(\log A)$ comparisons, plus three list changes |
| `get_payment_history` | $O(h \log h + m)$ |

A list change moves up to $A$ entries, which is a fast block copy in CPython. Following the upward links costs $O(\log A)$ amortized with path shortening, and this applies to payments and to redirected ids. The space is $O(A + P + E)$, where $A$ also counts merged users.

**Variants:**
1. **Full ranking:** `get_ranking()` returns the whole sorted list in $O(A)$.
2. **Clock in the input:** `run_timed_operations` calls `tick` before each operation. The bank itself does not change, so I would keep `tick` even if the prompt never names it.
3. **Keep one old id:** The merge still creates a new object, and that object takes the kept name. The code only has to allow a taken id when it is one of the two arguments.
4. **Delete, freeze, redirect:** The three rules differ only in how a name is looked up. "Delete" forgets the name, "freeze" keeps it for history only, and "redirect" follows the links.

**Follow-ups:**
1. **Different call mix:** If rankings are rare, I would drop the sorted list and call `heapq.nsmallest(k, ...)`, which costs $O(A \log k)$ per call and makes transfers $O(1)$. If both are frequent and $A$ is very large, a balanced tree or a skip list gives $O(\log A)$ updates and $O(\log A + k)$ queries. A plain heap is a weak fit, because spending changes leave old entries behind and reading the top `k` pops them.
2. **Many threads or servers:** On one machine, one lock around each public method is correct. With locks per user, a transfer must take both locks in a fixed order, such as by id, to avoid deadlock. Across servers, I would split users by id and use a hold and confirm step for transfers between partitions. The global ranking then combines the top `k` of each partition.
3. **Crash safety:** Write each accepted operation to a durable log before replying, and rebuild the state by replaying the log. The class uses no random values and no wall clock, so a replay gives the same state. Client requests need a unique id, so that a retry does not move money twice.
4. **Undo a merge:** The two part objects still hold their old balances and records, so the state before the merge is available. Money that moved after the merge has no clear owner, so the product must decide how to split it. The upward links also need care, because path shortening may have skipped the merge that is undone. I would keep the original links if undo is required.
5. **Growing history:** Return a page of records with a cursor that holds the last log position. For large merged users, combine the sorted position lists of the parts lazily with a heap, so that a page does not read everything. Old records can move to cheaper storage after an agreed period, because balances and totals do not depend on them.
6. **Time plan:** Each level is reported to be worth 250 of 1000 points. I would read all four levels first, because Level 4 decides how users are stored. Then I would aim for about 10, 15, 25 and 30 minutes, with 10 minutes left for checks. I would submit after each level.

**Reported round notes:**
- The candidate described the task as not difficult but hard to finish in time. That candidate finished three of the four levels and still passed.
- The May 2026 guide reports a stricter bar, with a rejection at 850 of 1000 points. Plan for all four levels. The same guide says that many candidates do not finish Levels 3 and 4, and it recommends Python for speed.
- The report advises Java users to know the `PriorityQueue` syntax. In Java, a `TreeSet` ordered by spending and id fits the ranking with updates, and the `PriorityQueue` fits the scheduled payments.
- The source shows no solution, and its tags include heap, sorting and disjoint set union.

**Pitfalls:**
- Sorting `(spending, id)` with `reverse=True` also reverses the ids. Use the negative spending.
- The entry must leave the sorted list before the spending changes. After the change, the old entry can no longer be found.
- A late `tick` must log each payment with its own due time. The clock moves step by step inside the loop.
- The balance check belongs to the moment when the payment runs. An earlier payment in the same `tick` can change it.
- A payment that stores a name can charge the wrong person when a deleted id is opened again. A reference to the user object avoids this.
- A merge that joins two history lists shows a shared transfer twice.
- The two ids of a merge can stand for the same user under "redirect". Compare the live users and not the strings.
- Following merge links with recursion can pass Python's default limit of 1000 frames after a long chain. The code uses loops, and a test covers 5,000 merges in a row.

**How to say it in the interview:** The assessment has no interviewer, so this talk track suits a later review or a live version.
1. "I will first fix the open rules. A payment that is due runs before the current operation, and a merge deletes the old ids unless you want a redirect."
2. "Every movement of money goes through one helper. It checks the balance, updates the spending and writes one record, so transfers and payments cannot drift apart."
3. "The ranking is a sorted list keyed by negative spending and id. An update is two binary searches, and a query reads the first k entries."
4. "Scheduled payments sit in a heap ordered by time and creation number. Canceling marks the payment, and the heap skips it later."
5. "A merge creates a new user object and links the two old ones to it. Waiting payments follow the links, so nothing is rewritten."
6. "I test the edges: a cancel at the due time, two payments that compete for the same money, a payment between two merged users, and an old id that is opened again."
