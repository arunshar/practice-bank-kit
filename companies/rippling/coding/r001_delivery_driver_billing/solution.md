# r001: Solution

**Clarifying questions:**

- How should I price a delivery that spans a rate change? I assume that the rate at the start covers all of it.
- Does a rate update change deliveries that are already recorded? I assume that it does not.
- Can the cutoff in `pay_up_to` repeat or move back? My design is safe in both cases.
- Can a delivery be recorded after a payment that already covered its end time? I assume that it stays unpaid until the next payment.
- When one driver stops at the instant another starts, do they overlap? I assume that they do not.
- What precision do rates have, and how should the final half cent round?

**Brute force:** Keep every delivery in one list with a paid flag. `get_total_cost` and `get_unpaid_amount` add up the list in $O(n)$ time. `pay_up_to` scans the whole list in $O(n)$ time. For the peak, take each delivery in the window as a candidate, and count the distinct drivers who are active at its start. With $k$ deliveries in the window this takes $O(n + k^2)$ time, because the scan for the window reads the whole list.

**Optimal approach:** Do the arithmetic once, when the delivery is recorded, and keep each answer ready.

1. **Money:** Store the rate in cents per hour and the charge as `cents * seconds`. This is always a whole number. One dollar equals $100 \cdot 3600 = 360000$ of these units, so the code divides only when it returns a value.
2. **Rates:** Keep a sorted list of effective times for each driver. A binary search at the start time finds the rate. The charge is stored, so a later update cannot change it.
3. **Totals:** Keep a running total, a running paid sum and a running amount owed for each driver. The unpaid amount is the total minus the paid sum.
4. **Payments:** Keep the unpaid deliveries in a min-heap ordered by end time. `pay_up_to` pops while the smallest end is at most the cutoff. A popped delivery never returns to the heap, so it cannot be paid twice.
5. **Peak:** Keep all deliveries sorted by end time. A delivery touches the window when `end > now - 86400` and `start <= now`. The 3-hour cap means that such a delivery ends no later than `now + 10800`, so two binary searches find a short slice. Merge the intervals of each driver into disjoint blocks. Then sweep over the block starts (+1) and ends (-1), and keep the largest running count.

The key insight for Part 3 is that merging comes first. After the merge, each driver adds at most 1 at any instant, so counting blocks is the same as counting drivers.

**Why it is optimal:**

- The two total queries take $O(1)$ time, and no method can do better than constant time.
- Each delivery enters the heap once and leaves it at most once. Any number of payment calls therefore costs $O(n \log n)$ in total, plus $O(1)$ for each call. A call that finds nothing to pay does constant work.
- A peak query that has no precomputed result must read all $k$ deliveries in the window, because an unread one could raise the peak. That gives a lower bound of $\Omega(k)$. The sorts add a factor of $\log k$. Times are whole seconds, so an array of 86401 counters can replace the sweep. The slice is already in end order, so each driver's blocks can be merged from the latest end backward without a sort. Together these steps take $O(k + 86400)$ time.
- The sweep is correct because the count rises only at a block start. The maximum is therefore reached at a start inside the window or at the old edge of the window, and the sweep checks both.

**Complexity:** Let $n$ be the number of deliveries, $r$ the rate changes of one driver, $p$ the deliveries paid in one call, and $k$ the deliveries that end after `now - 86400` and at most 3 hours after `now`. When `now` is the current time, every recorded delivery has already ended, so these are exactly the deliveries in the window.

| Method | Time | Note |
|---|---|---|
| `add_driver` | $O(1)$ | |
| `update_driver_rate` | $O(\log r)$ search and $O(r)$ worst-case shift | An update in time order goes to the end of the list. |
| `record_delivery` | $O(\log r + \log n)$ plus the list shift | The shift is $O(n)$ in the worst case. It is short when records arrive close to end order, as the prompt says. With `max_active_per_driver`, the check adds $O(q \log q)$ for the $q$ deliveries of that driver that end after the new start and at most 3 hours after the new end. |
| `get_total_cost`, `get_unpaid_amount`, `get_driver_unpaid_amount` | $O(1)$ | |
| `pay_up_to` | $O(p \log n)$ | Each delivery is paid once over the whole run. |
| `max_simultaneous_drivers_in_past_24_hours` | $O(\log n + k \log k)$ | The extra space is $O(k)$. |

The stored state takes $O(n)$ space plus the rate histories.

**Variants:**

- **Cutoffs in any order:** The heap needs no change. An earlier cutoff finds only unpaid deliveries with later ends, or late records that it should pay. A sorted array with a pointer is simpler and takes $O(1)$ per paid delivery when records arrive in end order. A late record can land behind the pointer, and then the pointer version misses it. The heap has no such problem.
- **Delivery ids and one final rounding:** `HistoricalRateBilling` adds a set of accepted ids. It keeps the total in whole units, and `get_total_cost` rounds a copy with `divmod`. At 15.15 per hour, the two deliveries cost 8181000 and 2727000 units. Their sum is 10908000 units, which is exactly 30.30. The rounded value is never stored, so reading the total between records changes nothing.
- **Peak windows:** The same sweep records where the count equals the best value. All changes at one instant are added together first. A handover therefore keeps one window whole.
- **Split pricing:** Walk through the rate changes between start and end, and charge each piece at its own rate. This adds one step for each change inside the delivery.

