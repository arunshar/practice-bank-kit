# s051 solution: Minimum and maximum per fixed time bucket

Only a one-sentence summary of this question was available. The first step in the interview is therefore to agree on the rules.

**Clarifying questions:**

1. Does each event carry a value, or do I report the earliest and latest timestamp? I assume that it carries a value.
2. Do events arrive in time order? The base answer works for any order. Order would let me use constant memory.
3. Do buckets align to time 0 or to the first event? I assume time 0.
4. Does an event on a boundary go to the later bucket? I assume yes, so a bucket is `[s, s + width)`.
5. Should empty buckets appear in the output? I assume no.
6. The title mentions sliding windows and sessions. Are fixed buckets really what you want? I would confirm this before I write code.

**Brute force:**

List the $B$ distinct buckets, and scan all $N$ events once for each bucket. This takes $O(N \cdot B)$ time, which is $O(N^2)$ when each event has its own bucket. It also reads the input many times, which a stream does not allow. Sorting by time first takes $O(N \log N)$ time and stores every event.

**Optimal approach:**

The timestamp alone tells us the bucket. Its start is $\lfloor t / w \rfloor \cdot w$ for width $w$, so no search or sort is needed.

A bucket also needs only two numbers. When a new value $v$ arrives, the new minimum is $\min(\text{old minimum}, v)$, and the maximum works the same way. The older values in the bucket can be forgotten.

Keep a hash map from bucket start to `(minimum, maximum)`. For each event, compute the start and widen the stored pair. The first event of a bucket stores `(v, v)`, so no starting value such as 0 is needed.

Example 1 runs like this with width 10.

| Event | Start | Pair after the event |
|---|---|---|
| (1, 5) | 0 | (5, 5) |
| (3, 2) | 0 | (2, 5) |
| (9, 8) | 0 | (2, 8) |
| (10, 4) | 10 | (4, 4) |
| (12, 7) | 10 | (4, 7) |
| (25, 1) | 20 | (1, 1) |

**Why it is optimal:**

A correct algorithm must read every value. Suppose that it skips the value of one event. Changing that value to something smaller than all the others changes the right answer, but the algorithm would give the same output. So the time is $\Omega(N)$, and the hash map matches it in expectation.

The output holds $B$ pairs, so storing the full result needs $\Theta(B)$ space. With ordered events, variant 1 hands each pair to the caller and keeps only one.

**Complexity:**

$N$ is the number of events and $B$ is the number of non-empty buckets.

| Function | Time | Extra space |
|---|---|---|
| `bucket_min_max` | $O(N)$ expected | $O(B)$ |
| `stream_bucket_min_max` | $O(N)$ | $O(1)$ |
| `bucket_min_max_with_gaps` | $O(N + S)$ expected, where $S$ is the number of buckets in the span | $O(S)$ |
| `bucket_time_range` | $O(N)$ expected | $O(B)$ |
| `LateBucketAggregator` | $O(N + B \log K)$ expected, where $K$ is the largest number of open buckets | $O(K)$ |
| `sliding_min_max` | $O(N)$ | $O(M)$ for the $M$ events in the largest window, plus the output |
| `session_min_max` | $O(N)$ | $O(1)$ plus the output |
| `merge_bucket_maps` | expected time linear in the total size of the parts | $O(B)$ |

**Variants:**

1. **Ordered, unbounded stream:** Once an event of a later bucket arrives, no earlier bucket can change. Keep one current bucket, yield it when the start changes, and yield the last one at the end of the input. A quiet stream delays the last bucket, so a live system also needs a timer.
2. **Empty buckets:** Build the map, then walk from the smallest start to the largest in steps of `width`. The cost depends on the time span, so two events that are years apart can create a huge list. Agree on a limit first.
3. **No values:** Use the timestamp as the value. With ordered events, the answer is simply the first and last timestamp of each bucket.
4. **Late events:** Keep several open buckets and a watermark, which is the largest timestamp seen minus the allowed lateness. A bucket closes when its end is at or before the watermark. A min-heap of open starts gives the next bucket to close. Open starts lie in a time range of length `width + allowed_lateness`, so $K \le \lceil \text{allowed\_lateness} / \text{width} \rceil + 1$ after each call. During a call, one extra bucket may be present before the closing step.
5. **Sliding window:** One pair per window is not enough, because the minimum can leave the window. Keep two deques of candidates. An older value leaves the minimum deque when a newer value is less than or equal to it, because the newer one stays in the window longer. Each event enters and leaves each deque at most once, so the total time is $O(N)$.
6. **Sessions:** Compare each event with the last time of the current session. Extend the session when the difference is at most `gap`, and start a new one otherwise. A session has no fixed length, so its start cannot be computed from one timestamp.
7. **Several machines:** Take the smaller minimum and the larger maximum for each start. This works because minimum and maximum are associative and commutative.

**Follow-ups:**

1. **The stream never ends:** With ordered events, one open bucket is enough. With bounded lateness, I keep the few buckets that the watermark leaves open. With no bound on lateness, any bucket may still change, so finished buckets must go to durable storage that accepts updates.
2. **Late events:** I set an allowed lateness from the measured delay and close buckets by watermark. A larger value gives more complete results, but it delays them. I count dropped events and expose that number. If drops matter, I send them to a side output and publish corrections.
3. **Too much volume for one machine:** Each worker aggregates its own share into partial pairs. The partial pairs are then sent to a reducer that is chosen by series and bucket start. This sends far less data than the raw events, and a busy bucket does not overload one worker. A repeated event does not change a minimum or maximum, so at-least-once delivery is safe while the bucket is open.
4. **Average or median:** For an average, I keep a sum and a count and divide at the end. Averages of averages are wrong when counts differ. A repeated event also changes the sum, so I need deduplication. An exact median generally needs the values of the bucket, so at scale I would use a mergeable quantile sketch and state its error.
5. **The last `width` seconds:** This is the sliding window in variant 5. If a small error at the old edge is acceptable, I can keep small fixed buckets and combine the recent ones.
6. **Several widths:** I aggregate the raw events at the smallest width. An hour is a whole number of minutes, so I build each hour pair from 60 minute pairs. This works only when the larger width is a multiple of the smaller one and both share the same alignment.

**Pitfalls:**

- Integer division rounds toward zero in C++, Java and C#. There, time -1 with width 10 would land in bucket 0. Python's `//` rounds down, so it gives -10. In C#, adjust the quotient when the remainder is negative.
- Starting the minimum or maximum at 0 gives wrong answers when all values are positive or all are negative.
- The last bucket is easy to forget in the streaming version, because no later event closes it.
- NaN makes every comparison false, so the result would depend on arrival order. The code rejects it.
- Float timestamps can fall into the wrong bucket. For example, `0.3 // 0.1` is `2.0` in Python. Use integer milliseconds.
- A sort of the buckets costs $O(B \log B)$. The base answer returns a dictionary, so it stays within $O(N)$.

**How to say it in the interview:**

1. "I want to confirm the rules first. Buckets are half-open, they align to time 0, and each event has a value. Can events be out of order?"
2. "The simple way scans all events for each bucket, which is $O(N \cdot B)$ and needs many passes."
3. "The timestamp gives the bucket directly by floor division, and a bucket needs only its current minimum and maximum. So I keep a hash map and update one pair per event."
4. "That is one pass, $O(N)$ expected time and $O(B)$ space. Every value must be read, so linear time is the best we can do."
5. "I will test a boundary event, a negative timestamp, an empty stream and a bucket with one event."
6. "If events are ordered, I can emit each bucket when the next one begins and use constant memory. For late events, I would add a watermark."
