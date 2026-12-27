# d001: Dasher pay from delivery events, solution

**Clarifying questions:**

1. Does a minute with three open orders pay once or three times? Both versions are reported, and this answer changes the total most.
2. Is the time before a cancellation paid? I assume yes, and I keep an option for no.
3. What should I do with an order that never closes? I pay it until a given end of day, and I refuse to guess when there is none.
4. What does the input look like? I ask about JSON or tuples, integers or strings, and the time zone.
5. Is the input sorted and free of repeats? The prompt says that it is in time order.
6. Are partial minutes paid, and where do I round? I keep exact time and round the final total once.
7. Can there be several peak windows, and can they overlap?
8. Is the end minute billed? The settlement version bills it, and my base version does not.
9. Do I ignore a delivery that lacks a start or an end, or do I treat it as an error?

**Brute force:** Look at every minute of the day. For each minute, count the open orders and check whether the minute lies in a peak window. With $M$ minutes, $n$ events and $w$ windows, this costs $O(M(n + w))$ time. It also gives wrong totals when events have seconds, unless the step becomes one second. The random tests use this loop as the reference answer on whole-minute data.

For the settlement version, the brute force looks at each minute from 0 to 1440 and counts the active deliveries. With $M = 1441$ minutes and $d$ deliveries, it costs $O(n + Md)$ time. The tests use this loop as the reference answer.

**Optimal approach:** Walk through the events once and keep the number of open orders. This is a sweep line. The key insight is that the count cannot change between two neighboring events, so each gap can be paid in one step.

For a gap of length $g$ with $c$ paid orders, peak overlap $p$ and multiplier $m$, the weighted time is

$$c \cdot \bigl(g + (m - 1)\,p\bigr).$$

The basic rule uses $c = \min(\text{open}, 1)$, and the per-order rule uses $c = \text{open}$. Every gap pays its full length once at the normal rate, and the peak part earns only the extra amount. No minute is therefore paid twice.

For each event, do these steps in this order:

1. Pay for the gap since the previous event, using the old count.
2. Check that the status change is legal for this order.
3. Update the count.

To find $p$, keep an index into the sorted windows. Drop windows that ended at or before the start of the gap. Then read forward while a window starts before the gap ends, and add each overlap. The main index must not move past a window that is still running, because the next gap may need it too.

Here is the example with three orders, a peak start at 17:00 and the per-order rule:

| Gap | Open | Length | Peak part | Weighted minutes |
|---|---|---|---|---|
| 16:50 to 16:55 | 1 | 5 | 0 | 5 |
| 16:55 to 17:05 | 2 | 10 | 5 | 2 * (10 + 5) = 30 |
| 17:05 to 17:10 | 3 | 5 | 5 | 3 * (5 + 5) = 30 |
| 17:10 to 17:20 | 2 | 10 | 10 | 2 * (10 + 10) = 40 |
| 17:20 to 17:30 | 1 | 10 | 10 | 1 * (10 + 10) = 20 |

The sum is 125 weighted minutes, and 125 * 30 cents is 3750 cents.

**Why it is optimal:** Take a legal log of $n/2$ orders that do not overlap. Moving the closing time of any one order changes the total, so a correct algorithm must read every closing event. That is $\Omega(n)$ work. Now take one order that is open all day. Moving the edge of any window changes the total, so all $w$ windows must be read. The worst case therefore needs $\Omega(n + w)$ time, and the sweep reaches that bound.

**Complexity:** The time is $O(n + w)$ on sorted input. At most one window reaches past the end of a gap, so the total number of extra window reads is at most one per gap. Every other window is read a constant number of times. The code stores the parsed events and windows, so it uses $O(n + w)$ space. `clean_events` sorts, so it costs $O(n \log n)$ time. `courier_settlement` needs expected $O(n)$ time and $O(n)$ space, because it pairs events in a hash table and never sorts.

**Variants:**