**Follow-ups:**

1. **Owed to one driver:** Keep one running sum per driver. Add to it in `record_delivery` and subtract from it in `pay_up_to`. The query takes $O(1)$ time, and the sums over all drivers add up to the unpaid amount. That equality is a good consistency check.
2. **Exact peak windows:** `peak_driver_windows_in_past_24_hours` returns them from the same sweep, at the same cost.
3. **A cheap query every second:** At 50,000 drivers and 300 deliveries per week, the window holds about 2 million deliveries, so a full sweep per second is too slow.
   - The first step is to cache the answer for each second, so that many dashboard users share one computation.
   - The next step is to keep the count up to date as records arrive. Keep a ring of one counter per second, with a segment tree over it that supports adding to a range and reading the maximum of a range.
   - When a delivery arrives, find the seconds that the driver did not already cover, and add 1 on those ranges. The driver's merged blocks give these ranges. When a block falls out of the window, subtract it before its slots are used again.
   - With $W$ seconds in the ring, each range update and each query takes $O(\log W)$ time. A ring of 131072 slots covers 24 hours plus the 3-hour cap. This design is described here and is not in `solution.py`.
   - If an approximate answer is acceptable, one counter per minute is simpler.
4. **A limit on active deliveries:** Before accepting a delivery, take the same driver's deliveries that overlap it, cut them to its interval, and find their peak. Reject the new one when that peak plus 1 is above the limit. Counting the overlapping deliveries is too strict, because three of them may run one after another. `solution.py` does this check with the same sweep. The records describe finished work, so I would ask whether to reject, flag or pay them. A true limit belongs in the dispatch service, before the job starts.
5. **A failing test:** I first measure the gap and compare it with single charges. In the reported case, 101.00 minus 65.90 is 35.10, which is far too large for a rounding error. If 35.10 equals the charge of one delivery, the likely cause is a delivery that was billed when it should have been ignored. A repeated id and a delivery over 3 hours are the first two cases to check. A gap of one or two cents would point to early rounding. Next I shrink the input to the smallest failing case, log each accepted id with its charge, and compare the code with a brute force on random inputs. I then keep the failing case as a test.
6. **Production differences:**
   - A database would hold an append-only ledger, with a unique constraint on the delivery id. Payments would be ledger rows with their own ids.
   - Recording and paying would run in transactions, so that a retry has no second effect.
   - Rate changes would be stored with both the effective time and the time they were entered. A backdated correction would create an adjustment row, and a paid delivery would stay as it is.
   - I would add currencies, access control, audit logs, metrics and a daily reconciliation.
   - Old deliveries would move out of memory. This version keeps them all, although only the last day matters for the peak.
   - The peak query would run on a stream or on an analytics copy of the data.
7. **Float and money:** Binary floats cannot store most decimal amounts exactly, such as 0.1 or 15.15. The error grows over many additions and depends on their order. Rounding each delivery to cents is a second error, because it drops real fractions, as the 30.31 example shows. `Decimal` alone does not fix early rounding, and its default context also rounds to 28 digits. The correct approach has three rules. Store exact whole units, agree on one rounding rule, and round once at the point where money is shown or paid. In a language with 64-bit integers, cent-seconds still fit easily. Even 15 million 3-hour deliveries per week at 30 dollars per hour would take more than 18,000 weeks to overflow.

One point needs care when payments are real. Each driver receives whole cents, so the rounding happens per driver and per payment. The sum of rounded payments can then differ from the rounded total. I would record that difference in the ledger.

**Pitfalls:**

- Two overlapping deliveries of one driver count twice when the merge step is missing.
- `Decimal(15.15)` keeps the binary error of the float. `Decimal(str(15.15))` gives the value that the caller typed.
- `Decimal` also reads `"1_0"`, digits of other scripts and `"1e-999999999"`. The last one can stall an exact conversion to a fraction. The code checks the text and caps the rate first.
- The payment cutoff includes a delivery that ends exactly at the cutoff.
- Filtering by `start >= now - 86400` drops deliveries that began before the window and ended inside it.
- A payment must not remove a delivery from the data that Part 3 reads.
- Looking up the rate at payment time would reprice old deliveries after an update.
- Writing the rounded total back into the running total makes the result depend on how often it is read.
- `bool` is a subclass of `int` in Python, so `True` would act as driver 1 without a check.

**How to say it in the interview:**

1. "I will fix the rules first. The rate at the start prices the whole delivery, intervals are half-open, and money is stored as whole cent-seconds."
2. "Part 1 computes each charge once and keeps a running total, so reading the total is constant time. Let me code it and run your example."
3. "For Part 2 I add a min-heap by end time. Each delivery is popped once, so it cannot be paid twice, even when the cutoff moves back."
4. "For Part 3 I take the deliveries that touch the window, merge them per driver, and sweep over starts and ends. The merge makes sure that I count drivers."
5. "I will test overlap, a repeated cutoff, touching times and both edges of the window. Then I will compare with a brute force."
6. "In production I would use a ledger with unique delivery ids and transactions. For a dashboard that refreshes every second, I would update the counts as records arrive."

When the session allows AI, agree on the rules in step 1 before you prompt. Build one part at a time, and explain and test each part. One candidate who generated everything in one prompt was rejected, and the feedback asked for more iteration and interaction.
