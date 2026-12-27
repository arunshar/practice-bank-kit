# l010: solution

A full page of the source was available. Its first example prints 4 at index 3, and that value is wrong. Minute 3 has 2 alerts, and the later minutes have 2 and 1. The code returns -1 there, and the tests expect -1.

**Clarifying questions:**

- Does an alert that is exactly 900 seconds old count? The source says yes, so the window is $[now - 900, now]$.
- Which hour block is current? The source says it is the block of the latest recorded alert.
- Does a silent minute have an entry? We say yes, with volume 0. The source assumes every minute has an alert.
- How far back does the third query look? The source says 15 minutes. We end that range at the minute of the latest alert.
- Is the current minute, which can still grow, part of the third query? It is, with its volume so far.

**Brute force:** Keep every alert in a list. The count and the histogram each scan all $n$ alerts, so each query takes $O(n)$ time. The third query builds $M$ minute volumes and then scans forward from each minute, which takes $O(n + M^2)$ time.

**Optimal approach:** Each query keeps only the state it still needs.

1. **Rolling count:** Keep a queue of `[second, count]` pairs and a running total. A ring buffer with one slot per second also works. When the clock moves to `now`, pop pairs from the front while their second is less than `now - 900`, and subtract their counts. Time never moves backward, so a popped alert can never be needed again.
2. **Histogram:** Keep the hour number of the latest alert and three counts. When an alert arrives in a new hour, reset the counts first. A query changes nothing here.
3. **Volumes per minute:** Keep `[minute, count]` pairs for the recent minutes only, and drop a pair once it is 15 minutes behind the latest alert.
4. **Next higher volume:** Walk the minutes from left to right and keep a stack of minutes that still wait for an answer. A new minute answers every waiting minute on top of the stack with a smaller volume, and those minutes leave the stack. The new minute then waits on top.

The key insight for the third query is that the waiting volumes never increase from bottom to top. If a later minute were larger than an earlier one, it would already have answered it. The new volume is therefore compared with the top first. A top that is not smaller proves that nothing below it is smaller either.

The source expects the same three tools: a queue, a counter per hour and a stack. It suggests a counter keyed by `ts // 3600`. A map of that kind also works. One counter is enough here, because timestamps never decrease and only the latest hour is ever asked for.

The source says that the round tests the choice of a different structure for each query. It warns that one sorted list for everything leads to quadratic spike detection or a wrong histogram. It also says that most of the time pressure comes from boilerplate, so practice writing the three method skeleton quickly.

**Why it is optimal:** The third query must write $M$ entries, so it needs $\Omega(M)$ time. The stack method pushes each minute once and pops it at most once, so it takes $O(M)$ time and matches that bound. In the rolling count, each queue pair is added once and removed at most once. A sequence of $q$ calls to `record_alert` and `report_alerts_last_15_min` therefore takes $O(q)$ time in total.

**Complexity:**

| operation | time |
|---|---|
| `record_alert` | $O(1)$ amortized |
| `report_alerts_last_15_min` | $O(1)$ amortized |
| `report_severity_distribution` | $O(1)$, because there are three levels, plus the amortized clock work |
| `detect_alert_volume_spike` | $O(M)$ with $M \le 15$ |

Memory is bounded. The queue holds at most 901 pairs, there are three severity counts, and there are at most 15 minute pairs.

**Variants:**

1. **Questions about the past (`AlertHistory`):** A query may now go back in time, so no alert can be dropped. Alerts arrive in time order, so an append keeps the list sorted. A count is the difference of two binary searches and takes $O(\log n)$ time. For the histogram, first find the latest alert at or before `now`, which fixes the block. Then search one sorted list per severity. Memory is $O(n)$.
2. **Answers as the minutes close (`VolumeStream`):** The same stack works online, because it never looks ahead. Each closed minute returns the pairs that it settles. The cost is $O(1)$ amortized per minute plus the output. The waiting list can hold every minute when the volumes never rise.
3. **No padding (`next_higher_busy_minutes`):** Count the alerts in each minute that has any, keep those minutes in order, and run the same stack on the counts. Then translate each index back to its minute number. It takes $O(n)$ time for $n$ timestamps.

**Follow-ups:**

1. **Padding:** I would ask first. With padding, an index means "this many minutes after the start of the range", which is usually what a dashboard needs. A silent minute has volume 0, which is never strictly greater than any volume. So padding never changes which minute answers a busy minute. It only changes the index numbers and adds entries for the silent minutes.
2. **Late alerts:** Hold a small buffer, such as a heap ordered by timestamp, and release an alert once the clock is more than two minutes past it. The fresh answers are then up to two minutes stale. The other choice is one count per second in a ring, where a late alert is added to its own second at once. The histogram must then ignore or separately keep alerts from the previous hour. An alert later than the limit goes to a separate counter, so that the loss is visible.
3. **A million alerts per second:** Raw alerts are not needed. The state is already per-second counts, three severity counts and 15 minute counts, and its size does not depend on the alert rate. Python would not keep up with one call per alert, so each producer should add up its counts locally and send batches.
4. **Threads:** One lock around each public method is the simplest correct answer, because even a count query removes old entries. Threads can reach the lock out of time order, so the strict clock rule would reject some alerts. I would either stamp the time inside the lock or accept slightly late alerts as in the second follow-up.
5. **Many machines:** Counts per second and per hour and severity can be added across machines, so each machine sends partial counts to an aggregator. The aggregator takes the latest hour seen by any machine as the current block. The next higher answers cannot be combined. The aggregator must first add the volumes of each minute and then run the stack on the sums. It should close a minute only after a watermark, which is a time that every machine has reported past.
6. **The whole history after a silent week:** A week has 10,080 minutes, so a padded result has that many entries and the call must write them all. Keep a count only for minutes that have alerts. If the caller accepts a compact result, return entries only for those minutes, as the third variant does.
7. **Spike detection:** The next higher minute only says that volume rose later, and a rise from 1 to 2 also counts. A useful detector compares the current minute with a baseline, such as the median of the last hour, and requires both a ratio and a minimum count.

**Pitfalls:**

- A `<=` in place of `<` during eviction drops an alert that is exactly 900 seconds old.
- Anchoring the histogram on the query time returns zeros after a quiet hour, which breaks the source rule.
- Comparing the hour of the day would mix two different days. Compare the full hour number since time zero.
- Popping equal volumes from the stack reports a tie as an increase.
- Skipping silent minutes by accident shifts every later index.
- Testing `if not first_minute` fails when the first minute is 0.
- Moving the clock before checking the severity lets a rejected alert erase good state.
- Returning the internal counter lets a caller change it.

**How to say it in the interview:**

1. "I will first fix the rules. An alert exactly 900 seconds old counts, the hour block follows the latest alert, and only a strictly greater minute counts."
2. "I will ask whether silent minutes count as zero, because real streams have gaps."
3. "For the count, I keep a queue of per-second counts and a running total. Time only moves forward, so I can drop old entries for good."
4. "For the histogram, I keep three counts and reset them when an alert opens a new hour."
5. "For the third query, I keep a stack of minutes that wait for a larger one. Each minute enters once and leaves at most once, so the pass is linear."
6. "I will dry run volumes 2, 1, 3, 0, 1 and expect 2, 2, -1, 4, -1. Then I will check the 900 second edge, the hour change and a tie."
