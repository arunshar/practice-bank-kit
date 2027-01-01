# g012 solution: robot status deduplication and the out-of-order logger

**Clarifying questions:**

1. Is an event exactly 10 seconds after the last display shown or hidden? In other words, is the test "gap > 10" or "gap >= 10"?
2. Does a hidden duplicate restart the window, or does only a display count? The examples say only a display counts.
3. Do events arrive in time order? If not, may a late event be blocked by a record with a later timestamp?
4. Can two events share a timestamp, and which one wins?
5. Is the window always 10 seconds, or should it be a parameter?
6. How many distinct messages can appear, and does the stream run forever? This decides whether memory cleanup matters.

**Brute force:**

Keep every displayed event in a list. For each new event, scan the list for displays of the same message and test the most recent one (robot) or test all of them against the window (logger). This costs $O(n)$ per event and $O(n^2)$ for $n$ events, with $O(n)$ space.

**Optimal approach:**

Robot version: The only fact that matters about a message is the time of its last display. So keep a hash map from message to last display time. For an event at time $t$, look up the last display $s$. Hide the event when $t - s < 10$ under the default rule, or when $t - s \le 10$ under the strict rule. Otherwise show it and set the map entry to $t$. A hidden event never touches the map, and that single choice gives the correct answer to the solar panel example.

Logger version: Out-of-order input breaks the one-value-per-message idea. A record at 12 must not block a call at 10, so the stored value 12 is useless for deciding 10, and some older record such as 3 might still block it. So keep, for each message, a sorted list of all allowed timestamps. A call at $t$ is blocked when some stored $s$ satisfies $t - 10 \le s \le t$. One binary search finds the smallest stored value that is at least $t - 10$, and the call is blocked exactly when that value exists and is at most $t$. If the call is allowed, insert $t$ at the same index.

The logger contract states the range $[t - 10, t)$ and then adds that an equal timestamp also blocks. Together these give the closed range $[t - 10, t]$. So a record at 10 blocks a call at 20 in the logger, while the robot default shows an event 10 seconds after the display. The two reports really do disagree on the boundary, and the code keeps each one as stated.

**Why it is optimal:**

Robot version: Each event must be read once, so $\Omega(n)$ time is required for $n$ events. The hash map spends $O(1)$ expected time per event, so the total $O(n)$ is optimal. Any correct filter must also remember every message shown in the last window, so the space for active messages cannot be avoided.

Logger version: With arbitrary order, each call asks whether a dynamic set contains a value in a range. This is a predecessor or successor query on a set that grows online. Comparison-based structures need $\Omega(\log k)$ per query in the worst case, so a balanced tree at $O(\log k)$ per call is optimal in that model. Hashing is outside that model. With integer times and a fixed window, a hash map answers each call in $O(1)$ expected time, and follow-up 1 shows how. Python has no built-in balanced tree. A plain sorted list with `bisect` is the obvious first version, but each insert is a memory move of up to $k$ items. A strictly decreasing stream of 200,000 calls inserts every time at the front, and in review that took about 7.7 seconds. The code therefore stores each message's records in a bucketed sorted list, which is a list of short sorted lists. The search is still $O(\log k)$. With a fixed bucket parameter $B = 256$, each insert moves at most $O(B + k/B)$ items. A bucket holds at most 512 items, and 200,000 records fill at most 781 buckets, so the cost stays small here. The bound becomes $O(\sqrt{k})$ only when $B$ is chosen near $\sqrt{k}$. The same decreasing stream then finishes well under a second. In Java or C++, use a `TreeSet` or `std::set` and say $O(\log k)$.

**Complexity:**

| Version | Time per call | Space |
| --- | --- | --- |
| RobotStatusFilter | $O(1)$ expected | $O(m)$ for $m$ distinct messages |
| BoundedRobotFilter | $O(1)$ amortized | $O(a)$ for $a$ messages shown in the last window |
| OutOfOrderLogger | $O(\log k)$ search, $O(B + k/B)$ bucketed insert with $B = 256$ (or $O(\log k)$ with a balanced tree) | $O(A)$ for $A$ allowed calls |

**Variants:**

