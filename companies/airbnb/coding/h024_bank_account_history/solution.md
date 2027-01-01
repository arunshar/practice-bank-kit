# h024: Bank account with time-range history, solution

**Clarifying questions:**

- What happens when a withdrawal is larger than the balance? The source calls this the most common question. I would offer two rules and propose the first: raise an error and change nothing, or pay out what is there.
- Do timestamps arrive in order? This decides whether a plain append is enough.
- Can two entries share a timestamp, and in which order do they then appear?
- Are `start` and `end` both included? Does `balance(t)` include an entry made exactly at `t`?
- Are amounts whole cents? I would avoid floats for money, because values such as 0.1 are not stored exactly.

**Brute force:** Keep a list of signed entries. `transaction_history` checks every entry, and `balance(t)` adds up every entry at or before `t`. Each query takes $O(n)$ time for $n$ entries, and a write takes $O(1)$ when a running balance is kept. With $10^5$ entries and $10^5$ queries, this is about $10^{10}$ steps.

**Optimal approach:** Entries arrive in time order, so the list is already sorted and never needs a sort. That gives two savings:

1. **Find the range by binary search:** `bisect_left(times, start)` gives the first entry at or after `start`. `bisect_right(times, end)` gives the position just after the last entry at or before `end`. The answer is the slice between the two positions.
2. **Store the balance after each entry:** `balances[i]` holds the balance after the first `i` entries, and `balances[0]` is 0. Then `balance(t)` is `balances[bisect_right(times, t)]`. The number of entries at or before `t` is the index itself, so a time before the first entry gives index 0 and needs no special case.

The code keeps `times` as a separate list of integers. The `key` argument of `bisect` exists only from Python 3.10, and a plain list works in every version.

**The overdraft choice:** An error is hard to ignore, and the caller cannot mistake a refusal for a payout. Short fill suits a case where a partial payment is useful, and then the method must return the amount that it paid. A third choice is to return `False`. It is easy to write, but a caller that forgets to check it hands out money that is not there. Both rules in the code share one small method, `_payable`, so a change of policy touches one place.

**Why it is optimal:** Consider algorithms that learn about time only by comparing the query time with stored times. Take $n$ deposits at different times. `balance(t)` then has $n + 1$ possible answers, because every deposit changes the balance. Each comparison has at most three outcomes (less, equal, greater), so $c$ comparisons separate at most $3^c$ answers. This means $c \ge \log_3(n + 1)$, so $O(\log n)$ is the best possible up to a constant factor in this model. A history answer with $k$ entries needs at least $k$ steps to write out. Other models can do better on special data. For example, small integer times allow a direct lookup table.

**Complexity:** In this table, $n$ is the number of recorded entries and $k$ is the number of entries returned. One step is one comparison or one addition of two amounts. The times in the last column are expected, over the random priorities of the tree.

| Method | Base class | Late entries, lists | Late entries, tree |
|---|---|---|---|
| `deposit`, `withdraw` | $O(1)$ amortized | $O(n)$ | $O(\log n)$ |
| `balance` | $O(\log n)$ | $O(\log n)$ | $O(\log n)$ |
| `transaction_history` | $O(\log n + k)$ | $O(\log n + k)$ | $O(\log n + k)$ |
| `totals` | $O(\log n)$ | $O(\log n)$ | $O(\log n)$ |

The space is $O(n)$ in all three cases. A transfer makes one withdrawal and one deposit, so it takes $O(1)$ amortized time beyond the lookup of the two ids.

**Variants:**

1. **Late entries (reported):**
   - **List version:** Find the position with `bisect_right`, which places a new entry after others with the same time. Insert it there and add its change to every later balance. A withdrawal lowers the balance at its own position and at all later positions by the same amount. It is therefore safe exactly when the amount is at most the smallest of those balances. Checking only the latest balance is a bug, and so is checking only the balance at the withdrawal time.
   - **Why a sorted list alone is not enough:** A structure such as `SortedList` finds the position and inserts quickly. The stored running balances after that position are still all wrong by the same amount, and repairing them one by one is $O(n)$ again. The sums must live in the structure itself.
   - **Tree version:** Keep the entries in a search tree ordered by time and then by arrival. Each node stores three values for its subtree: the sum of the amounts, the money deposited, and the smallest running sum after any of its entries. All three combine from the two children in constant time. For the smallest running sum, the candidates are the value of the left child, the sum up to this node, and that sum plus the value of the right child.
   - **Operations on the tree:** `balance(t)` walks down once and adds the sums of the parts that lie at or before `t`. A write cuts the tree at the timestamp, joins the new entry to the end of the first part, and joins the second part back. A withdrawal reads the available money between the cut and the join. It is the smaller of the first part's sum, and that sum plus the smallest running sum of the second part.
   - **Which tree:** The code uses a treap, which is a search tree that keeps its depth near $\log n$ with random priorities. It needs only a split and a join, so it is short. The recursion depth is the tree depth, which stays small with overwhelming probability. If all timestamps are known in advance, a segment tree over them with the same three sums also works, and its shape never changes.
   - **What to do in an interview:** Write the list version first, name its $O(n)$ write, and then describe the tree. If late entries are rare and only slightly late, I would keep the lists, because an insert near the end moves few entries.
