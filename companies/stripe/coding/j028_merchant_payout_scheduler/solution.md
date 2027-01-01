# j028: Merchant payout scheduler, solution

**Clarifying questions:**

1. Does a transaction on a payout day join that payout or the next one? The task says the next one, and I repeat the rule aloud because it is the easiest place for an off-by-one error.
2. Is a payout exactly `hold_days` days after the transaction allowed? I assume that it is not, so that a hold of 0 gives the Part 2 rule.
3. What happens to a transaction before the merchant's first payout? I assume that it waits for `first_payout`.
4. How do I order two merchants that are paid on the same day? I assume by name.
5. In what order do the ids of one payout come? I assume the input order.
6. Can amounts be negative? I assume that refunds are negative integers in cents.
7. What happens to a transaction whose merchant is not listed? I raise an error, because silently dropping money is worse.

**Brute force:** For each transaction, start at the first payout day and add the interval until the day is late enough. Then add the amount and the id to that day. One transaction needs up to $D / I$ steps, where $D$ is the largest day plus hold and $I$ is the smallest interval. The total time is $O(s + n \cdot (1 + D / I) + g \log g)$ for $n$ transactions, $s$ merchants and $g$ distinct payouts. With days near $10^{12}$ and an interval of 1, this does not finish.

**Optimal approach:** The payout day follows directly from arithmetic, so no walking is needed.

Let $b$ be the last day on which the transaction is still blocked. In Parts 1 and 2 this is its own day, because a payout on that day is too early. Let $f$ be the first payout day and $I$ the interval. If $b < f$, the answer is $f$. Otherwise the payout day is

$$f + \left(\left\lfloor \frac{b - f}{I} \right\rfloor + 1\right) I.$$

The floor counts the whole intervals that are already over, and the added 1 moves strictly past day $b$.

The key insight is that all three parts are the same calculation with different settings. Part 1 sets both $f$ and $I$ to `payout_interval` for everyone. Part 2 looks up $f$ and $I$ for the merchant. Part 3 moves $b$ later by `hold_days`, which is one added term.

One dictionary holds the total in cents for each key, and a second one holds the list of ids. The key is the payout day in Part 1 and the pair of payout day and merchant name in Parts 2 and 3. With the day first, sorting the keys gives the required order, and the name breaks ties. Totals stay in integer cents until the last step, which formats them as dollars.

**Why it is optimal:** Every id appears in the output, so any correct method reads all $n$ transactions and takes $\Omega(n)$ time. The output is also sorted. With an interval of 1 and distinct days, Part 1 returns the days in sorted order, so a method that only compares days needs $\Omega(n \log n)$ comparisons in the worst case. The solution matches both bounds. Days are integers, so a radix sort could avoid the comparison bound, but it is not worth the extra code here.

**Complexity:** The time is $O(n + s + g \log g)$, where $g \le n$ is the number of distinct payouts. This counts a dictionary operation as expected $O(1)$ and treats ids and names as short strings. The space is $O(n + s)$, because every id is stored once in a payout and once in the set that finds repeated ids.

**Variants:**

- **Variant A, payout at the end of the hold counts:** The transaction of day $d$ with hold $h$ is blocked through day $\max(d, d + h - 1)$. The maximum keeps the same-day rule when the hold is 0. Nothing else changes.
- **Variant B, payout day included:** The transaction is blocked through day $d + h - 1$. For day 0 and hold 0 this is day $-1$, and the formula still works because $-1 < f$.
- **Variant C, balances on a day:** Each transaction is in one state. It is held when $d + h$ is after the given day. It is pending when the hold is over but the payout day has not come. It is paid otherwise. One pass costs $O(n + s)$ time.
- **Variant D, minimum payout:** Take the sorted payouts of Part 3 and keep a running balance and a list of waiting ids for each merchant. Pay and reset both when the balance reaches the minimum. A balance below the minimum can only change when a new transaction joins, so payout days without transactions can be skipped. Each id moves at most once from a group to the waiting list, so the cost stays $O(n + s + g \log g)$.

**Follow-ups:**

1. **Weekends and holidays:** Keep the timetable day as the grouping key, and store a separate settlement day. The settlement day is the next business day on or after the timetable day, from a holiday calendar for the merchant's country. For a list of sorted business days, `bisect_left` finds it in $O(\log b)$ time for $b$ listed days. I would ask whether two timetable days that move to the same Monday become one transfer.
2. **Interval changes:** Give each schedule version a start day and store the versions in order. The simplest rule assigns a transaction to the version that is active on the day its hold ends. Its payout can then fall after that version ends, so I would move such a transaction to the first payout of the next version. I would confirm this rule with the interviewer, because it decides when people get paid.
3. **Stream and daily job:** Compute the payout day when the transaction arrives, and store it on the row with an index on `(payout_day, merchant)`. The daily job reads the rows of today only. The strict rule helps here, because no transaction that happens during a payout day can join that day's payout. A late transaction whose payout has already closed goes to the next open payout, and the row records both days.
4. **Crash and retry:** Create one payout record per `(merchant, payout_day)` with a unique constraint, and link its transactions to it in the same database commit. Send the transfer with an idempotency key built from that payout id. A second run finds the existing record, and the transfer service returns the first result for the same key.
5. **Late refunds:** Record the refund as a new negative transaction and never edit the paid one. It lowers the next payout. If the balance goes below zero, carry it forward as in Variant D, and decide with the product team when to debit the merchant's bank account.
6. **Currencies and time zones:** Add the currency to the grouping key, because amounts in two currencies cannot be summed. The number of decimals also depends on the currency, so the formatter needs it too. Convert each timestamp to a day in the merchant's time zone before any other step. The arithmetic on day numbers then stays the same.

**Pitfalls:**

- Ceiling division, $\lceil d / I \rceil \cdot I$, puts a transaction of a payout day into that same payout. The rule needs the floor plus one.
- Without the check $b < f$, an early transaction in Part 2 can get a payout day before `first_payout`.
- The hold moves the blocked day, not the payout day. Adding the hold to the payout day gives a day that may not be on the timetable.
- Python floors toward minus infinity, but many languages round integer division toward zero. The check $b < f$ also avoids that difference.
- `amount / 100` uses floating point and loses cents for large totals. Format with `divmod` on the absolute value and add the sign separately, because `divmod(-5, 100)` is `(-1, 95)`.
- Sorting by merchant first is a natural mistake in Part 2, because merchant is often the first part of the key. The task sorts by day.
- A misspelled field such as `hold_day` would silently mean no hold, so the code rejects unknown merchant fields.

**How to say it in the interview:**

1. "I will first repeat the boundary. A transaction on a payout day goes to the next payout, so I need the first payout strictly after a day."
2. "I write that as one helper. I could walk the timetable, but floor division plus one gives it in constant time."
3. "Part 1 groups the cents and the ids by payout day and sorts the days. I keep integers until the end and format dollars once. I will test a transaction that falls on a payout day."
4. "Part 2 changes the key to payout day and merchant and looks up the schedule. The helper does not change, and the sort is by day."
5. "For Part 3, I want to confirm whether a payout exactly at the end of the hold counts. Then the hold is one shift of the day that I pass to the helper."
6. "The cost is linear in the transactions plus the sort of the payouts. In production I would next add a unique payout record and an idempotency key, so a retry cannot pay twice."

If time runs out before Part 3, say the one-line change aloud and name the boundary case that you would test. That shows that the helper was built for it.