1. **Robot stream (base):** Use `RobotStatusFilter` with one hash map lookup and at most one write per event.
2. **Boundary rule:** Pass `block_boundary=True` to change the test from `gap < window` to `gap <= window`. Nothing else changes.
3. **Logger with out-of-order timestamps:** Use `OutOfOrderLogger`. It stores only allowed calls, looks only into the past of each new timestamp, and treats an equal timestamp as blocking. `process_logger_input` reads the Q-then-lines format and prints `true` or `false` per call. A record with a later timestamp is never inside $[t - 10, t]$ when it is greater than $t$, so it never blocks an earlier call.

**Follow-ups:**

1. **Complexity:** See the table. Say the robot answer first, then explain why one last-display time per message is not enough for out-of-order input. The code keeps a sorted list of allowed times per message. The times are integers and the window is fixed, so a hash map also works. Key it by the message and $\lfloor t / 11 \rfloor$, and store the smallest and the largest allowed time in each bucket. A call at $t$ is blocked when its own bucket has a smallest time of at most $t$, or when the bucket before it has a largest time of at least $t - 10$. That costs $O(1)$ expected time per call and $O(A)$ space.
2. **Bounded memory:** In the robot version, push each display onto a FIFO queue. Before each call, pop entries older than the window, and delete the map entry when the popped time still equals that message's latest display. Each display is pushed and popped once, so the cost stays $O(1)$ amortized and memory holds only messages shown in the last window. `BoundedRobotFilter` implements this. In the logger version, cleanup needs a promise about how late a call can be. With a lateness bound $L$, any record older than the largest seen timestamp minus $L + 10$ can never block again, so it can be dropped.
3. **Late robot events:** Ask the interviewer. A simple policy is to treat a late event with the logger rule, so only displays at or before its time can hide it. Decisions already shown on the screen stay final, because a display cannot be taken back. An alternative is a small reorder buffer that holds events for a fixed delay and releases them in time order, which trades latency for exact ordering.
4. **State only on display:** If every arrival updates the time, a message that repeats every 3 seconds keeps pushing its window forward, and it is hidden forever after the first display. The operator would never see a recurring fault again. The test `test_hidden_duplicate_does_not_reset` shows the correct output of displays at 0, 12 and 24.
5. **Concurrency:** The check and the insert must be one atomic step, or two threads can both see "not printed" and both print. Use one lock for a small system, or shard the map by a hash of the message with one lock per shard so that different messages do not contend.
6. **Hand tests:** Trace a first occurrence, an event just inside the window, one exactly on the boundary, one just outside, and a hidden event followed by an allowed display. Interleave two messages to check that they do not share state.

**Pitfalls:**

- Updating the stored time on a hidden event, which breaks the solar panel example.
- Picking the boundary silently. State the rule and make the comparison match it.
- Using one last-seen time per message in the logger. With out-of-order input, the stored later value can hide an older record that should block, so the answer is wrong.
- Using a plain sorted list in Python without noting the $O(k)$ insert. A decreasing stream of timestamps makes every insert land at the front.
- Storing blocked calls in the logger. Only allowed calls may block later ones.
- Checking the future side of the window in the logger. A later record must not block an earlier one.
- Forgetting that an equal timestamp blocks, so a second call at the same time wrongly returns true.
- Evicting a map entry in the bounded filter when the queue entry is an older display of a message that was shown again later.
- Comparing message text loosely, for example after trimming, when the contract compares exact strings.

**How to say it in the interview:**

1. Restate the rule, and ask the boundary question and the ordering question before writing code.
2. Point out that only a displayed event changes state, and walk the 10, 13, 21 example to prove it.
3. Code the hash map version, state $O(1)$ per event, and test the boundary on both sides.
4. Move to out-of-order input. Explain why one value per message fails, using 12 before 10 and an older blocking record.
5. Code the sorted structure with one binary search, state the range $[t - 10, t]$, and give $O(\log k)$ search. Note that a plain Python list makes a front insert cost $O(k)$, so a decreasing stream is the worst case, and a balanced tree or a bucketed list fixes it.
6. Close with memory cleanup through the eviction queue and with the lock needed for concurrent callers.
