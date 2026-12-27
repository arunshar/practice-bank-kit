# g069 solution: Temperature Monitor with Moving Average and O(1) Maximum

**Clarifying questions:**

- Is the window the last N readings or the last N days? If it is days, do readings carry timestamps, and do they arrive in order?
- What should a query return before any reading arrives? What should it return when fewer than N readings exist?
- Must `insert` be O(1) in the worst case, or is amortized O(1) enough?
- What is the range of readings? With N up to $2 \cdot 10^5$ and values up to $10^9$, the sum reaches $2 \cdot 10^{14}$.
- Should the average be exact, a float, or rounded for display?
- Will the interviewer later ask for the minimum or other statistics?

**Brute force:** Store the last N readings in a queue. Compute the average and the maximum by scanning the queue on every query. `insert` is O(1), but each query is O(N), so Q queries cost $O(QN)$, which is about $4 \cdot 10^{10}$ steps at the limits. A running sum fixes the average at once, but the maximum still needs a scan, because subtracting an expired value does not tell you the new maximum.

**Optimal approach:** Keep three things.

1. A FIFO queue of the last N readings, plus a running sum. On insert, add the new value. If the queue now holds N + 1 readings, pop the oldest and subtract it. The average is the sum divided by the queue length.
2. A monotonic deque of (index, value) pairs whose values never increase from front to back. On insert, pop from the back every pair whose value is less than or equal to the new value, then append the new pair. Then pop from the front any pair whose index has left the window. The front value is the maximum.
3. The key insight is about dominance. When a new reading $t$ arrives, every older reading $\le t$ can never be the maximum again. The new reading is at least as large and it will stay in the window longer. So those older readings are useless, and removing them keeps the deque sorted. The front is then the largest live reading.

**Why it is optimal:** Each query must return an answer, so it needs at least O(1) time, and each insert must at least store the reading, so it needs at least O(1) time. Our insert is amortized O(1) because every index enters the deque once and leaves it at most once, so N inserts do at most 2N deque operations. Space O(N) is also required, because any of the last N readings can become the maximum later. For example, with a strictly decreasing stream, every stored reading becomes the maximum in turn, so dropping any of them gives a wrong answer.

**Complexity:** `insert` is amortized O(1) time and worst-case O(N) for a single call. Both queries are O(1) time. Space is O(N) for the queue and the deque together.

**Variants:**

- **Day-based window:** Store (timestamp, value) pairs in both the queue and the deque. Expiry now depends on time, so on insert and on any query that passes a newer `now`, pop from the front of the queue while its timestamp is at or before $now - N$, and subtract each popped value from the sum. Do the same front check on the deque. The back-pop rule stays the same. The window size is no longer bounded by N, so space is O(readings in the last N days). Every operation is still amortized O(1). The code is `DayWindowMonitor` in solution.py. It uses the half-open window $(now - N, now]$ and rejects timestamps that go backwards.

**Follow-ups:**

1. **Count versus days:** A count window expires exactly one reading per insert once it is full. A day window can expire zero or many readings per call, and it can empty out with no new insert. That is why the day version lets queries pass `now`.
2. **Empty or partial window:** My choice is to return the statistics of the readings present, which matches "all readings when fewer than N have arrived." A query on an empty window raises an error. Another valid design returns None or reports that N readings are not ready yet. The key point is to agree on the rule with the interviewer first.
3. **Worst case of insert:** One insert can pop up to N pairs, for example after a long decreasing run followed by a very large reading. Amortized cost is O(1) by the enter-once, leave-once argument. If a hard O(1) bound per insert is required, you can trade it away with lazy deletion or a deamortized structure, but that is rarely needed here.
4. **Overflow:** The sum can reach $2 \cdot 10^5 \times 10^9 = 2 \cdot 10^{14}$ in absolute value, which overflows 32 bits. Use a 64-bit `long` in Java or C++. Python integers do not overflow. Compute the average as a double only at query time.
5. **Minimum too:** Add a second deque with non-decreasing values and the mirror pop rule ($\ge$ instead of $\le$). The solution includes `get_min_temp` to show this.

**Pitfalls:**

- Using `<` instead of `<=` in the back-pop rule still gives correct answers, but it keeps duplicates and wastes space. Both are acceptable, but you should know why. Store indices, not just values, so expiry works with duplicates.
- Expiring by value ("if the front value equals the value leaving the queue, pop it") works only with the `<` rule. Mixing that check with the `<=` rule is a common bug.
- Forgetting to subtract the expired value from the running sum.
- Dividing by N instead of the current window length when the window is partly filled.
- Integer division in Java or C++ for the average. Cast to double first.
- N = 1, negative readings, a maximum that expires, and duplicate maxima all need tests.
- In the day version, an off-by-one in the expiry rule ($<$ versus $\le$ on the cutoff) changes which readings count. State the rule out loud.

**How to say it in the interview:**

1. Confirm the window is the last N readings, how partial and empty windows behave, and that amortized O(1) insert is fine.
2. Say that a queue and a running sum give the average in O(1), and that the maximum is the hard part because removals break a simple running max.
3. Explain the monotonic deque with the dominance argument: a newer, larger reading makes every older, smaller reading useless.
4. Code the class with index-value pairs, and walk one example through it, including a case where the maximum expires.
5. Give the complexity with the amortized argument, mention the 64-bit sum, and list the edge cases you would test.
6. Offer the extensions: a min deque for the minimum, and timestamps with time-based expiry for the day window.

**Related problems:** The source linked this question to Moving Average from Data Stream and Sliding Window Maximum. This class combines the two ideas.

**Note on the source examples:** The record gives no worked example, so the examples in question.md were built from the specification and checked by the tests.
