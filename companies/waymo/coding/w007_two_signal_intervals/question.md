# w007: Time intervals where two signals meet a condition

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not stated | **Round:** 45 min object-oriented design coding round (the question page says phone screen, the full report says onsite) | **Month:** Jun 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Waymo interview (Jun 2026). The candidate's own account was brief: two kinds of timestamped signals, a class to design, and continuous time intervals to return. The detailed rules below come from a reconstruction attached to that report, so the real interviewer may have used different ones.

## Problem

A vehicle records two on/off signals. You receive each signal as a list of timestamped events. Design a small set of classes that takes in both signals and reports the continuous stretches of time during which a condition on the two signals holds.

In the real round the interviewer left the condition and the edge rules vague and expected questions. Spend your first few minutes asking. The version to code is this one:

- Signals A and B are each a list of `(timestamp, value)` events. The timestamps are integers and strictly increase within one signal. A value is 0 or 1.
- An event sets the signal's value from its own timestamp onward, until that signal's next event. A signal is 0 before its first event.
- A query gives a range `[start, end)`. Return every maximal half-open interval `[l, r)` inside the range where A and B are both 1, in increasing order of time. Maximal means that no returned interval can be made longer inside the range.

The text form of the problem has these lines in order: `n m`, then n lines for A, then m lines for B, then `start end`. Each event line is `timestamp value`. The output is the number of intervals k, followed by k lines `l r`. When no interval qualifies, the output is just `0`.

The tests use these names:

- `SignalHistory(events)` stores one signal and has the methods `add_event(timestamp, value)`, `value_at(timestamp)` and `events_after(timestamp)`.
- `SignalConditionQuery(signal_a, signal_b, condition)` has the method `intervals(start, end)`. The condition defaults to `both_on`.
- `both_on(a, b)` and `either_on(a, b)` are the two ready-made conditions.
- `solve_text(text)` reads the text form and returns the text output.
- `intervals_for_signals(signals, condition, start, end)` and `keep_long_intervals(intervals, min_length)` belong to follow-ups 1 and 2. Leave them for last.

## Examples

**Example 1 (from the source):** A = `(1,1), (5,0), (10,1)`, B = `(2,1), (6,0), (8,1)`, and the range is `[0, 12)`.

```text
3 3
1 1
5 0
10 1
2 1
6 0
8 1
0 12
```

The output is:

```text
2
2 5
10 12
```

A is on during [1,5) and from 10 onward. B is on during [2,6) and from 8 onward.

**Example 2 (mine):** A = `(0,1), (4,1)`, B = `(0,1)`, and the range is `[2, 9)`. The answer is the single interval [2,9). The event at time 4 repeats the value that A already has.

**Example 3 (mine):** A = `(0,1), (5,0)`, B = `(5,1)`, and the range is `[0, 10)`. The answer is empty, because A turns off at the moment that B turns on.

## Constraints

- $0 \le n, m \le 2 \cdot 10^5$.
- Every timestamp, `start` and `end` lies between 0 and $10^9$, and `start <= end`.
- Timestamps strictly increase within each signal, and every value is 0 or 1.

## Variants

1. **Either signal (from the source):** The condition is true when A or B is 1. On Example 1 the answer becomes [1,6) and [8,12). I worked out that answer myself.
2. **Any condition (from the source's design advice):** The caller passes its own rule on the two values, for example "exactly one is on" or "neither is on". The rest of the code must not change.

## Follow-ups

The source reports no follow-ups. These six are mine, for practice.

1. How would you handle k signals with a condition on all k values?
2. How would you report only the intervals that last at least a given time?
3. The events now arrive live. When can you safely report an interval?
4. What changes if events can arrive late or out of order?
5. A sensor may stop sending. How would you avoid trusting an old value forever?
6. The signals stay fixed, and many range queries arrive. What does each query cost, and can you do better?

## Assumptions

1. **Condition:** The base condition is "both are 1". The interviewer left this open, and the source's reconstruction uses this rule.
2. **Meaning of an event:** An event at time t takes effect at t itself, so the value on `[t, next event)` is the new value.
3. **Half-open ranges:** The query and every answer include the left end and exclude the right end. An event exactly at `start` counts, and an event exactly at `end` does not affect the answer.
4. **Same timestamp in both signals:** The two events take effect together. No answer ever reflects a moment between them.
5. **Touching stretches:** Two qualifying stretches that share an endpoint are one interval, because the answer must be maximal. A repeated value therefore never splits an interval.
6. **Zero length:** The answer never holds an interval with `l == r`. A query with `start == end` returns an empty list.
7. **Clipping:** If the condition already holds at `start`, the interval begins at `start`. If it still holds at the end of the range, the interval ends at `end`.
8. **Before the first event:** Both signals are 0. A condition that accepts (0, 0) can therefore hold before any event.
9. **After the last event:** The last value lasts forever.
10. **Bad input:** The code raises `ValueError` for a value other than 0 or 1, a negative or non-integer time, a timestamp that does not strictly increase, and `start > end`. Booleans are rejected as values and as times. The code does not enforce the upper limit of $10^9$.
11. **Text input:** Tokens are separated by whitespace and hold only the ten ASCII digits. Missing or extra tokens raise `ValueError`.
12. **Minimum length (follow-up 2):** An interval whose length equals the minimum is kept. The length is measured after clipping to the query range.
