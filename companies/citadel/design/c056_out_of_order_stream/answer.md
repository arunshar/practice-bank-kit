# c056 answer: Data stream whose items arrive out of order

**Core idea:** Hold each early item in a buffer until you have a reason to believe that nothing before it is still coming. That reason depends on the data. Gapless sequence numbers prove what is missing. Event times prove nothing, so you need a watermark, which is a moving estimate that no earlier item is still on its way. Every design choice trades latency against completeness.

**How to lead the round:** Spend about 5 minutes on scope, 5 on scale and interface, 10 on the core design, 15 on two deep dives, and 5 on failures and a summary. State a choice, give its cost, and then move on. The candidate in the report was told twice to drive the session.

## **Clarify:**

Ask these questions, and propose a default for each one.

1. **What does "in order" mean here?** Default: order by sequence number within a source, or by event time within an instrument.
2. **Do items carry a gapless sequence number?** This decides the algorithm, so ask it early. Default: the exchange feeds do, and the derived events carry only an event time.
3. **What does the consumer do?** An order book needs every message in exact order. A one-second volume bar can accept a later correction.
4. **How late can an item be, and what does waiting cost?** Default: 200 ms covers most items, and a few arrive up to 60 seconds late.
5. **May we revise a published result?** Default: yes, with a revision number, for analytics. The answer is no for an order that has already been sent.
6. **Can items repeat, and must the output survive a crash?** Default: yes to both.

**Scope statement to say aloud:** "I will design one ordering component with two strategies, one for sequence numbers and one for event time. I will guarantee order within a key, bounded memory, and an explicit record for every late or missing item."

## **Scale:**

All inputs here are assumptions, because the report gives none.

| Quantity | Arithmetic | Result |
|---|---|---|
| Peak network input | 5,000,000 items/s x 64 B | 320 MB/s, or about 2.6 Gbit/s |
| Items held at peak, all partitions | 5,000,000/s x 0.2 s | 1,000,000 items |
| Memory for held items | 1,000,000 x 128 B | 128 MB |
| Even load on 64 partitions | 5,000,000 / 64 | about 78,000 items/s each |
| Hot partition with 10% of peak | 500,000/s x 0.2 s | 100,000 items, 12.8 MB |
| Time budget on the hot partition | 1 s / 500,000 | 2 microseconds per item |
| Heap depth on the hot partition | log2(100,000) | about 17 levels |
| Raw log for a 6.5 hour day | 1,000,000/s x 23,400 s x 64 B | about 1.5 TB, or 4.5 TB with three copies |
| Late items if 0.1% miss the wait | 1,000,000/s x 0.001 | 1,000/s, or 23.4 million per day |

Three conclusions follow:

- **Memory is small:** The buffer size is rate times wait, so 200 ms is cheap. A 60 second wait would need 300 million items at peak, or about 38 GB. That is why very late items take a separate path.
- **Skew sets the limit:** The hot partition has 2 microseconds per item. That favors C++ and a data structure with few cache misses.
- **Late items are routine:** A 0.1% miss rate gives millions of late items per day, so the late path needs a real design.

## **API:**

```
push(item, now)             -> outputs    # ingest one item
heartbeat(source, ts, now)  -> outputs    # source promises that nothing below ts is coming
tick(now)                   -> outputs    # fire timers when no item arrives
flush()                     -> outputs    # end of stream
snapshot() / restore(state)               # crash recovery

output = Ordered(item) | Late(item) | Gap(first, last) | Duplicate(item)
       | Quarantined(item) | Resync(from_seq) | BadHeartbeat(source, ts)
```

Two choices matter here. Time is passed in as `now`, so tests and replays are repeatable. Gaps and late items are normal outputs, so a consumer cannot mistake missing data for a quiet market.

**Class design (this also answers the object-oriented reading):**

| Class | One responsibility |
|---|---|
| `Reorderer` (interface) | It turns arrivals into ordered outputs through `push`, `tick` and `flush`. |
| `SequenceReorderer` | It orders by gapless sequence number and owns the gap timer. |
| `EventTimeReorderer` | It orders by event time and owns the watermark. |
| `LateHandler` (strategy) | It drops, stores or corrects a late item, as the consumer chooses. |
| `Sink` (interface) | It receives outputs. Examples are a log writer, a window aggregator and a test list. |
| `StreamPipeline` | It connects a source, one reorderer per partition, a late handler and the sinks. |

`StreamPipeline` is composed from these parts, so a new ordering rule needs one new class and no change to the sinks. One thread owns each partition, so the reorderer needs no locks.

**Core sketch in Python:** This shows the logic. The hot path would be C++.

