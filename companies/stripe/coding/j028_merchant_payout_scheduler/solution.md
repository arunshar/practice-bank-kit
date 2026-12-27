# j028: Merchant payout scheduler, solution

**Clarifying questions:**

1. Does a transaction on a payout day join that payout or the next one? I assume that it joins the same day.
2. When is the first payout in Part 1? I assume day `payout_interval`, so day 0 has no payout.
3. Does the hold count calendar days or business days? I assume calendar days.
4. Do Part 1 totals combine all merchants? I assume that they do.
5. Can amounts be negative, and are they in cents? I assume integer cents, and refunds are negative.
6. In what order should the output come? I assume merchant first and then day.
7. What happens to a transaction whose merchant has no schedule? I raise an error, because silently dropping money is worse.

**Brute force:** For each transaction, start at the first payout day and add the interval until the day is on or after the eligible day. Then add the amount to that day's total. One transaction needs up to $D / I$ steps, where $D$ is the largest eligible day and $I$ is the smallest interval. The total time is $O(n \cdot D / I + g \log g)$ for $n$ transactions and $g$ distinct payouts. With days near $10^{12}$ and an interval of 1, this does not finish.

**Optimal approach:** The payout day follows directly from arithmetic, so no walking is needed.

Let $e$ be the day the transaction becomes eligible, which is its day plus `hold_days`. Let $f$ be the first payout day and $I$ the interval. If $e \le f$, the answer is $f$. Otherwise the transaction must wait for

$$k = \left\lceil \frac{e - f}{I} \right\rceil$$

intervals after $f$, and the payout day is $f + kI$.

The key insight is that all three parts are the same calculation with different settings. Part 1 sets both $f$ and $I$ to `payout_interval` for everyone. Part 2 looks up $f$ and $I$ for the merchant. Part 3 moves $e$ later by the hold. After that, a dictionary keyed on `(merchant, payout_day)` adds up the amounts, and one sort gives the output order.

**Why it is optimal:** Each amount can change a total, so any correct method must read all $n$ transactions, and that takes $\Omega(n)$ time. The output is also sorted. With an interval of 1 and distinct days, Part 1 returns the days in sorted order, so a method that only compares days needs $\Omega(g \log g)$ comparisons. The solution matches both bounds. Days are integers, so a radix sort could avoid the comparison bound, but it is not worth the extra code here.

**Complexity:** The time is $O(n + s + g \log g)$, where $s$ is the number of schedules and $g \le n$ is the number of distinct payouts. This counts a dictionary operation as expected $O(1)$ and treats merchant names as short strings. The extra space is $O(s + g)$.

**Variants:**

- **Variant A, payout day excluded:** "Strictly after day $e$" means the same as "on or after day $e + 1$" for integer days. The code adds 1 to the eligible day and keeps the rest.
- **Variant B, balances on a day:** Each transaction is in one state. It is held when $e$ is after the given day. It is pending when $e$ has come but its payout day has not. It is paid otherwise. One pass costs $O(n + s)$ time.
- **Variant C, minimum payout:** Take the sorted payouts of Part 2 and keep a running balance for each merchant. Pay and reset the balance when it reaches the minimum. A balance below the minimum can only change when a new transaction joins, so payout days without transactions can be skipped. The cost stays $O(n + s + g \log g)$.

**Follow-ups:**

1. **Weekends and holidays:** Keep the timetable day as the grouping key, and store a separate settlement day. The settlement day is the next business day on or after the timetable day, from a holiday calendar for the merchant's country. For a list of sorted business days, `bisect_left` finds it in $O(\log b)$ time for $b$ listed days. I would ask whether two timetable days that move to the same Monday become one transfer.
2. **Interval changes:** Give each schedule version a start day and store the versions in order. The simplest rule assigns a transaction to the version that is active on its eligible day. Its payout can then fall after that version ends, so I would move such a transaction to the first payout of the next version. I would confirm this rule with the interviewer, because it decides when people get paid.
3. **Stream and daily job:** Compute the payout day when the transaction arrives, and store it on the row with an index on `(payout_day, merchant)`. The daily job reads the rows of today only. A late transaction whose payout has already closed goes to the next open payout, and the row records both days.
4. **Crash and retry:** Create one payout record per `(merchant, payout_day)` with a unique constraint, and link its transactions to it in the same database commit. Send the transfer with an idempotency key built from that payout id. A second run finds the existing record, and the transfer service returns the first result for the same key.
5. **Late refunds:** Record the refund as a new negative transaction and never edit the paid one. It lowers the next payout. If the balance goes below zero, carry it forward as in Variant C, and decide with the product team when to debit the merchant's bank account.
6. **Currencies and time zones:** Add the currency to the grouping key, because amounts in two currencies cannot be summed. Convert each timestamp to a day in the merchant's time zone before any other step. The arithmetic on day numbers then stays the same, and clock changes cannot shift a payout.

**Pitfalls:**

- The bare formula $\lceil e / I \rceil \cdot I$ puts a day 0 transaction into a payout on day 0, which does not exist in Part 1. The check $e \le f$ prevents that.
- Without the same check, an early transaction in Part 2 gets a payout day before `first_payout`.
- `math.ceil(a / b)` uses floating point and gives wrong days for large inputs. Integer ceiling division `-(-a // b)` is exact.
- The hold moves the eligible day, not the payout day. Adding the hold to the payout day gives a day that may not be on the timetable.
- Floats for money lead to rounding errors, so the code accepts integer cents only.
- A misspelled key such as `hold_day` would silently mean no hold, so the code rejects unknown keys.

**How to say it in the interview:**

1. "I will first confirm the boundary. A transaction on a payout day joins that payout, and Part 1 has its first payout on day `payout_interval`."
2. "I need one helper that returns the first payout day on or after a given day. I could walk the timetable, but ceiling division gives it in constant time."
3. "Part 1 groups by the payout day in a dictionary and sorts the result. I will run the small example now, including day 0 and a day on the boundary."
4. "Part 2 changes the key to merchant and payout day and looks up the schedule. The helper does not change."
5. "Part 3 adds the hold to the transaction day before it calls the helper. I will test a hold that ends exactly on a payout day."
6. "The cost is linear in the transactions plus the sort of the payouts. In production I would next add a unique payout record and an idempotency key, so a retry cannot pay twice."

**About the source:** Only a short summary was available, so there was no source example to check. If the real question excludes the payout day, use Variant A.
