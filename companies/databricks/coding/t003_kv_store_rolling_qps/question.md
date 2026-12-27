# t003: Key-value store with rolling put and get QPS

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE, MLE | **Level:** untagged | **Round:** phone screen and onsite coding (55 minutes) | **Difficulty:** medium | **Frequency:** high | **Reported:** Nov 2026, also Jul, Aug and Sep 2026 | **Mentions:** 15

**Source:** a reported Databricks interview (Nov 2026). The question page gives a full statement. The average latency variant comes from a title only. Part of the answer is reused from the apple bank (p001).

## Problem

Build an in-memory system that records events and reports how busy it has been lately. The interviewer looks at sound decisions, clean code and how you weigh one data structure against another.

**Part 1, the counter:** Write a class `HitCounter`.

- `hit(timestamp)` records one hit at a time given in seconds.
- `get_load(seconds)` returns how many hits happened during the last `seconds` seconds.
- `get_qps(seconds)` returns the average rate, which is `get_load(seconds) / seconds`.

First make it work for a window of 300 seconds. Then support windows of hours or weeks.

**Part 2, the store:** Put the counter inside a key-value store with `put(key, value)`, `get(key)` and, in some reports, `delete(key)`. The store reports its read QPS and its write QPS separately over the last five minutes. The current time `now` comes from outside, so a test can control it.

A store that has just started has less than five minutes of history. It therefore uses this span:

`effective_window = min(max(1, now - start_time), 300)`

Here `start_time` is the time of the earliest operation. The same span decides which requests to count, and it is also the divisor. The QPS is 0 before any operation. Old requests must leave the count when `now` moves on, even if no new request arrives.

In this bank the store is `KeyValueStore(clock)`, and its reports are `put_qps()` and `get_qps()`. The helper `effective_window(now, start, window)` returns the span. I chose these names.

## Examples

Example 1 comes from the source. Examples 2 and 3 are mine.

**Example 1:** Record hit(1), hit(2), hit(2), hit(3), hit(150), hit(301). The current time is 301.

| Call | Result | Hits that count |
|---|---|---|
| get_load(300) | 5 | 2, 2, 3, 150, 301 |
| get_load(200) | 2 | 150, 301 |
| get_qps(300) | 5/300, about 0.0167 | the same five hits |

The hit at time 1 is exactly 300 seconds old, so it is too old for the first call.

**Example 2:** The store's first operation is a put at time 100. Two gets follow at time 110.

| Time | effective_window | get_qps() | put_qps() |
|---|---|---|---|
| 110 | 10 | 2/10 | 0 |
| 409 | 300 | 2/300 | 0 |
| 410 | 300 | 0 | 0 |

**Example 3:** The store receives four puts at time 0.

| Time | effective_window | put_qps() |
|---|---|---|
| 0 | 1 | 4 |
| 1 | 1 | 0 |
| 1, after one more put | 1 | 1 |
| 600 | 300 | 0 |

## Constraints

- Timestamps never decrease, and several hits may share one timestamp.
- `seconds` is between 1 and 1,000,000,000.
- The system receives thousands of hits per second.
- Memory use must be reasonable both when hits are frequent and when they are rare.
- Thread safety is not needed at first. It comes back as a follow-up.
- You write and run your own tests.

## Variants

- **Variant 1, bare hit counter:** Some phone screens have no store. A candidate confirmed that the task was LeetCode 362 without changes. It asks for `hit(timestamp)` and `getHits(timestamp)`, which returns the hits of the last 300 seconds. Write `RecentHitCounter`, and then write `RecentHitCounterAlternative` with the same results in a second way. The preparation notes suggest practicing two builds.
- **Variant 2, average latency (title only):** The store reports the average latency of its calls in the window. Only the title was available, so I chose the interface. Write `LatencyWindow` with `record(timestamp, duration)` and `average(timestamp)`. Write `LatencyKeyValueStore(clock_ns)` with `put`, `get`, `average_put_ns()` and `average_get_ns()`.

The source also lists the question under the names "Key-Value Store with QPS Tracking", "Design Hit Counter" and "Design an API QPS Counter". It gives no separate rules for those names.

## Follow-ups

1. What changes if `get_load()` is called thousands of times per second?
2. How do you serve both the last five minutes and the last week?
3. What if many threads call `hit()` at once? The class `ConcurrentHitCounter(clock)` with `hit()` and `get_load()` is the coding form of this question.
4. How do you count hits across 100 servers?
5. What if the window is huge but traffic is tiny?
6. What changes when there are very many hits per second? In the bare form this comes right after the first solution.
7. What are the time and space costs of your solution, and does it stay efficient in edge cases?

The source showed follow-ups 1 to 5 as titles only, because their answer panels were closed.

## Assumptions

- **Window edges:** A window covers the times in (now - seconds, now]. A hit exactly `seconds` old does not count. Example 1 fixes this rule.
- **Current time in Part 1:** Without other information, "now" is the latest time that the counter has seen. In Example 1 that is the last hit. I also let `get_load` and `get_qps` take an optional `now`, so an idle system can age its hits out. A given `now` moves time forward for later calls.
- **Time order:** A timestamp or a `now` earlier than the latest one raises `ValueError`. Equal times are fine.
- **Bad input:** A timestamp must be an integer of at least 0. A window must be an integer from 1 to the limit. A boolean is not accepted as an integer. Anything else raises `ValueError`, and the rejected call changes nothing.
- **Largest window:** `HitCounter(max_window)` takes an optional limit, which defaults to 1,000,000,000. Asking for a wider window raises `ValueError`.
- **First second of the store:** I follow the stated formula exactly. One second after the start, the span is 1 second and covers only the current second. The operations of the first second then stop counting, as Example 3 shows. The solution explains this effect, and you should ask the interviewer about it.
- **Shared start:** Reads and writes share one `start_time`, which is the earliest put or get.
- **Missing key:** `get` returns None for a missing key, and the call still counts as a read, because the server did the work.
- **Delete:** `delete` returns whether the key was there. It counts as neither a read nor a write, and it does not set `start_time`.
- **Clock:** `clock()` returns seconds, rounded down to a whole second. If the clock steps back, the store keeps the latest second that it has seen. The clock must not be negative.
- **Latency:** A call belongs to the second in which it finished. Durations are whole numbers. The average is None when the window holds no call, because an average of nothing is not 0.