```python
import heapq
from dataclasses import dataclass, field
from typing import Any

@dataclass(frozen=True, order=True)
class Event:
    ts: int
    source: str
    seq: int
    payload: Any = field(default=None, compare=False)

class EventTimeReorderer:
    """Release an event once its time is below the watermark."""

    def __init__(self, sources, delay, idle_after, max_ahead, capacity, now=0):
        self.delay, self.idle_after = delay, idle_after
        self.max_ahead, self.capacity = max_ahead, capacity
        self.frontier = {s: float("-inf") for s in sources}
        self.last_seen = {s: now for s in sources}
        self.watermark = float("-inf")
        self.heap, self.held = [], set()

    def push(self, e, now):
        if e.ts > now + self.max_ahead:        # a bad clock must not move time
            return [("quarantine", e)]
        self.last_seen[e.source] = now
        self.frontier[e.source] = max(self.frontier[e.source], e.ts - self.delay)
        out = []
        if e.ts < self.watermark:
            out.append(("late", e))
        elif e in self.held:
            out.append(("duplicate", e))
        else:
            heapq.heappush(self.heap, e)
            self.held.add(e)
        out += self.tick(now)
        while len(self.heap) > self.capacity:  # stay bounded, and count this
            self.watermark = max(self.watermark, self.heap[0].ts + 1)
            out += self._drain()
        return out

    def heartbeat(self, source, ts, now):
        if ts > now + self.max_ahead:          # the same clock check as push
            return [("bad_heartbeat", (source, ts))]
        self.last_seen[source] = now
        self.frontier[source] = max(self.frontier[source], ts)
        return self.tick(now)

    def tick(self, now):
        active = [f for s, f in self.frontier.items()
                  if now - self.last_seen[s] <= self.idle_after]
        if active:                             # the watermark never moves back
            self.watermark = max(self.watermark, min(active))
        return self._drain()

    def flush(self):
        self.watermark = float("inf")
        return self._drain()

    def _drain(self):
        out = []
        while self.heap and self.heap[0].ts < self.watermark:
            e = heapq.heappop(self.heap)
            self.held.discard(e)
            out.append(("ordered", e))
        return out

EMPTY = object()                           # so that None is a legal item

class SequenceReorderer:
    """Release items in gapless sequence order, and report gaps on a timer."""

    def __init__(self, first_seq, gap_timeout, capacity):
        self.next, self.timeout, self.capacity = first_seq, gap_timeout, capacity
        self.ring = [EMPTY] * capacity         # slot = seq % capacity
        self.count, self.gap_since = 0, None
        self.lost = set()                      # trim this after the late horizon

    def push(self, seq, item, now):
        if seq < self.next:
            if seq in self.lost:
                self.lost.discard(seq)
                return [("late", item)]
            return [("duplicate", item)]
        # Too far ahead to repair. The caller loads a snapshot and builds a
        # new reorderer that starts after it. This object does not skip ahead.
        if seq - self.next >= self.capacity:
            return [("resync", self.next)]
        slot = seq % self.capacity
        if self.ring[slot] is not EMPTY:
            return [("duplicate", item)]
        self.ring[slot] = item
        self.count += 1
        return self._drain(now)

    def tick(self, now):
        if self.gap_since is None or now - self.gap_since < self.timeout:
            return []
        first = self.next
        while self.ring[self.next % self.capacity] is EMPTY:
            self.lost.add(self.next)
            self.next += 1
        return [("gap", (first, self.next - 1))] + self._drain(now)

    def _drain(self, now):
        out = []
        while (item := self.ring[self.next % self.capacity]) is not EMPTY:
            self.ring[self.next % self.capacity] = EMPTY
            self.count -= 1
            self.next += 1
            out.append(("ordered", item))
        if self.count == 0:
            self.gap_since = None
        elif out or self.gap_since is None:    # a new gap starts a new timer
            self.gap_since = now
        return out
```

**Cost:** The event-time version takes O(log b) time per item, where b is the number of held items. The sequence version takes O(1) amortized time per item, plus the length of each gap. Both use O(b) memory for held items. The sequence sketch leaves out `flush`. A full version would add one that reports every open gap and releases the held items in order.

## **Data model:**

- **Item:** `source_id, seq, event_time, receive_time, instrument_id, payload`. Keep both times, because their difference is the lateness that you must measure.
- **Raw log:** This is an append-only log partitioned by instrument, or by feed channel when sequence numbers belong to a channel. It stores items in arrival order. It is the source of truth for replay.
- **Reorderer state, per partition:** This holds the buffer, the watermark, the frontier of each source, the next expected sequence number, the open gaps and the input offset.
- **Results:** The key is `(instrument, window_start)`, and each row has a value, a `revision` and an `is_final` flag. A sink keeps the highest revision, so writing the same revision twice is safe.
- **Late store:** This is keyed by `(source, seq)` and kept for the correction period. A repeat of an already released item looks late, so this path must remove duplicates before it corrects anything.