1. **Active time only:** `active_minutes` uses the same walk with a plain counter, because the actions have no order ids. On the source sequence, the first block is 8:30 to 9:10 (40 minutes) and the second is 10:20 to 14:25 (245 minutes). The answer is 285. The source prints no expected value, so this number is derived.
2. **Store waits:** `dasher_pay_with_waits` keeps a second counter for orders in the `ARRIVED` state. The paid count is `waiting` when it is above 0, and `open` otherwise. A small table lists the legal next statuses for each state, so the lifecycle is explicit. Peak pay needs no new code, because it only changes how a gap is weighted. State this reading aloud first, because the prompt can also mean that a wait pays nothing at all.
3. **No starter code:** Write three pieces: an `Event` class, the pay function and a tiny harness that prints the expected and actual values. Start with one complete order, then overlapping orders, then an order that never closes. Say each expected value before you run it.
4. **Peak windows in their own list:** The index walk in `dasher_pay` is a two-pointer merge, so it never joins or re-sorts the lists. For many separate intervals, `peak_overlaps` stores the running total of window lengths. Let $F(t)$ be the peak time before moment $t$. The overlap of $[a, b)$ is $F(b) - F(a)$, and a binary search finds each $F$. This costs $O(w + q \log w)$ for $q$ intervals. Under the per-order rule, you can also pay each order alone in this way, which gives a receipt for each order.

5. **Courier daily settlement:** Each active delivery earns the rate on its own. The total is therefore a sum over complete deliveries, and overlap needs no special code:
$$\text{total} = \text{rate} \cdot \sum_{d \text{ complete}} (e_d - s_d + 1).$$
To see why, count pairs of one minute and one delivery that is active in it. Summing by minute gives the segment formula from the statement. Summing by delivery gives the formula above. Store the start and the end of each id in two dictionaries, so the event order does not matter. In the sample, A earns 4 minutes and B earns 4 minutes, and $8 \cdot 3 = 24$. An $\Omega(n)$ bound holds, because changing the end minute of any one complete delivery changes the total, so each end event must be read. Say that a sweep over segments is also correct. You need it only when a later rule depends on how many deliveries are active, such as pay once per busy minute or a bonus for the second order. For a sweep with inclusive ends, add $+1$ at $s$ and $-1$ at $e + 1$. An array of 1442 slots then works without sorting. The source page lists Meeting Rooms II and Car Pooling (LeetCode 253 and 1094) as similar problems.

**Follow-ups:**

1. **From script to service:** I keep the pay function pure and put a thin layer around it. An endpoint such as `GET /dashers/{id}/pay?date=...` reads the events, calls the function and returns the cents, the rule version and the time range used. Rates and windows come from versioned configuration, so an old day can be recomputed with its old rules. I add input checks, authentication, metrics and structured logs. A closed day can be stored, because it changes only when a late event arrives.
2. **Upstream or payment failure:** Reads get a short timeout and a few retries with growing, randomized delays. A circuit breaker stops calls to a service that keeps failing. If events are missing, I return a clear error or a result marked as incomplete, and I never pay from a partial log. If the payment service is down, the computed amount stays in a durable queue or table as pending. A worker retries it later with the same idempotency key.
3. **Latency SLA with a slow upstream:** I give each call a deadline that fits inside the SLA. The better fix is to stop calling the upstream during the request. The service consumes events as they happen and keeps a running total for each dasher, so a read is one lookup. If fresh data misses the deadline, I return the last stored total with its timestamp and label it as an estimate. The final payout waits for complete data.
4. **Repeated events:** I drop exact repeats by an event id when there is one, and otherwise by all four fields. In a service, a unique key in the database does this even after a restart. Two different closing times for one order are a conflict, so that order goes to review.
5. **Payment safety:** I store money as integer cents and round once. Each payout has an idempotency key such as dasher, date and rule version, with a unique constraint, so a retry cannot pay twice. If the first call timed out, I ask the payment service about that key before I send anything new. A corrected day creates an adjustment entry in an append-only ledger. A daily job compares the ledger with the payment service, and very large amounts need a review.
6. **Malformed or out-of-order input:** I check each record at the border and send bad ones to a dead-letter queue with the reason. Small disorder is fixed by sorting the day before computing. In a stream, I wait for a fixed lateness limit and then handle later events as corrections. The pay function itself still raises an error on an illegal log, because a silent guess would become a wrong payment.
7. **Bounded memory:** The walk needs only the previous timestamp, the running total, the window index and the open orders. I can therefore read sorted events one at a time from a cursor or file. The set of closed ids is needed only to detect a reopened order, and it can move to the database. My code builds a list for simplicity, so I would replace that list with an iterator. The `pay_canceled=False` option needs a change too, because a cancellation is known only later. I would keep a separate total for each open order, or read the log twice. If the log is not sorted, an external sort comes first.
8. **Every dasher:** `pay_all_dashers` groups the events by dasher and pays each group. At scale, I partition the events by `dasher_id` and sort by time inside each partition. Workers then handle partitions in parallel, and no two workers share a dasher. I read with keyset pagination and save a checkpoint for each partition, so a crash repeats little work. One bad log must not stop the others, so a batch job would record that dasher as failed and go on. The small function here raises the error.
9. **Test coverage:** I start with the sample, which has a partial overlap and returns 24. Then I test no overlap, two deliveries that share one minute, a single-minute delivery, a cancellation, a missing end and a missing start. I also shuffle the events and repeat one of them. Last, I check the limits and each kind of bad input. A random test compares the function with a minute-by-minute count, which catches off-by-one errors that I did not think of.

