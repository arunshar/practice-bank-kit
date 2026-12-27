# m024: Tally service: record events and count a time range

**Metadata:** kind coding | topic two pointers and sliding window | difficulty medium | roles SWE | level E6 (named for the rolling variant only) | round phone screen | reported Jul 2026 and Oct 2026 | mentions 2

**Source:** a reported Meta interview (Jul 2026 and Oct 2026). The source gives a short statement, one variant with one example, and notes. It gives no numeric limits and no approach.

## Problem

Build a class `TallyService` that records events and answers questions about how many happened in a period.

- `bump(timestamp)` records one event at that time.
- `query(start_time, end_time)` returns how many recorded events fall in the range. Both ends belong to the range.

Many threads call both methods at the same time, so the class must stay correct and should stay fast.

The first version may keep every event. The interviewer then adds two demands. The service must use a limited amount of memory, and range queries must become faster. The public methods must keep their meaning.

The prompt leaves several points open: the unit of time, how far back the service must remember, what happens to late events, how the threads behave, and how fresh a read must be. Ask about them before you code.

## Examples

These two rows come from the source and belong to the rolling variant below. The source lists events at 1:01, 1:02 and 1:15.

| Query time | Result | Reason |
|---|---|---|
| 1:10 | 2 | The 1:15 event is later than the query, so it does not count. |
| 2:05 | 1 | The source says only that the expired events are dropped. The value 1 is my reading, because 1:15 is still inside the last 60 minutes. |

All of the following examples are mine. After `bump` at 10, 20, 20 and 30, `TallyService` gives:

| Call | Result | Reason |
|---|---|---|
| `query(10, 30)` | 4 | Events exactly at both ends count. |
| `query(20, 20)` | 2 | Two events share one timestamp. |
| `query(11, 29)` | 2 | Only the events at 20 are inside. |
| `query(21, 29)` | 0 | No event is inside. |
| `query(30, 10)` | `ValueError` | The start is after the end. |

If `bump(15)` arrives now, `query(10, 19)` returns 2, because events may arrive late.

## Constraints

- The source gives no size limits. I use up to $10^5$ events as a working size for the first version.
- For the version with limited memory, the number of stored values must not grow with the number of events.
- The rolling variant has a stated limit from the interviewer: $O(1)$ time, $O(1)$ space, and no stack.

## Variants

The demands in variants 1, 2 and 3 come from the source. The class names for variants 1 and 2, the constructor arguments and the exact contracts are mine.

1. **Limited memory and faster queries:** Write `BoundedTallyService(bucket_seconds, bucket_count)` with the same two methods. Time is divided into buckets of `bucket_seconds` seconds. The service remembers `bucket_count` consecutive buckets that end at the newest bucket with an event. Add `oldest_retained_time()`, which returns the first second that the service still remembers, or `None` before the first event.

   My example uses `bucket_seconds = 10` and `bucket_count = 3`. After events at 5, 12, 19 and 25, `query(0, 29)` returns 4 and `query(15, 15)` returns 2, because the whole bucket from 10 to 19 counts. After an event at 30, `query(0, 9)` returns 0. A late event at 9 is ignored, and a late event at 10 is counted.
2. **Many writers at once:** Write `ConcurrentTallyService(bucket_seconds, bucket_count, parallelism)`. It gives the same answers as variant 1, but writers should rarely wait for each other.
3. **Rolling 60 minutes (E6 phone screen):** Write `CounterService(clock, max_skew_minutes)`. `bump()` records one event now, and events are grouped by minute. `query()` takes no range and returns the number of events in the last 60 minutes, with an accuracy of one minute. Expired minutes disappear as time moves on. This was the second problem of the screen, after a problem on matching a word with its abbreviation.

## Follow-ups

These come from the source:

1. How do you make the service thread-safe and fast under high concurrency? Say exactly what each lock protects, and say what happens as the write rate grows.
2. How do you limit memory?
3. How do you make a range query faster than a scan of all events?
4. In the rolling variant, do timestamps arrive in order? What changes when they do not?

These are mine:

5. What does one event with a wrong timestamp far in the future do to your service?
6. How would you run this service on many machines?

## Assumptions

- **Time unit:** Times are integer seconds, 0 or more. A negative value, a non-integer or a boolean raises `ValueError`.
- **Range ends:** Both ends count, so `query(t, t)` returns the events at exactly `t`. A start after the end raises `ValueError`.
- **Order:** Events may arrive in any order. Equal timestamps are separate events.
- **Bucket rule:** In variants 1 and 2, a query counts every retained bucket that it touches, in full. With `bucket_seconds = 1` the count is exact for the remembered period.
- **Memory rule:** Let the newest bucket with an event have number `n`. Buckets `n - bucket_count + 1` to `n` are remembered. An event in an older bucket is ignored without an error.
- **Old queries:** A range that reaches back before the remembered period counts only the remembered part. `oldest_retained_time()` lets the caller detect that case.
- **Read freshness:** A query counts every remembered event whose `bump` returned before the query started. An event that is being recorded during the query may or may not count.
- **Rolling window:** Second `s` belongs to minute `s // 60`. A query in minute `m` counts minutes `m - 59` to `m`. An event at 1:05:59 counts at 2:04:59 and no longer counts at 2:05:00.
- **Clock:** `CounterService` reads the time from `clock`, a function that returns integer seconds. The default is the system clock.
- **Clock that moves back:** A query may be up to `max_skew_minutes` (60 by default) behind the newest event. A query that is further behind raises `ValueError`. Events that no allowed query could count are ignored.