**Window state check:** Assume 10,000 instruments, one-second windows and a 60 second correction period. That is about 62 open windows each. The state is 10,000 x 62 x 64 B, or about 40 MB.

## **Architecture:**

```
 feed A ---\
 feed B ----+--> [ingest: receive time, validate] --> [raw log, by partition]
 other   ---/              |                                  |
                           |                                  v
                           |                      [reorderer, one thread each]
                           |                        |         |         |
                           |                     ordered    late   gap / resync
                           |                        |         |         |
                           v                        v         v         v
                 [low-latency path:         [window and   [late   [retransmit or
                  acts on arrival,           research      store]  snapshot request]
                  sequence order only]       sinks] <-------/ corrections
```

1. **Ingest:** This step adds the receive time, checks the fields and chooses a partition. Sequenced feeds use the channel as the partition, because gaps can be seen only inside one sequence.
2. **Raw log:** The log stores items before any reordering. A better waiting rule can then be tested on old data.
3. **Reorderer:** One single-threaded instance serves each partition.
4. **Low-latency path:** A trading consumer cannot pay a fixed 200 ms. It uses only the sequence strategy, which adds no wait when nothing is missing.
5. **Corrected path:** Analytics takes the event-time output and later revisions.

## **Deep dives:**

### 1. Sequence numbers and event times need different rules

With sequence numbers, the component knows exactly that item 3 is missing. Items in order pass straight through, and only a real gap adds delay. A ring buffer fits well, because the slot is `seq % capacity`. For a hot channel at 500,000 items per second and a 20 ms gap timer, it must hold 10,000 items. The next power of two is 16,384 slots, or about 2.1 MB.

With event times, a quiet period and a missing item look the same. The component therefore delays every item, including those that arrived in order. This is the main reason to ask for a sequence number.

### 2. Choosing the wait

Measure lateness as the largest event time already seen from the source minus the event time of this item. Keep a histogram for each source, and set the delay to a chosen percentile.

- **Cost of a short wait:** More items go to the late path, and more results need revision.
- **Cost of a long wait:** Every consumer pays that delay on every item.

I would start at the 99.9th percentile and state the expected late rate, which is 0.1%. An adaptive delay can follow the histogram. The watermark must still never move back, so a longer delay only pauses it for a while.

**Correctness claim:** Suppose every item is at most `delay` behind the newest item from its own source, and no source is marked idle. Suppose also that every heartbeat is true, that no item is quarantined and that no forced release occurs. After the final flush, the ordered output is fully sorted, and it does not depend on the arrival order. Ties break on `(ts, source, seq)`. This claim gives a strong property test.

### 3. Several sources, and one that goes silent

Each source has its own frontier. The combined watermark is the minimum over active sources, because the slowest source may still send an old item. A silent source would then stop all output. There are two remedies:

- **Heartbeats:** The source promises that nothing below time T is coming. This is the better remedy, because it is a fact from the sender.
- **Idle timeout:** After a set period, the source leaves the minimum. This is a guess, so its items may be late when it returns.

If every source is quiet, the last few items stay in the buffer. Only a heartbeat or a flush can release them safely.

### 4. One bad clock

Suppose one item carries a time one hour ahead. If that is the only active source, the watermark jumps by an hour and every normal item becomes late. The component must compare the event time with its own clock and quarantine items that are too far ahead. This check runs before the item can touch any watermark state. A heartbeat also moves the watermark, so it needs the same check.

### 5. A full buffer

Stopping the reader looks safe, but it can cause a deadlock. The buffer empties only when the watermark moves, and the watermark moves only when newer items are read. The options are:

| Option | When to use it | Cost |
|---|---|---|
| Pause only the sources that are ahead | One slow source holds back the rest | It adds delay on fast sources. |
| Spill the buffer to local disk | Completeness matters most | It is slower, and the code is more complex. |
| Force the watermark forward | Latency and uptime matter most | More items become late, so count and alert on it. |

The sketch forces the watermark. I would pause the fast sources first when the input is a replayable log.

### 6. Late items after a result is out

- **Drop and count:** This suits a live screen where old data has no value.
- **Correct:** The aggregator reopens the window and publishes the next revision. This suits volume bars and research data.
- **Store for a batch job:** An end-of-day job recomputes from the raw log. This handles items beyond the correction period.

A consumer that has already acted cannot undo the action. It should record the watermark that it acted on, so a later review can see what was known at that time.

### 7. Crash recovery

