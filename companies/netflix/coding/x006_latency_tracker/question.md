# x006: Thread-safe latency tracker with a P99 query

- **Kind:** coding
- **Topic:** two pointers and sliding window
- **Roles:** Software Engineer, Infra and Data Platform
- **Level:** not stated
- **Round:** technical phone screen
- **Reported month:** Apr 2026
- **Mentions:** 3
- **Source:** a reported Netflix interview (Apr 2026)

## Problem

A service measures how long each request takes, and many of its threads report to one shared object. Build that object. It has two methods, given here with their reported signatures and their Python names.

| Reported signature | Python name | Task |
|---|---|---|
| `setLatency(long timestamp, double latency)` | `set_latency(timestamp, latency)` | Record one sample. |
| `getP99Latency(long windowSize)` | `get_p99_latency(window_size)` | Return the 99th percentile over the most recent `window_size` units of time. |

**P99 rule:** Put the $N$ latencies of the window in ascending order. The answer is the one at position $\lceil 0.99 N \rceil$, where positions start at 1.

**Empty window:** The method returns a value that you agree on with the interviewer, such as 0.0 or NaN.

**Threads:** Several threads may run either method at the same moment, in any mix. No call may raise because of another call, and every answer must be consistent.

**Memory:** The object runs for a long time, so it must drop samples that no window can reach any more.

In Python, write `LatencyTracker(retention, clock=None, empty_value=nan)`. The Assumptions section explains these three arguments. The report says that no language was required.

## Examples

**Example 1 (from the source):** The source gives the calls and says that the window covers `[now - 20, now]`. It prints no number. The answer 30.0 is mine. It takes `now` as 1010, so $N = 3$ and the position is $\lceil 2.97 \rceil = 3$.

```text
set_latency(1000, 10.0)
set_latency(1005, 20.0)
set_latency(1010, 30.0)
get_p99_latency(20)  -> 30.0
```

**Example 2 (mine, window edge):** The start of the window is included.

```text
set_latency(89, 500.0)
set_latency(90, 400.0)
set_latency(100, 1.0)
get_p99_latency(9)   -> 1.0
get_p99_latency(10)  -> 400.0
get_p99_latency(11)  -> 500.0
```

**Example 3 (mine, position rule):** All samples share one timestamp, and the latencies are 1, 2, ..., N.

| N | 1 | 99 | 100 | 101 | 200 | 201 |
|---|---|---|---|---|---|---|
| P99 | 1 | 99 | 99 | 100 | 198 | 199 |

**Test scenarios (from the source):** It suggests an empty window, a single sample, several samples that check the position rule, old samples that must be left out, and threads that read and write together.

## Constraints

The source gives no numeric limits. It states these requirements.

- Reads and writes must both work under high concurrency.
- Memory must stay under control as data arrives, so old samples must go.
- A timestamp is an integer, and a latency is a double.

## Variants

1. **Other percentiles (from the source):** The trend guide lists P90 beside P99. Add `get_percentile_latency(window_size, percentile)` for any percentile in (0, 100], including 99.9.
2. **Mostly writes (mine, based on a commenter's question):** Write `WriteHeavyLatencyTracker(retention, writers=8, ...)` with the same answers. `writers` is the number of threads that are expected to write at once. Writers on different threads should rarely wait for each other.
3. **Fixed memory (mine):** Write `ApproxLatencyTracker(retention, bucket_width=1, relative_error=0.01, ...)`. Its memory must not depend on the number of samples. The answer may be off by the given relative error, and a query covers every whole time bucket that its window touches.

## Follow-ups

The report itself lists no follow-up. A commenter raised the first two, and the rest are mine.

1. Is your design tuned for reads or for writes? How would the other choice look?
2. Would you use a `ReadWriteLock` or a `ReentrantLock` in Java, and why?
3. What changes when samples arrive out of order, or when one timestamp is far in the future?
4. The service handles one million samples per second. What do you change?
5. One hundred servers each run a tracker. How do you get the P99 of the whole fleet?
6. How do you test that the class is thread-safe?

## Assumptions

- **Meaning of now:** The source says that this must be clarified. By default, `now` is the largest timestamp recorded so far, so the results are repeatable. A caller may pass `clock`, and then `now` is the largest value that the clock has returned. The write-heavy version may call the clock from several threads at once.
- **Window edges:** The window is `[now - window_size, now]` with both ends included. A window of size 0 holds the samples stamped exactly `now`.
- **Retention:** Each query brings its own window size, so the object needs a limit to know what it may drop. `retention` is the largest legal window, and a larger one raises `ValueError`. A sample at exactly `now - retention` is kept.
- **Order of arrival:** Samples may arrive in any timestamp order. A sample older than `now - retention` is ignored without an error.
- **Samples ahead of the clock:** They are stored, and they count once the clock reaches them.
- **Ties:** Equal latencies are separate samples, and each one takes its own position.
- **Empty window:** The default answer is NaN, because 0.0 looks like a very fast service. `empty_value` changes it.
- **Validation:** Timestamps, windows and the retention must be integers, and the last two must not be negative. A latency must be finite and at least 0, and an int too large for a double is not finite. Anything else raises `ValueError` and stores nothing.
- **Memory checks:** The tests read how much each object holds. `sample_count()` returns the number of samples held by `LatencyTracker` or `WriteHeavyLatencyTracker`. `stored_count()` returns the number of entries held by `ApproxLatencyTracker`.
- **Percentile as a float:** 99.9 means exactly 999/10.
- **Approximate version:** It uses the largest recorded timestamp as `now`. It ignores a sample only when the whole bucket is older than `now - retention`. It rejects a relative error below `MIN_RELATIVE_ERROR` ($10^{-6}$) and a latency above `MAX_TRACKABLE_LATENCY` ($10^{12}$). It reports a percentile below `MIN_TRACKABLE_LATENCY` ($10^{-9}$) as 0.0.
- **Source gaps:** The hint and test case panels were closed in the source pages, and the solution panel was empty.
