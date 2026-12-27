# w007 solution: time intervals where two signals meet a condition

**Clarifying questions:**

The source says that asking questions is part of this round, so I ask these before I code.

1. Which condition do we want? Is it "both on", "either on", or a rule that the caller supplies?
2. Does an event change the signal's state from that time onward, or is it a single moment, or is it the edge of an interval?
3. What is the value before the first event and after the last one?
4. Are ranges half-open? Does an event exactly at `start` or `end` count?
5. Do two qualifying stretches that touch become one interval?
6. Are events sorted within each signal? Can two events of one signal share a timestamp? Can both signals change at the same time?
7. Is this one batch query, many queries, or a live stream?

**Brute force:**

Take each integer time $t$ in `[start, end)`, scan both lists for the values at $t$, and join neighboring times that qualify. This is exact because all timestamps are integers. It costs $O((end - start)(n + m))$ time. With a range of $10^9$ it cannot finish in a reasonable time. The tests use it on short ranges as a check.

**Optimal approach:**

The key insight is that the condition can change only at an event. Between two neighboring event times both values are constant, so one check covers the whole stretch. The code needs to visit only the event times and can skip everything between them.

1. Find both values at `start`, including any event exactly at `start`.
2. Check the condition on the current values. If it has just become true, remember this time as the opening. If it has just become false, output the interval from the opening to now.
3. Jump to the earliest of A's next event, B's next event and `end`.
4. Apply every event at that time, from both signals, and go back to step 2 while the time is before `end`.
5. If an interval is still open at `end`, close it there.

The invariant is that `a` and `b` are the correct values on `[now, following)`. The two event lists are already sorted, so two pointers are enough and no sort is needed.

The class split matters as much as the loop in this round.

| Part | Responsibility |
|---|---|
| `SignalHistory` | It validates and stores one signal, gives the value at a time, and gives the later events in order. |
| condition function | It decides whether one pair of values qualifies. It knows nothing about time. |
| `SignalConditionQuery` | It walks the two histories together and builds maximal intervals. It knows nothing about the meaning of the condition. |

Here is a trace of Example 1.

| now | a | b | both on | action |
|---|---|---|---|---|
| 0 | 0 | 0 | no | nothing |
| 1 | 1 | 0 | no | nothing |
| 2 | 1 | 1 | yes | open at 2 |
| 5 | 0 | 1 | no | output [2,5) |
| 6 | 0 | 0 | no | nothing |
| 8 | 0 | 1 | no | nothing |
| 10 | 1 | 1 | yes | open at 10 |
| 12 | | | | the range ends, so output [10,12) |

**Why it is optimal:**

A single query on plain lists needs $\Omega(n + m)$ time in the worst case. Suppose A is on for the whole range, and every one of B's $m$ events lies inside the range and has value 1. If an algorithm never reads the value of one B event, that value could be 0. The signal would then be off from that event until the next one, and the answer would differ. A correct algorithm must therefore read all $m$ values on this input. The same argument with the roles swapped gives $n$. The bound is $\max(n, m)$, which is at least $(n + m)/2$, and the walk matches it up to a constant.

**Complexity:**

- Building the two histories takes $O(n + m)$ time and space.
- A query takes $O(\log n + \log m + e)$ time, where $e$ is the number of events strictly inside the range. The logarithms come from a binary search for `start`. The worst case is $O(n + m)$.
- A query uses $O(1)$ extra space besides the output, because the code reads the later events one at a time.
- This count treats one call to the condition as constant time.

**Variants:**

1. **Either signal:** Pass `either_on` as the condition. The walk does not change. A handover, where A turns off at the moment B turns on, gives one unbroken interval because both events are applied before the check.
2. **Any condition:** Pass any function of the two values. It must depend only on those values. A rule about duration or history needs its own step, as in follow-up 2. A rule that accepts (0, 0) can hold before any event, and the code handles that because it checks the condition at `start`.

**Follow-ups:**

