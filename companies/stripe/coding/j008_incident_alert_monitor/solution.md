# j008: solution

**Clarifying questions:**

- Does a row that is exactly 30 seconds old still count? The written window `[T-29, T]` says no, and the Part 3 example says yes.
- Do I evaluate after each log, or once per second after all logs of that second?
- Can a success log, or an error log with another code, change the alert of a pair?
- Are all three parts visible now, or do later parts open after the earlier tests pass?
- Does a merchant that goes silent keep its alert? The prompt says yes.

**Brute force:** After each log, scan all earlier logs and sum the counts of that merchant inside the window. Compare every error code with the two conditions. With $n$ logs this takes $O(n^2)$ time for the sums. It is simple and correct, so the tests use it as the reference.

**Optimal approach:** Each row enters the window once and leaves it once, so rolling totals replace the rescans.

Each merchant keeps four things: a queue of its rows in time order, a success total, a failure total per error code, and the set of codes with an active alert. For each new log:

1. Remove rows from the front of the queue while their age is above `oldest_age`, and subtract exactly what each row added.
2. Append the new row and add its count to the right total.
3. Check every error code of this merchant. Emit an event only when the condition and the active set disagree.
4. After all logs, sort the events by timestamp, merchant, code and event type.

The key insight is in step 3. An error total can change through expiry, and the success total is shared by all codes. One log can therefore flip a code that the log does not mention. Checking only the code in the new log misses those events.

The 1% test uses integers. The code compares `100 * failures > successes`, so the tie at exactly 1% has no rounding error.

**The disputed example:** In Example 3, merchant2 fails at time 16 and logs a success at time 46. The window `[17, 46]` excludes the failure, so the written rule gives `46,RESOLVE,merchant2,500`. The expected output does not contain it. The same example resolves merchant1 at time 45, when its failure is 35 seconds old. The example therefore needs a largest age from 30 to 34, and 30 is the closest value to the written rule. The code keeps this choice in one parameter and one line.

**Why it is optimal:** The window work is linear. Each row is appended once and removed at most once, so all queue work together is $O(n)$. Any correct algorithm also needs $\Omega(n)$ time. Suppose each log belongs to a different merchant and holds one error count of 4 or 5. Every count decides whether an event exists, so an algorithm that skips a log can be wrong. The scan over codes adds a factor $s$, the largest number of error codes that one merchant has in play. There are at most 200 codes from 400 to 599, so $s$ is a constant and the time before the final sort matches the lower bound.

**Complexity:** With $n$ logs, $E$ events and $s \le 200$ codes per merchant, the time is $O(n \cdot s \log s + E \log E)$. The $\log s$ comes from visiting codes in sorted order, which the streaming method needs. The final sort already orders the batch result, so a batch-only version can drop it. The space is $O(n + E)$ in the worst case, when all rows fall inside one window or many merchants go silent.

**Variants:**

- **Staged layout:** `part=1` skips the impact test and never resolves. `part=2` adds the impact test. `part=3` adds `RESOLVE`. The window code does not change between parts.
- **All requirements at once:** Use the default. Write the Part 3 state machine directly, because Parts 1 and 2 are the same code with a rule removed.
- **Strict written window:** `oldest_age=29` gives `[T-29, T]`.
- **Streaming interface:** `IncidentMonitor.observe` returns the events of one log. The batch function uses the same steps and sorts at the end. A streaming caller that needs the exact global order has to hold the events of a second until the next second starts.

**Follow-ups:**

1. **Resolve on time:** Failures leave the window at a known time, so I would schedule a check. I keep a min-heap of the times when the oldest row of each merchant with an active alert expires. Before each log, I process every heap entry that is due and emit `RESOLVE` with the expiry time. In a live service, a timer does this when no logs arrive at all. Expiring successes can also cause a `TRIGGER` in this model, so I would ask whether that is wanted and schedule those merchants too.
2. **Many error codes:** All codes of a merchant share one bar. A code qualifies when its count is at least $\max(5, \lfloor S/100 \rfloor + 1)$, where $S$ is the success total. I keep active codes in a min-heap by count and inactive codes in a max-heap, with stale entries skipped. After each update I pop only the codes that cross the bar. Each count change and each event then costs $O(\log m)$, where $m$ is the heap size, and the scan over all codes is gone.
3. **Out-of-order logs:** I agree on a maximum delay, such as 5 seconds. I buffer logs in a min-heap by timestamp and release one when the newest timestamp seen is at least 5 seconds ahead of it. A log that arrives later than that goes to a separate count for monitoring. The cost is 5 seconds of extra alert delay.
4. **Bounded memory:** I combine rows of the same second and code, so a merchant holds at most 31 buckets per code. I also drop a merchant once all its rows have expired and it has no active alert. A merchant with an active alert must keep its active codes, but its expired rows can go.
5. **Many machines:** I partition the log by merchant ID, because no rule crosses merchants. Each worker saves its state together with its position in the log. After a restart it reloads both and replays from that position. Replay can send an event twice, so each event carries a key made of merchant, code, event type and the position of its log. The receiver ignores keys that it has seen. A very large merchant can be split if partial counts per second are merged before the check.
6. **Switching on and off:** I use two bars. The alert triggers above 1% and resolves only when the rate falls below a lower value, such as 0.5%, or after the condition has been false for a set time. This changes the output, so the product owner has to agree.

**Pitfalls:** The first five items describe mistakes in wrong versions of the code. The last item is a limit of the output format.

- The code checks only the error code of the new log. Expired rows and new successes also flip other codes.
- The code compares with `failures / successes > 0.01`. This divides by zero when there are no successes, and floating point can misjudge the tie.
- The code clears an alert when time passes in the logs of another merchant. Only a log of the same merchant can resolve it.
- The code deletes a failure total that reached zero before it checks the pair, so the `RESOLVE` is lost.
- The code sorts output strings. As text, `10` comes before `9`, so sort tuples with numeric timestamps.
- A reader of the sorted output cannot always tell the final state after a second with both events. The sort puts `RESOLVE` first even when the `TRIGGER` happened first. This is worth raising with the interviewer.

**How to say it in the interview:**

1. "I will first restate the rules. Alerts belong to a merchant and an error code, and the state changes only when that merchant sends a log."
2. "The written window and the last example disagree about a row that is exactly 30 seconds old. I will follow the example and keep the bound in one parameter. Is that fine?"
3. "A rescan per log is quadratic. Each row enters and leaves the window once, so I will keep a queue and running totals per merchant."
4. "After each log I check all codes of that merchant, because successes and expired rows affect codes that this log does not mention."
5. "I compare 100 times the failures with the successes, so exactly 1% is exact and zero successes needs no special case."
6. "I will run the three examples, then test ages 29, 30 and 31, a trigger after a resolve, and two events in one second."
