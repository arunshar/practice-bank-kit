# a056: solution

**Clarifying questions:**

- Which event comes first when two timestamps are equal? The source leaves this open. I use the position of the stream, and I keep the order inside each stream.
- Can I pull the next event from a stream when I want it, and does the stream tell me when it ends? I assume yes. A live feed breaks this assumption, and the variant handles it.
- What should happen when a stream is not sorted? I raise an error, because the output can no longer be in time order.
- Which interface do you want? I use the Python iterator protocol, so `next` raises `StopIteration` at the end.
- How many streams are there, and can they all be open at once? I assume that one event per stream fits in memory.

**Notation:** $k$ is the number of streams, and $N$ is the number of events returned.

**Brute force:** Put all the events in one list and sort it. This takes $O(k + N \log N)$ time and $O(k + N)$ memory. It breaks the memory rule, and it never finishes on an endless stream. A better baseline keeps only the next event of each stream and scans all $k$ of them on every step. It needs $O(k)$ memory, but it takes $O(k + Nk)$ time.

**Optimal approach:** Call the next unread event of a stream its head. A stream is sorted, so its head is its earliest remaining event. The earliest event overall must therefore be one of the heads.

A min-heap holds one entry per stream that still has events. The entry is `(timestamp, stream index, event)`.

1. On the first call, read one event from every stream and build the heap. A stream that is empty adds no entry.
2. On each call, pop the smallest entry and return its event.
3. Read one replacement from the same stream only. If that stream has ended, the heap gets smaller.

The stream index does two jobs. It applies the tie rule, and it stops Python from comparing payloads. Each stream has at most one entry, so two entries never share an index and the comparison ends there.

The order inside a stream is safe too. The second of two equal events enters the heap only after the first one has left.

The code does step 3 at the start of the next call. The event that is already known is then returned at once, even when the next read is slow or fails.

Here is Example 1. The first heads are `(1, "a1")` from stream 0 and `(2, "b1")` from stream 1, and stream 2 adds nothing.

| Call | Heads as (time, stream) | Returned |
|---|---|---|
| 1 | (1, 0), (2, 1) | `(1, "a1")` |
| 2 | (4, 0), (2, 1) | `(2, "b1")` |
| 3 | (4, 0), (4, 1) | `(4, "a2")`, because stream 0 wins the tie |
| 4 | (9, 0), (4, 1) | `(4, "b2")` |
| 5 | (9, 0) | `(9, "a3")` |

**Why it is optimal:** Two arguments cover time and memory.

- **Time:** Consider algorithms that learn the order only by comparing timestamps. Suppose that all timestamps differ and that each stream has $N/k$ events. The number of possible merged orders is the multinomial $N!/((N/k)!)^k$. This is the largest of at most $(N+1)^{k-1}$ multinomials that add up to $k^N$, so it is at least $k^N/(N+1)^{k-1}$. Each comparison has two results, so some input needs at least $N \log_2 k - (k-1)\log_2(N+1)$ comparisons. When the streams are long compared with $k$, the first term dominates and the bound is $\Omega(N \log k)$. The heap matches it.
- **Memory:** Before the first event is returned, the iterator must look at the head of every nonempty stream, because an unread head could be the earliest event. A stream can be read only once. The other $k - 1$ heads therefore have to be stored, so $\Omega(k)$ memory is needed.

**Complexity:**

| Version | Time | Extra memory |
|---|---|---|
| Sort everything | $O(k + N \log N)$ | $O(k + N)$ |
| Scan all heads | $O(k + Nk)$ | $O(k)$ |
| `EventStreamIterator` | $O(k + N \log(k+1))$ | $O(k)$ |

Building the heap takes $O(k)$ time, and each event costs one pop and at most one push. The $+1$ keeps the formula correct for a single stream. These bounds leave out the time that the streams need to produce events, and the memory of a caller that keeps the output.

**Variants:**

1. **Live feeds:** `LiveEventMerger` cannot ask a stream for its next event, so an empty queue has two meanings. The stream may be finished, or it may only be quiet.
   - Each stream gets a frontier, which is the earliest timestamp that it can still add to the output. For a stream with waiting events, the frontier is its first waiting event. For a quiet stream, the frontier is its latest promise. A closed stream with no waiting events has no frontier and leaves the heap.
   - The smallest `(frontier, stream index)` pair decides. If that stream has a waiting event, no other stream can come before it, and the event is returned. If that stream is quiet, it could still send the next event, and nothing more is certain.
   - The index settles an equal promise correctly. A promise of 3 from stream 1 does not hold back an event at time 3 from stream 0. The same promise from stream 0 does hold back stream 1.
   - A frontier never falls. A heap entry can therefore be left alone when it becomes outdated, because it is only too small. `pop_ready` corrects it when it reaches the top. At least one push, promise or returned event pays for each correction, so every operation costs $O(\log(k+1))$ amortized time.
   - Memory is $O(k + W)$, where $W$ is the number of waiting events. One silent stream can make $W$ grow without limit, so a real system needs follow-up 1.