1. **k signals:** `intervals_for_signals` merges the k sorted event lists with a heap and keeps an array of current values. The merge costs $O(E \log k)$ for $E$ events in the range. The code also builds a tuple of k values at each of the $D$ distinct event times, which adds $O(Dk)$. For a rule such as "at least q signals are on", I would keep a running count of the signals that are on. Each event then updates the count in $O(1)$, and the total becomes $O(E \log k)$ plus the setup.
2. **Minimum length:** `keep_long_intervals` filters the finished intervals. The filter must run after touching stretches are joined, or a long interval could be dropped in pieces. I would also ask about clipping. An interval that began long before `start` can look short inside the range, so a real alert should measure its full length.
3. **Live events:** Each signal's events arrive in time order. Let $w$ be the smaller of the two latest timestamps received. Every later event has a time greater than its own signal's latest timestamp, so both signals are fully known before $w$. An interval is safe to report once its closing time is at most $w$. The open interval stays as state, so memory is the few current values plus the events that wait for the slower signal. A quiet signal would block $w$, so each sensor should send a heartbeat that says "nothing changed up to time t".
4. **Late or unordered events:** `SignalHistory` rejects them today, which makes the error visible. If lateness has a limit $L$, I would hold events in a heap and release those with a time strictly below the newest time seen minus $L$. An event exactly at that boundary must wait, because the other signal may still deliver an event with the same time. This delays each answer by about $L$. Events that arrive later than the limit go to a counter and a log. If late data must correct old answers, I would store events in a sorted structure and recompute only from the late event to that signal's next event, then rejoin intervals at the two edges.
5. **Old values:** I would add a third state called unknown. If no event or heartbeat comes within $T$ after time $t$, the signal becomes unknown at $t + T$. That is one more state change, so the same walk works. The condition then chooses what unknown means. For a safety rule in a vehicle, I would treat unknown as "the condition is not confirmed" and report such stretches separately.
6. **Many queries:** Each query already costs only $O(\log n + \log m + e)$. With fixed signals and a fixed condition, I would run the walk once over all time and store the maximal intervals. A query then finds the first interval that ends after `start` by binary search and clips the first and last ones. That costs $O(\log K + k)$ for $K$ stored intervals and $k$ reported ones. The last stored interval may have no end, so it needs an "open" marker. An added event changes the stored result only from its own time onward.

**Pitfalls:**

- **Splitting on a repeated value:** The solution shown in the source adds one interval per constant stretch. With A = `(0,1), (4,1)`, B = `(0,1)` and the range [2,9), it would return [2,4) and [4,9). The stated rule asks for maximal intervals, so the right answer is [2,9). The source's own example does not expose this problem.
- **Applying one event at a time:** If both signals change at time 5, checking the condition between the two updates can create a false zero-length interval or a false break.
- **Losing the state at `start`:** An event before the range still sets the value inside it. The walk must begin with the values at `start`.
- **Reading index -1:** When no event is at or before the time, `values[count - 1]` silently reads the last event in Python. The code checks for a zero count.
- **Forgetting the last interval:** An interval that is still open at `end` needs a final close.
- **Putting the condition inside the loop:** A hard-coded `a == 1 and b == 1` forces a rewrite when the interviewer asks for OR.

**How to say it in the interview:**

1. "Before I code, I want to settle the condition, what an event means, whether ranges are half-open, and whether touching intervals join." I write the answers down as a short list.
2. "I will use one class that stores a signal, one function for the condition, and one class that finds the intervals. We can then change the rule without changing the walk."
3. "The condition can change only at an event, so I move from one event time to the next with a pointer in each list."
4. "At each stop I apply all events at that time first. Then I check the condition, and I open or close an interval only when the result changes. That is why the intervals are maximal."
5. I code it, trace the first example aloud, and then test an event at `start`, an event at `end`, both signals changing together, and a repeated value.
6. "One query takes linear time, and some inputs force any algorithm to read every event in the range. For live data I would report an interval only after both streams have passed its end."
