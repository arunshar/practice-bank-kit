# n011: Solution

**Clarifying questions:**
1. Can a transfer still be accepted at the exact expiry moment? I assume that it cannot, and that due events run before the call.
2. Does a deposit take back every pending transfer, or only those whose time is over? I assume the second reading and keep an option for the first.
3. What does the kept account answer for a time before the merge? I assume the sum of both balances.
4. What happens to a pending transfer between the two merged accounts? I assume that it stays pending.
5. Can a deleted id be created again? The source says yes, and the new account starts empty.

An online assessment has no interviewer. There you answer these questions from the statement and the visible tests, before you write code.

**Brute force:** Keep one global list of entries, each with an owner, a time and an amount. Every balance is a sum over the entries of one owner. Every call scans all transfers or payments for due ones, and a merge rewrites the owner on every row. With $E$ entries, $T$ transfers or payments and $A$ open accounts, a call costs $O(E + T)$, and the ranking costs $O(E + T + A \log A)$. The tests use this version as the reference.

**Optimal approach:** Three ideas cover both rotations.

1. **Settle first:** A balance only has to be right when somebody looks at it, so no timer is needed. Every public method first carries out all events that are due by its timestamp, and then does its own work. The wait is the same for every transfer (or payment) and the clock only moves forward. So events become due in the order in which they were created, and a first-in, first-out queue holds them. An accepted transfer stays in the queue, and it is skipped when its time comes.
2. **Point to account objects, not ids:** An id is only a name, and a merge followed by a new `create_account` gives the same name to a different account. The source suggests the key `(account_id, generation)`. A Python object for each account does the same job, because each creation makes a new object. A merge removes the old id from the dictionary and sets `merged_into` on the old object. Transfers and payments are not touched. When one of them needs its account, it follows the links to the account that is open today, and it shortens the links on the way as in a union-find structure.
3. **Keep the history with the account:** The histories are sorted by time, so a merge combines two sorted lists.

**Rotation A:** Each account stores its available balance, its held total and a ledger. One helper changes the available balance and writes the ledger entry together, so the ledger always sums to the balance. A transfer has three states. It starts as PENDING and ends as ACCEPTED or EXPIRED. The hold takes money from the available balance once. Accepting pays only the target, and expiring pays only the source. Both steps reduce the held total through the same helper, so no transfer can end twice.

**Rotation B:** Each account stores the times at which its balance changed and the balance after each change. `get_balance` finds the last change at or before `time_at` with a binary search. A cashback is logged at its due time, even when a much later call credits it. The merge walks through both lists together and adds the two balances at every change. No entry is needed for the merge itself, because the sum does not jump at that moment.

**Why it is optimal:** Each transfer or payment enters the queue once and leaves it once, so all settling work takes a number of queue steps linear in the number of calls. Any solution must read all calls, so this part cannot improve by more than a constant factor. For the ranking, let $A$ accounts each make one payment and ask for all of them. The output is the sorted order of the totals, and sorting by comparisons needs $\Omega(A \log A)$ comparisons in the worst case. The code meets that bound for a full ranking. I do not claim that the merge is optimal. A merge that copies only the shorter history can do less work, at the price of a slower or more complex `get_balance`.

**Complexity:** Let $A$ be the number of open accounts, $C$ the number of accounts ever created, $H$ the history length of the accounts in the call, and $T$ the number of transfers or payments ever made.

| Operation | Time, plus the due events |
|---|---|
| One due event | one queue step and one account lookup, once in its life |
| Account lookup through merges | $O(\log C)$ amortized, and one step when no merge happened |
| `create_account`, `deposit`, `withdraw`, both transfers, `pay` | $O(1)$ expected |
| `deposit` with `deposit_reclaims` | $O(k \log k)$ for $k$ pending transfers of the account, and each one ends |
| `transfer_accept` | two account lookups |
| `get_payment_status` | one account lookup |
| `top_spenders` | $O(A \log n)$ for $1 < n < A$, and $O(A \log A)$ for all accounts |
| `get_balance` | $O(\log H)$ |
| `get_history` | $O(H)$ |
| Merge | $O(H)$ for both histories together |

The space is $O(C + T + E)$, where $E$ is the number of history entries. A long chain of merges that carries one large history along costs $O(H)$ each time.