2. **Transfers between accounts (reported):** The `Bank` owns a dictionary from account id to account. A transfer must post both entries or none. The code first runs every check that could stop the deposit: both ids, two different accounts, the arguments, and the time order of the receiver. The withdrawal comes next, because it is the last step that can fail. The deposit then has no reason to fail. The sum of all balances stays the same, and the random test checks this. Both entries should also carry a shared transfer id in production, so that an audit can match them.
3. **Totals over a range:** Keep a second running list, `deposited[i]`, with the money deposited by the first `i` entries. The deposits in a range are a difference of two entries. The net change is a difference of two balances. The money withdrawn is the deposits minus the net change, so a third list is not needed.

**Follow-ups:**

1. **SQL database:** Use one table with an account id, a timestamp, a sequence number, a signed amount and `balance_after`. Add an index on `(account_id, timestamp, sequence)`. A history query is a range read on that index. A balance query reads one row: filter on `timestamp <= t`, order by timestamp and sequence descending, and use `LIMIT 1`. The index gives the same search as `bisect`. When rows may arrive late, `balance_after` must be rewritten for later rows, so daily snapshots plus a short sum can be a better choice.
2. **Threads:** Both threads can read a balance of 100, both can approve a withdrawal of 80, and the account ends at -60. The check and the write must be one atomic step. In one process, a lock per account around each method is enough. A transfer takes two locks. Two opposite transfers can then wait for each other forever, so every transfer takes the locks in the same order, for example by account id. In a database, lock the account rows with `SELECT ... FOR UPDATE` in that order, or update a row only if its version number is unchanged and retry on failure. I would also give each request an idempotency key, so a retry does not charge twice.
3. **History larger than memory:** Split the history into blocks by time, for example one per month. Keep recent blocks in memory and move old blocks to disk. For each block, keep its first timestamp and its opening balance in memory. A query first finds the block and then searches inside it. An old balance then needs one block read.
4. **Very large ranges:** Return pages. The caller sends a limit and a cursor made of the last timestamp and its sequence number. The next page starts just after that cursor. A timestamp alone is not a safe cursor, because equal timestamps can cross a page border. In Python, a generator over the index range also avoids the big copy, but it must define what happens when new entries arrive during the read.
5. **Corrections:** Do not edit or delete the entry. Add a new entry that reverses it and refers to the original one. Past balances then still show what the bank believed at that time. If the business also needs the corrected past, store two times per entry, the time when it took effect and the time when it was entered.
6. **Accounts in different databases:** One local transaction cannot cover both. I would hold the money first. The source database records the withdrawal and an outgoing transfer message in one transaction. A worker delivers the message, and the target records the deposit once per transfer id. If the target rejects it, a reversing entry returns the money. Between the two steps the money sits in a transfer account, so the total still adds up. A two-phase commit is the other choice. It blocks when the coordinator fails at the wrong moment.

**Pitfalls:**

- `balance(t)` with `bisect_right(times, t) - 1` as the index gives -1 before the first entry. Python then silently returns the latest balance. The leading 0 in `balances` avoids this.
- `bisect_left` for the end of the range drops entries made exactly at `end`. `bisect_left` in `balance` drops entries made exactly at `t`.
- With several entries at one time, `balance(t)` must use the last one.
- A refused withdrawal must leave no trace in any of the lists. In the tree version, the two parts must be joined again before the error leaves the method.
- A transfer that withdraws first and then finds a bad target loses money.
- Sorting on every query costs more than the scan that it replaces.
- `transaction_history` still costs $O(k)$. A range that covers everything is as slow as a scan, and no index changes that.

**How to say it in the interview:**

1. "I will first settle the rules. If a withdrawal is too large, I raise an overdraft error and leave the balance unchanged. Is that right, or should I pay what is there?"
2. "Times arrive in order, and both range ends count. Entries at the same time keep their order."
3. "The simple version scans the list for each query, which is linear. I will use it as my test reference."
4. "Because times arrive in order, the list is already sorted. I can find both ends of a range with binary search."
5. "For past balances, I store the running balance after each entry. One search gives the index, and the leading 0 covers times before the first entry."
6. "I will now write four tests: a deposit, a withdrawal, a balance and a range query. Then I add equal timestamps, an empty account and an overdraft."
7. "If entries can arrive late, a withdrawal must be checked against the smallest later balance. I can show the list version first and then describe a tree that keeps the sums."
8. "For transfers, a bank object owns the accounts, checks everything first, and then posts both sides."

**Practice target:** The source suggests 15 minutes for the basic class with 4 tests: deposit, withdraw, balance and a range query. Add the binary search for `balance(t)` in a second pass.
