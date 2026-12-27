# s051: Minimum and maximum per fixed time bucket in an event stream

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** Azure phone screen (45 min) | **Reported month:** untagged | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported Microsoft interview (month untagged). Only a title and a one-sentence summary were available. The summary asks for the minimum and maximum of each fixed-width time bucket in one $O(N)$ pass. The function names, exact rules, examples, variants and follow-ups in this file were written for this bank. The Assumptions section lists each choice.

## Problem

You receive a stream of events. Each event is a pair `(timestamp, value)`, where the timestamp is an integer. You also receive a positive integer `width`.

Time is cut into buckets of equal length. The bucket that starts at `s` covers every timestamp `t` with `s <= t < s + width`, and each start `s` is a multiple of `width`.

Write `bucket_min_max(events, width)`. It returns a dictionary that maps the start of each non-empty bucket to the pair `(minimum, maximum)` of the values in that bucket.

You may read the stream only once, and the total time must be $O(N)$ for $N$ events. The events may arrive in any time order.

## Examples

The source shows no example. All examples in this file were written for this bank.

**Example 1:** `width = 10`

| Input events | Output |
|---|---|
| `(1, 5), (3, 2), (9, 8), (10, 4), (12, 7), (25, 1)` | `{0: (2, 8), 10: (4, 7), 20: (1, 1)}` |

The event at time 9 is in bucket 0, and the event at time 10 is in bucket 10.

**Example 2:** The events are out of order, and `width = 5`. The input `(12, 3), (2, 9), (11, -4), (4, 9)` gives `{10: (-4, 3), 0: (9, 9)}`.

**Example 3:** Timestamps can be negative. With `width = 10`, the input `(-1, 6), (0, 2), (-10, 1), (-11, 3)` gives `{-10: (1, 6), 0: (2, 2), -20: (3, 3)}`.

**Example 4:** An empty stream gives `{}`.

## Constraints

- The stream can be read once, and the total time is $O(N)$.
- The source gives no limits on the number of events, the timestamps, the values or the width.
- The tests use up to 200,000 events.

## Variants

The source gives no variants. The first four settle points that its summary leaves open. The next two cover the other words in the reported title, which mentions sliding windows and sessions.

1. **Events in time order, unbounded stream:** `stream_bucket_min_max(events, width)` returns an iterator of `(start, minimum, maximum)`. It must report a bucket as soon as the first event of a later bucket arrives, and it must report the last bucket when the input ends. Memory must not grow with the length of the stream.
   - Example 1 gives `(0, 2, 8)`, `(10, 4, 7)` and `(20, 1, 1)`.
2. **Empty buckets reported:** `bucket_min_max_with_gaps(events, width)` returns a list of `(start, pair)` in rising order. It covers every bucket from the earliest non-empty one to the latest. The pair is `None` for an empty bucket.
   - With `width = 10`, the input `(35, 2), (5, 1)` gives `[(0, (1, 1)), (10, None), (20, None), (30, (2, 2))]`.
3. **Events without values:** `bucket_time_range(timestamps, width)` maps each bucket start to its earliest and latest timestamp. The source says only "events", so this reading is possible.
   - With `width = 10`, the input `3, 14, 8, 11` gives `{0: (3, 8), 10: (11, 14)}`.
4. **Late events:** `LateBucketAggregator(width, allowed_lateness)` accepts slightly late events and still reports each bucket once.
   - Let `W` be the largest timestamp seen so far minus `allowed_lateness`. The bucket at `s` closes when `s + width <= W`.
   - `add(timestamp, value)` returns the list of `(start, minimum, maximum)` that this event closes, in rising order of start. An event whose own bucket is already closed is dropped.
   - `dropped` holds the number of dropped events. `flush()` returns the buckets that are still open and ends the stream.
   - With `width = 10` and `allowed_lateness = 5`, add `(3, 1)`, `(12, 7)` and `(8, 9)`. Nothing closes. Then `(15, 2)` closes `(0, 1, 9)`. Next, `(9, 100)` is dropped, and `flush()` returns `[(10, 2, 7)]`.
5. **Sliding window:** `sliding_min_max(events, width)` takes events in time order. For each event at time `t`, it returns the pair for all events so far whose timestamp is in `(t - width, t]`.
   - With `width = 5`, the input `(1, 4), (3, 9), (6, 5), (8, 1)` gives `[(4, 4), (4, 9), (5, 9), (1, 5)]`.
6. **Sessions:** `session_min_max(events, gap)` takes events in time order. A new session starts when an event comes more than `gap` after the previous event. It returns a list of `(first_time, last_time, minimum, maximum)`.
   - With `gap = 5`, the input `(1, 4), (6, 9), (12, 5)` gives `[(1, 6, 4, 9), (12, 12, 5, 5)]`.
7. **Partial results from several machines:** `merge_bucket_maps(parts)` takes several outputs of `bucket_min_max` with the same width, and it returns the output for all their events together.

## Follow-ups

The source shows no follow-up questions. These are likely ones, added for this bank.

1. The stream never ends. How much memory do you need?
2. How do you handle events that arrive late?
3. The volume is too large for one machine. How do you split the work?
4. What changes if the interviewer wants the average or the median per bucket?
5. What changes when each query covers the last `width` seconds?
6. How do you serve several bucket widths, such as one minute and one hour?

## Assumptions

- **Values:** Each event carries a number. The source says only that events have timestamps, so variant 3 covers the other reading.
- **Bucket alignment:** Buckets align to time 0. They do not align to the first event.
- **Boundary rule:** A bucket includes its start and excludes its end. An event at exactly `s + width` belongs to the next bucket.
- **Arrival order:** The base problem accepts any order. Variants 1, 5 and 6 need timestamps that never decrease, and they raise `ValueError` when time goes backward. Equal timestamps are fine.
- **Output order:** The base dictionary promises no order.
- **Empty buckets:** The base output leaves them out. Variant 2 reports them.
- **Sliding boundary:** An event exactly `width` older than the current one is outside the window. Events with equal timestamps are handled in arrival order, so an event does not see a later arrival with the same time.
- **Session boundary:** A gap of exactly `gap` stays in the same session. A `gap` of 0 is allowed, and then only equal timestamps share a session.
- **Late event rule:** An event older than `W` is still accepted while its own bucket is open.
- **Numbers:** Timestamps, `width`, `gap` and `allowed_lateness` must be integers, and `bool` is not accepted. Values may be integers or floats, and infinity is allowed.
- **Invalid input:** A `width` below 1, a negative `gap`, a negative `allowed_lateness`, a timestamp that is not an integer, or a value that is NaN or not a number raises `ValueError`. Variant 1 checks `width` at the call and checks each event when it reads it.
- **Rejected calls:** An `add` call that raises an error leaves the aggregator unchanged. Any `add` or `flush` after `flush` raises `ValueError`.