**Variants:**
- **A deposit takes back live transfers:** With `deposit_reclaims=True`, a deposit ends all pending transfers that the account sent, in the order of their creation. Each account keeps a dictionary of its own pending transfers for this, and a merge joins the two dictionaries. The queue later skips these transfers, so the money comes back once.
- **Inclusive deadline:** Some versions may allow an accept at exactly `s + hold_time`. Timestamps are integers, so passing `hold_time + 1` gives this rule without other changes. The release is then dated one millisecond later.
- **Other reading of past balances:** A different version keeps the past of account 1 as its own past only, and the deleted id still answers for times before the merge. For that rule, append the new total to account 1 at the merge time, and keep the old list under the pair of id and generation with its end time.
- **Settling the transfer between merged accounts at once:** Some tests may expect a pending transfer between the two accounts to end during the merge. The available balance would then rise at the merge. One loop over the pending transfers of both accounts adds this rule.

**Follow-ups:**
1. **A separate expiry for each transfer:** Transfers no longer expire in the order of creation, so the queue gives wrong answers. I would use a min-heap with entries `(expiry time, number, transfer)`. The number breaks ties, so Python never compares two transfer records. Each transfer then costs $O(\log T)$.
2. **Many ranking calls:** I would keep the accounts in an ordered tree with the key `(-spent, id)`. A payment then costs $O(\log A)$, and a ranking call costs $O(\log A + n)$. A simple middle step is to cache the sorted list until a total changes, an account opens, or a merge happens.
3. **Limiting the history:** The product must state how far back a query may go. Older entries can then be replaced by one opening balance at the cutoff time, and a query before the cutoff returns a clear error. The full log can move to cheap storage for audits.
4. **Undoing a merge:** The code cannot do this, because it joins the histories. I would keep both ledgers unchanged, tag each new entry with the account that caused it, and store the merge as an entry of its own. Changes after the merge belong to the joined account, so the product must decide how to split them.
5. **Threads and crashes:** One lock around every public method is correct on one machine. The read methods need the lock too, because they also settle due events. Against crashes, I would append each accepted command to a durable log before the reply and replay the log at the start. The class depends only on its inputs, so the replay gives the same ids and balances.
6. **Splitting the time:** I would spend about 5 minutes on reading, 10 on level 1, 10 on level 2, 25 on level 3 and 30 on level 4. That leaves 10 minutes for tests. Level 4 is easier when accounts are objects from level 1 on.

**Pitfalls:**
- A plain map from id to history fails after merge and recreate. The source calls this the most failed case in both rotations.
- The merge arguments have opposite orders. `merge_account(from, into)` deletes the first account, and `merge_accounts(id_1, id_2)` deletes the second.
- A deposit that answers before it settles expired transfers returns a balance that is too low. The source reports that timeout followed by a deposit fails often.
- An accepted transfer is still in the queue. Without the status check, its expiry would return money that was already paid out.
- Logging a late cashback at the time of the call, and not at its due time, breaks `get_balance`.
- `int(amount * 0.02)` uses floating point and is wrong for very large amounts, such as $10^{20} + 50$. The integer form `amount * 2 // 100` is exact.
- The harness may compare the ranking as text. The source then expects `id(total)` entries with a comma and one space between them, and no space inside the parentheses.
- Sorting with `reverse=True` on `(spent, id)` also reverses the ids. Use the negative total.
- Moving only the pending payments in a merge loses the finished ones. Account 1 must also see payments whose cashback already arrived.
- A recursive walk over merge links can pass Python's default recursion limit of 1000. The code uses a loop, and the tests run chains of 3,000 and 1,500 accounts.

**How to say it in the interview:** This talk track suits a live version or a later review.
1. "I will first check which version I have, and then fix the unclear rules: the exact deadline, the deposit rule and the past balance after a merge."
2. "I do not need timers. Every method first settles what is due by its timestamp, so each answer uses current state."
3. "All waits are equal and time only moves forward, so a plain queue gives me the next due event. With different waits I would use a heap."
4. "A transfer or payment points to an account object and not to an id. A merge links the old object to the new one, and a recreated id is a new object."
5. "Each account keeps its history in time order. A merge combines two sorted lists, and a past balance is a binary search."
6. "I test the edges: one step before the deadline, the deadline itself, a deposit after a timeout, and an id that is created again after a merge."