The checkpoint stores the reorderer state and the input offset together. After a crash, the component loads the checkpoint and replays the log from that offset. Some outputs will be produced again, so each output carries a stable id. For sequenced data the id is `(source, seq)`, and for windows it is `(key, window, revision)`. The sink ignores an id that it already has.

Timers need special care, because a replay runs at a different speed. If a gap or an idle source was decided by a timer, the component writes that decision to the log. The replay then reads the decision and does not decide again.

## **Trade-offs:**

| Choice | Picked | Alternative | Why |
|---|---|---|---|
| Release rule | Watermark, plus sequence gaps where possible | Emit at once and always revise | Many consumers cannot handle a revision for every item. |
| Buffer for event times | Binary heap | Balanced tree or time buckets | A heap is simple and compact. Time buckets are faster when exact order inside a bucket is not needed. |
| Buffer for sequences | Ring | Hash map | A ring has O(1) access and no allocation. It needs a fixed capacity. |
| Scope of order | Per partition | One global order | A global order waits for the slowest partition and limits throughput. |
| Late items | Separate output and revisions | Longer wait for all | Only the affected results pay the cost. |
| Custom code or a stream engine | An engine such as Flink for analytics, custom C++ for the trading path | One tool for both | The engine provides watermarks and checkpoints. The trading path needs microsecond control. |

## **Failure modes and monitoring:**

| Failure | Detection | Response |
|---|---|---|
| Lost packet on a sequenced feed | A gap is open longer than a few milliseconds | Use the redundant feed, then request a resend, then load a snapshot. |
| Slow or silent source | Watermark lag grows and one source holds the minimum | Mark it idle, and flag the outputs as partial. |
| Bad clock | Quarantine count rises | Isolate the source and alert its owner. |
| Lateness shifts after a network change | Late rate rises above 0.1% | Raise the delay, then run a correction job. |
| Hot partition | Queue depth and processing time per item rise | Give the hot instrument its own partition. |
| Crash | Heartbeat from the process stops | A standby loads the checkpoint and replays the log. |
| Sequence reset at a new session | The next number is far below the expected one | Include a session id in the key, so old and new numbers never mix. |

**Main metrics:** Track watermark lag, late rate by source, held items, open gaps and their age, forced releases, duplicates, quarantined items, and added latency at p50, p99 and p99.9.

**Main check:** The counts must balance. Items in equal items ordered, late, duplicate, quarantined and rejected for resync, plus items still held. An imbalance means that the component lost data, so it should page someone.

## **Follow-ups:**

1. **How long do you wait?** Use a percentile of measured lateness, and state the late rate that results. See deep dive 2.
2. **What about an item after publication?** Publish a new revision inside the correction period, and use the batch job after it.
3. **One of ten sources goes silent. What happens?** The minimum stops moving, so output stalls until a heartbeat arrives or the idle timeout fires.
4. **What does a timestamp one hour ahead break?** It can make all normal items late. The skew check quarantines it first.
5. **Can we stop reading when the buffer is full?** Stopping every source can deadlock. Pause only the fast sources, spill, or force the watermark.
6. **How do you recover from a crash?** Restore the state and the offset together, replay, and let the sink ignore repeated ids.
7. **What changes for an order book?** Skipping a message makes the book wrong, so the component must not skip a gap silently. It marks the book as stale, tries the second feed and a resend, and then loads a snapshot. It applies buffered messages that are newer than the snapshot.
8. **How do you give one global order?** Merge the partition outputs with a k-way heap, and release up to the minimum watermark. The cost is the delay of the slowest partition. A single sequencer that numbers items on arrival is another option, but it records arrival order and not creation order.
9. **How do you test it?** Shuffle a sorted list within the allowed delay, and check that the output equals the sorted list. Add duplicates, gaps, silent sources and future timestamps. Check the count balance after every run. Crash at random points, and compare the result with a run that had no crash.

## **What a strong answer shows at each level:**

- **Junior:** The candidate uses a heap or a ring, handles duplicates, and explains why some wait is needed. The candidate traces a small example correctly.
- **Mid-level:** The candidate separates sequence numbers from event times. The answer defines a watermark, a late path and bounded memory, and it includes the buffer arithmetic.
- **Senior:** The candidate leads the talk and ties each choice to a consumer. The answer covers silent sources, bad clocks, crash recovery and the deadlock from a full buffer.
- **Staff:** The candidate separates the trading path from the corrected path and explains who owns each guarantee. The answer covers repeatable replay, schema and session changes, count checks and a plan to tune the delay from data.

**Common mistakes:**

- The candidate sorts by arrival time, or waits forever for a missing item.
- The candidate uses one fixed delay and never says how it was chosen.
- The candidate drops late items without a count.
- The candidate names a stream engine and cannot explain its watermark.
