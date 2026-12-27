# m052: Solution

**Clarifying questions:**
1. How is 2% rounded when the amount is not a multiple of 50? I assume that each payment is rounded down to a whole unit.
2. If cashback is due at time 100 and I pay at time 100, does the cashback arrive first? I assume that it does.
3. Does cashback lower the spending total? I assume that it does not, and I keep an option for the other reading.
4. Is the timestamp in seconds or milliseconds? I assume seconds, and the delay is one constant.
5. After a merge, can the deleted id be opened again? I assume that it can, and that it starts empty.

**Brute force:** Keep all payments in one list. On every call, scan the whole list for cashback that is due and not yet paid. On a merge, scan the list again and rewrite the owner of each payment of `account2`. With $P$ payments, every call costs $O(P)$ before it does its own work. The test file uses this version as its reference.

**Optimal approach:** The balance only has to be right when somebody looks at it, so no timer is needed. Every public method first credits all cashback that is due by its own timestamp, and then it does its own work.

1. **Due cashback:** The source suggests a min-heap ordered by due time, and that works in $O(\log P)$ per payment. A simpler structure is enough here. The clock never goes back and every payment waits equally long, so payments become due in the order in which they were made. A first-in, first-out queue holds them, and the next due payment is at the front.
2. **Payment records:** A dictionary maps each payment id to its record. The record holds the account, the cashback, the due time and a flag that says whether the cashback arrived. Records stay after the cashback, because the status can still be asked.
3. **Merge:** Each payment points to an account object and does not store the account id. A merge adds the two totals, removes `account2` from the id dictionary, and sets `merged_into` on its object. Nobody touches the payments. When a payment needs its owner, it follows the `merged_into` links to the account that is open today. The walk shortens the links on the way, as in a union-find structure.
4. **Reused id:** A new account with an old id is a new object. Old payments do not lead to it, so it can never receive their cashback or see their status.

**Why it is optimal:** Each payment enters the queue once and leaves it once, so all cashback work over $P$ payments takes $O(P)$ queue steps. Any solution must read all $P$ payment calls, so this part cannot be improved by more than a constant factor. For the ranking, take $A$ accounts that each make one payment and then ask for `top_spenders` with $n = A$. The answer is the list of accounts in sorted order of spending. Sorting $A$ values with comparisons needs $\Omega(A \log A)$ comparisons in the worst case, and all the work here for that sequence is $O(A \log A)$. This argument covers comparison-based methods and a full ranking only. For small $n$ with many ranking calls, a different trade-off is better (see follow-up 4).

**Complexity:** Let $A$ be the number of open accounts, $C$ the number of accounts ever created, and $P$ the number of payments ever made.

| Operation | Time |
|---|---|
| Crediting due cashback | one queue step and one owner lookup for each payment, once in its life |
| Owner lookup | $O(\log C)$ amortized with path shortening alone, and one step when no merge happened |
| `create_account`, `deposit`, `pay` | $O(1)$ expected, plus the due cashback |
| `get_payment_status` | one owner lookup, plus the due cashback |
| `merge_accounts` | $O(1)$ expected, plus the due cashback |
| `top_spenders` | $O(A)$ for $n = 1$, $O(A \log n)$ for $1 < n < A$, or $O(A \log A)$ for all accounts, plus the due cashback |

The space is $O(C + P)$. A deleted account object is kept only while a payment or another deleted account still points to it.

**Variants:**
- **Net ranking:** With `cashback_reduces_spending=True`, the step that credits a cashback also subtracts it from the spending total. The ranking then depends on time, so `top_spenders` must credit due cashback before it reads the totals. A merge needs no extra code, because it adds totals that are already net.
- **Other rates and waits:** The percent and the delay are constructor options. The queue stays correct for any fixed delay.
- **Another meaning of refunded:** The phrase can also describe a payment that was fully refunded and still counts as spending. The gross total covers that reading too, because nothing is ever subtracted from it.

**Follow-ups:**
1. **A separate wait for each payment:** Payments no longer become due in the order of creation, so the queue gives wrong answers. I would use a min-heap with entries `(due time, creation number, payment)`. The creation number is an integer that breaks ties, so Python never compares two payment records. Each payment then costs $O(\log P)$.
2. **Refunds:** I would add a refunded state to the payment record and return the amount to the current owner. If the cashback is still pending, the queue step skips the refunded payment. If the cashback was already paid, the refund is the amount minus that cashback. The product owner must decide whether the refund lowers the spending total, and the reported wording suggests that it does not.
3. **Past balances:** Each account gets a log of `(time, balance)` in time order, and binary search finds the last entry at or before `time_at`. The entry for a cashback must carry its due time, because the call that credits it can come much later. The m004 entry in this bank has this method.
4. **Many ranking calls:** Keep the accounts in an ordered tree keyed by `(-spent, id)`. A payment then costs $O(\log A)$, and a ranking call costs $O(\log A + n)$. A cheap middle step is to cache the full sorted list until a total changes, an account opens, or a merge happens.
5. **Fair rounding:** Store money in the smallest unit, such as cents, and never in floating point. To lose nothing, keep the remainder of `amount * percent` modulo 100 for each account and add it to the next cashback. The rule must be fixed with the product owner, because many tiny payments give a different sum under each rule.
6. **A million due cashbacks at once:** The total work is the same, but that one call is slow. If the delay matters, a background job can credit cashback every second in small batches. Each method must still credit the rest before it answers, so the job changes only the speed and never the result.
7. **Threads and crashes:** One lock around every public method is correct on one machine. The status and ranking methods need the lock too, because they also credit cashback. For crashes, append each accepted command to a durable log before the reply, and replay the log at the start. The class depends only on its inputs, so the replay gives the same payment ids and balances.

**Pitfalls:**
- A read method that skips the cashback step returns old data. `get_payment_status` and `top_spenders` are easy to forget.
- A refused call must still credit due cashback. In particular, `pay` must credit before it checks the balance.
- `int(amount * 0.02)` uses floating point and is wrong for very large amounts, such as $10^{20} + 50$. The integer form `amount * 2 // 100` is exact.
- Storing only the account id in a payment breaks after a merge. If the id is opened again, the wrong customer gets the money.
- Moving only the pending payments in a merge loses the history. A payment whose cashback already arrived must also be found under `account1`.
- A payment number taken before the balance check leaves gaps in the ids.
- Sorting with `reverse=True` on `(spent, id)` also reverses the ids. Use the negative total instead.
- A recursive owner lookup can pass Python's default recursion limit of 1000 after a long chain of merges. The code uses a loop, and a test runs a chain of 5,000 accounts.

**How to say it in the interview:** The assessment has no interviewer, so this talk track suits a later review or a live version of the problem.
1. "I will first fix the unclear rules. Cashback is rounded down, and cashback that is due now arrives before the current call."
2. "I do not need timers. Each method first credits everything that is due by its timestamp, so the state is correct whenever somebody reads it."
3. "Every payment waits 24 hours and time never goes back, so a plain queue gives me the next due payment. If the waits could differ, I would switch to a heap."
4. "A payment points to an account object. A merge then only links the old object to the new one, and pending cashback and old payments follow."
5. "The ranking takes the top n by negative total and then id. I sort on request, because the task does not say that ranking calls are frequent."
6. "I test the edges: one second before the due time, a cashback of 0, a merge at the due time, and an id that is opened again after a merge."