**Pitfalls:**

- Updating the count before paying for the gap uses the wrong count for the whole gap.
- Checking only whether an event lies inside a window misses a window that starts and ends between two events.
- Moving to the next window too early loses the peak time of the following gap.
- Paying the full gap at the normal rate and then the peak part at double rate pays three times for peak time. Add only the extra $(m - 1)$ part.
- Binary floats cannot store 0.30 exactly, so use integer cents.
- Rounding each gap adds up small errors. Three separate seconds are worth 1.5 cents, which rounds to 2, but rounding each second first gives 3.
- Local clock times jump when daylight saving time changes, so a local difference can be wrong by an hour on that day. In production, compute durations in UTC and convert the local peak windows to UTC.
- `timedelta.seconds` drops whole days. Use the full duration.
- 12:15pm is 12:15 and 12:15am is 00:15 on a 24-hour clock.
- In the settlement version, writing `end - start` drops one minute from every delivery.
- The settlement version spells `CANCELLED` with two letters L, and the base version spells `CANCELED` with one.
- The settlement total can reach $50{,}000 \cdot 1441 \cdot 10^4 \approx 7.2 \cdot 10^{11}$. A 32-bit integer overflows in Java or C++, so use a 64-bit type.
- Summing as events arrive fails on unsorted input. Pair the events by id first.

**Round notes from the source:**

- Interviewers often steer toward the sweep, even when the recruiter said that a working answer comes first. A simpler Part 1 may be accepted and then sent back for a rewrite, which uses up time for Part 2.
- Good scoping can also shrink the task. One phone screen accepted a plain counter, and the saved time went to design talk.
- The interviewer may stop between the parts to ask about a payment outage or repeated events.
- Java needs more class and map code, so Python usually finishes sooner.
- Some inputs hold times such as `2025-12-03 13:15:00`. Know `datetime.strptime` or `dateutil.parser.isoparse`. Looking them up is normally allowed.
- **Practice plan:** Write `active_minutes` in 10 minutes and the basic pay in 25 minutes. Add peak pay in 10 more, and prepare a one-minute answer for each follow-up. Ask a partner to interrupt you with questions about your data structures.

**How to say it in the interview:**

1. "I will first settle five rules: overlap pay, whether the end minute is billed, canceled orders, orders that never close, and rounding. I will also agree on the input shape."
2. "The number of open orders changes only at events, so I can pay each gap between two events in one step. If each order is paid on its own with no peak window, I just add up the durations."
3. "I pay for the gap first and then apply the status change, so ties are safe."
4. "For peak pay, I add the extra rate for the part of the gap inside a window. Both lists are sorted, so one index over the windows is enough, and the total time is linear."
5. "I will test one complete order, three overlapping orders across the 17:00 edge, and an order that is still open at the end of the day." Work out each expected value aloud before you run it.
6. "To run this as a service, I would keep this function pure. Around it I would add input checks, removal of repeated events, and an idempotency key on every payout."
