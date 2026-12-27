# h024: Bank account with time-range history, solution

The source was only a short summary, so the rules here follow the Assumptions list in `question.md`.

**Clarifying questions:**

- Do timestamps arrive in order? This matters most, because it decides whether a plain append is enough.
- Can two transactions share a timestamp, and in which order do they then appear?
- What happens when a withdrawal is larger than the balance? Is the refused attempt part of the history?
- Are `start` and `end` both included? Does `balance(t)` include a transaction made exactly at `t`?
- Are amounts whole cents? I would avoid floats for money, because values such as 0.1 are not stored exactly.
- Which calls are most common, the writes or the time queries?

**Brute force:** Keep a list of transactions. `transaction_history` checks every record, and `balance(t)` adds up every record at or before `t`. Each query takes $O(n)$ time for $n$ transactions, and a write takes $O(1)$ when a running balance is kept. With $10^5$ transactions and $10^5$ queries, this is about $10^{10}$ steps.

**Optimal approach:** Transactions arrive in time order, so the list is already sorted and never needs a sort. That gives two savings:

1. **Find the range by binary search:** `bisect_left(times, start)` gives the first record at or after `start`. `bisect_right(times, end)` gives the position just after the last record at or before `end`. The answer is the slice between the two positions.
2. **Store the balance after each transaction:** `balances[i]` holds the balance after the first `i` transactions, and `balances[0]` is 0. Then `balance(t)` is `balances[bisect_right(times, t)]`. The number of records at or before `t` is the index itself, so a time before the first record gives index 0 and needs no special case.

The code keeps `times` as a separate list of integers. The `key` argument of `bisect` exists only from Python 3.10, and a plain list works in every version.

**Why it is optimal:** Consider algorithms that learn about time only by comparing the query time with stored times. Take $n$ deposits at different times. `balance(t)` then has $n + 1$ possible answers, because every deposit changes the balance. Each comparison has at most three outcomes (less, equal, greater), so $c$ comparisons separate at most $3^c$ answers. This means $c \ge \log_3(n + 1)$, so $O(\log n)$ is the best possible up to a constant factor in this model. A history answer with $k$ records needs at least $k$ steps to write out. Other models can do better on special data. For example, small integer times allow a direct lookup table.

**Complexity:** In this table, $n$ is the number of recorded transactions and $k$ is the number of records returned.

| Method | Base class | Late entries (variant 2) |
|---|---|---|
| `deposit`, `withdraw` | $O(1)$ amortized | $O(n)$ |
| `balance` | $O(\log n)$ | $O(\log n)$ |
| `transaction_history` | $O(\log n + k)$ | $O(\log n + k)$ |
| `totals` | $O(\log n)$ | $O(\log n)$ |

The space is $O(n)$ in both cases.

**Variants:**

1. **Totals over a range:** Keep a second running list, `deposited[i]`, with the money deposited by the first `i` transactions. The deposits in a range are a difference of two entries. The net change is a difference of two balances. The money withdrawn is the deposits minus the net change, so a third list is not needed.
2. **Late entries:** Find the position with `bisect_right`, which places a new record after others with the same time. Insert it there and add its change to every later balance. A withdrawal lowers the balance at its own position and at all later positions by the same amount. It is therefore safe exactly when the amount is at most the smallest of those balances. Checking only the current balance is a bug, and so is checking only the balance at the withdrawal time. The write is $O(n)$, and the time queries keep their speed.

**Follow-ups:**

1. **Fast late entries:** Use a balanced search tree ordered by time and arrival number. Each node stores the sum of the changes in its subtree and the smallest running sum inside it. Both values can be combined from the two children. An insert, a balance query and the withdrawal check then take $O(\log n)$ each. If all timestamps are known in advance, a segment tree with range add and range minimum does the same job. If late entries are rare and only slightly late, I would keep the simple list, because an insert near the end moves few records.
2. **SQL database:** Use one table with an account id, a timestamp, a sequence number, a signed amount and `balance_after`. Add an index on `(account_id, timestamp, sequence)`. A history query is a range read on that index. A balance query reads one row: filter on `timestamp <= t`, order by timestamp and sequence descending, and use `LIMIT 1`. The index gives the same search as `bisect`. When rows may arrive late, `balance_after` must be rewritten for later rows, so daily snapshots plus a short sum can be a better choice.
3. **Two threads:** Both threads can read a balance of 100, both can approve a withdrawal of 80, and the account ends at -60. The check and the write must be one atomic step. In one process, a lock per account around each method is enough. In a database, lock the account row with `SELECT ... FOR UPDATE`, or update it only if its version number is unchanged and retry on failure. I would also give each request an idempotency key, so a retry does not charge twice.
4. **History larger than memory:** Split the history into blocks by time, for example one per month. Keep recent blocks in memory and move old blocks to disk. For each block, keep its first timestamp and its opening balance in memory. A query first finds the block and then searches inside it. An old balance then needs one block read.
5. **Very large ranges:** Return pages. The caller sends a limit and a cursor made of the last timestamp and its sequence number. The next page starts just after that cursor. A timestamp alone is not a safe cursor, because equal timestamps can cross a page border. In Python, a generator over the index range also avoids the big copy, but it must define what happens when new records arrive during the read.
6. **Corrections:** Do not edit or delete the record. Add a new transaction that reverses it and refers to the original one. Past balances then still show what the bank believed at that time. If the business also needs the corrected past, store two times per record, the time when it took effect and the time when it was entered.

**Pitfalls:**

- `balance(t)` with `bisect_right(times, t) - 1` as the index gives -1 before the first record. Python then silently returns the latest balance. The leading 0 in `balances` avoids this.
- `bisect_left` for the end of the range drops records made exactly at `end`. `bisect_left` in `balance` drops records made exactly at `t`.
- With several records at one time, `balance(t)` must use the last one.
- A refused withdrawal must leave no trace in any of the lists. The lists must stay in step.
- Sorting on every query costs more than the scan that it replaces.
- `transaction_history` still costs $O(k)$. A range that covers everything is as slow as a scan, and no index changes that.

**How to say it in the interview:**

1. "I will first settle the rules: whether times arrive in order, whether both range ends count, and what an overdraft does."
2. "The simple version scans the list for each query, which is linear. I will use it as my test reference."
3. "Because times arrive in order, the list is already sorted. I can find both ends of a range with binary search."
4. "For past balances, I store the running balance after each transaction. One search gives the index, and the leading 0 covers times before the first transaction."
5. "I will now code it, and then test equal timestamps, the exact range ends, an empty account and an overdraft."
6. "If entries can arrive late, a withdrawal must be checked against the smallest later balance. I can show the list version first and then describe the tree version."
