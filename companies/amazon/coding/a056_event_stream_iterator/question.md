# a056: Chronological iterator over several event streams

**Metadata:** kind coding | topic heaps, top-k, intervals and sweep line | roles SWE | level SDE II | round onsite coding (fourth interview of a virtual loop, after a behavioral discussion) | reported Sep 2026 | mentions 1 | difficulty untagged

**Source:** a reported Amazon interview (Sep 2026). The full question page was available, but it gave only short requirements and no examples.

## Problem

You are given $k$ event streams. Inside each stream, the events already come in timestamp order. Build an iterator that walks through all the events of all the streams as one sequence in time order. Each step returns the next event.

Your iterator must meet these requirements from the source:

- It handles events that share a timestamp.
- It handles streams that run out, including streams that are empty from the start.
- It does not load all the events into memory.
- You can state its time and space complexity.

The source names no class and no methods. In this bank, write the class `EventStreamIterator`:

- `EventStreamIterator(streams)` takes a collection of streams. Each stream is any Python iterable of events, such as a list or a generator.
- An event is a tuple `(timestamp, payload)`. The timestamp is an integer, and the payload can be any object.
- The object follows the Python iterator protocol. `next(it)` returns the next event and raises `StopIteration` when every stream is exhausted.

When two events share a timestamp, the event from the stream with the smaller position in `streams` comes first. Events with the same timestamp inside one stream keep their order. The source leaves this rule open, so it is a choice made for this bank.

## Examples

The source shows no examples. All of these were written for this bank.

**Example 1:** One stream is empty, and two streams share timestamp 4.

```
streams = [
  [(1, "a1"), (4, "a2"), (9, "a3")],
  [(2, "b1"), (4, "b2")],
  [],
]
output: (1, "a1"), (2, "b1"), (4, "a2"), (4, "b2"), (9, "a3")
```

**Example 2:** Both events of stream 0 at time 5 come before the event of stream 1 at time 5.

```
streams = [
  [(5, "x"), (5, "y")],
  [(5, "z"), (6, "w")],
]
output: (5, "x"), (5, "y"), (5, "z"), (6, "w")
```

**Example 3:** `streams = []` gives an iterator that ends at once.

**Example 4:** The streams never end. Stream 0 yields `(0, "even"), (2, "even"), (4, "even"), ...` and stream 1 yields `(1, "odd"), (3, "odd"), ...`. The first four calls to `next` return the events at times 0, 1, 2 and 3.

## Constraints

The source gives no size limits. These limits were chosen for this bank:

- There can be thousands of streams, and a stream can be endless.
- At any moment, the iterator holds at most $k$ events that it has read and not yet returned.
- Creating the iterator reads no events.
- A stream can be read only once and only forward.

## Variants

The source shows no variants. This one was built for the bank from a remark in the source, which says that a live feed needs an extra guarantee about its progress.

1. **Live feeds:** Events are now pushed to you, and a quiet stream may still send an older event later. Write `LiveEventMerger(stream_count)`. Streams are numbered from 0 to `stream_count - 1`.
   - `push(stream, event)` adds the next event of one stream.
   - `advance(stream, timestamp)` is a promise that no later event of this stream has a smaller timestamp than `timestamp`. An event with exactly that timestamp may still come.
   - `close(stream)` says that the stream sends no more events.
   - `pop_ready()` removes and returns, as a list, every event whose place in the final order is already certain. The final order uses the same tie rule as the base problem.

   Example with two streams:

   ```
   push(0, (3, "a"))    pop_ready() -> []            stream 1 might still send time 1
   advance(1, 3)        pop_ready() -> [(3, "a")]    a tie goes to stream 0
   push(1, (5, "b"))    pop_ready() -> []            stream 0 might still send time 4 or 5
   close(0)             pop_ready() -> [(5, "b")]
   ```

## Follow-ups

The source lists no separate follow-ups. The first one comes from its remark about live feeds, and the others were added for this bank as likely next questions.

1. The streams are live network feeds, and one of them is silent. When is it safe to return an event?
2. One stream fails in the middle. What should the iterator do?
3. There are 100,000 sorted files, and the system cannot open them all at once. What changes?
4. One stream often supplies thousands of events in a row. Can you do less work?
5. A stream is only nearly sorted, and an event can be late by at most $d$ time units. How do you adapt?
6. The same event can appear in more than one stream. How do you return it once?
7. The process restarts. How does the iterator continue from where it stopped?
8. How would you offer `has_next()` and `peek()` in a language such as Java?

## Assumptions

- **Tie between streams:** The stream with the smaller position goes first. Payloads are never compared, so they need no order.
- **Tie inside a stream:** The original order stays.
- **Stream order:** Each stream is non-decreasing, so equal neighbors are valid. When a timestamp is smaller than the one before it in the same stream, the iterator raises `ValueError`. It raises the error when it needs that event, and every event returned before then is still correct.
- **Valid events:** An event is a tuple of length 2 whose timestamp is an integer. A boolean or a float timestamp raises `ValueError`. Negative timestamps are valid.
- **Returned object:** The iterator returns the same tuple object that the stream supplied.
- **After the end:** Every later call to `next` raises `StopIteration` again.
- **Errors:** An error from a stream reaches the caller unchanged. The iterator then stays failed, and each later call raises the same error. This includes an interrupt such as `KeyboardInterrupt` during a read. An event that was already read safely and is due first is returned before the failing read happens.
- **Live feeds, promises:** A pushed event also acts as a promise for its own timestamp. A push below the current promise raises `ValueError` and changes nothing. An `advance` below the current promise is allowed and has no effect.
- **Live feeds, closing:** A push or an `advance` on a closed stream raises `ValueError`. A second `close` has no effect. Events that were pushed before the close are still returned.
- **Live feeds, no news:** A stream that has sent no event and no promise may still send any timestamp, so nothing from the other streams is certain.
- **Live feeds, labels:** `stream_count` is an integer that is 1 or larger. A stream number that is negative, too large, or not an integer raises `ValueError`.
- **Threads:** One thread uses each object.