**Follow-ups:**

1. **When is it safe to return an event from live feeds?** It is safe when every other stream has shown that it cannot send anything that sorts earlier. A stream shows this with a later event, a promise about its progress (often called a watermark), or a close. If a feed is silent and sends no promises, there is a choice to make. We can wait, which keeps the order but adds delay and memory. We can also stop waiting after a time limit, which keeps the output moving but allows late events. I would ask the feeds to send regular progress messages, and I would slow the fast senders when their queues are full.
2. **What if one stream fails in the middle?** The default is to raise the error and stay failed. The missing stream might hold an earlier event, so going on would break the order without a warning. Python has a trap here. A generator that raised an error looks exhausted on the next read, so a careless retry silently drops the rest of that stream. If the product prefers partial results, the caller should choose that openly, and the output should say which stream is missing.
3. **What if there are 100,000 files and they cannot all be open?** Merge in passes. Merge groups of $f$ files into longer sorted files, and repeat until one group is left. There are about $\log_f k$ passes, and each pass reads and writes all the data once. Read each file in blocks, because one disk read per event is too slow. The memory is then about $f$ blocks. Each group must hold neighboring files, and the group order must be kept, so that the tie rule still holds.
4. **Can you do less work when one stream supplies long runs?** Yes. After returning an event, read the next one from the same stream and compare it with the smallest other head. If it still sorts first, return it without a heap operation. This makes one comparison per event during a run. `heapq.heapreplace` is another small gain, because it does the pop and the push with one pass through the heap. The worst case stays $O(\log k)$ per event.
5. **What if events can be late by at most $d$ time units?** Put a small reorder buffer in front of each stream. The buffer is a min-heap ordered by timestamp and arrival number. If the largest timestamp read so far is $T$, no later event can be earlier than $T - d$. Every buffered event with a timestamp below $T - d$ is then safe to pass on. An event at exactly $T - d$ is also safe, because a later event with the same timestamp has a higher arrival number. The memory is the number of events inside a window of length $d$. An event that is later than $d$ needs a policy, such as dropping it and counting it.
6. **How do you return a duplicate only once?** Ask for an event id first, because equal timestamps do not mean equal events. If copies carry the same timestamp, they come out during the same timestamp. A set of the ids seen at the current timestamp is enough, and it is cleared when the time moves on. If copies can have different timestamps, keep the ids for a limited time window and accept that older copies can pass.
7. **How does the iterator continue after a restart?** Save the position of each stream that covers the last event that was handled downstream. Heads that were read but not returned must not count as handled. After a restart, open each stream at its saved position and build the heap again. The tie rule is fixed, so the output continues in the same order. If the position and the output are not saved together, some events may be repeated, and the consumer must accept repeats.
8. **How do `has_next()` and `peek()` work?** Both first make sure that the pending refill is done. Then `has_next()` checks whether the heap is empty, and `peek()` returns the event at the top without removing it. Calling either one many times must not read more events. The cost is that `has_next()` can block on a slow stream.

Python's `heapq.merge(*streams, key=lambda event: event[0])` gives the same order for sorted inputs. I would mention it and then write the heap by hand, because the heap is the point of the question. It does not check that the streams are sorted.

**Pitfalls:**

- Entries of the form `(timestamp, event)` make Python compare payloads on a tie. This raises `TypeError` for dictionaries, or it orders the ties by payload.
- Calling `list(stream)` breaks the memory rule and hangs on an endless stream.
- Reading a replacement from every stream, and not only from the one that was popped, makes the buffer grow.
- Testing `if event:` or using `None` as the end marker confuses a bad event with the end of a stream. A private sentinel object avoids this.
- An empty stream must not put an entry in the heap.
- Reading the replacement before returning can lose the popped event when that read fails.
- In the live version, treating a quiet stream as a finished one produces events out of order.

**How to say it in the interview:**

1. "I want to confirm the tie rule and that I can pull from each stream. I will order ties by stream position and keep the order inside a stream."
2. "Sorting everything needs memory for all events. Each stream is sorted, so the next event overall must be the head of some stream."
3. "I keep one head per stream in a min-heap. The key is the timestamp and then the stream index, so payloads are never compared."
4. "Each call pops the smallest head and later refills from that same stream. An ended stream adds nothing, so the heap shrinks."
5. "The time is $O(k + N \log(k+1))$ and the memory is $O(k)$. I will trace a tie, an empty stream and the end of the last stream by hand."
6. "This assumes that a stream answers when I ask. For live feeds, I would need a promise about progress before I return an event."
