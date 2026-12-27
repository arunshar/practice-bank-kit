# a138: In-process publish and subscribe broker, answer

**Short answer:** Give every subscription its own bounded queue and its own worker thread. The publisher numbers the message under a per-topic lock and appends a reference to each queue. No lock is held while a handler runs. Publishing costs O(S) for S subscribers. A failing handler never affects the others. A slow handler can delay them only if its subscription chooses to block the publisher.

The source is only a short summary, so the numbers and policies here are stated choices. Agree on them with the interviewer first.

**Suggested split of the technical time (about 35 to 40 minutes):** Spend 5 minutes on questions, 5 on the interface and classes, 15 on the core code and 10 to 15 on concurrency and guarantees. Leadership Principles questions usually fill the rest of the round.

## **Clarify:**

Ask these questions first, because each answer changes the design.

1. Does publish wait for the handlers, or does it return after queueing? I choose queueing, so that handler time stays out of the publisher's path.
2. Must messages survive a crash? I assume no. A yes adds a log on disk.
3. What order is required? I choose one order per topic.
4. What should happen when a subscriber falls behind? I make it a setting on each subscription, because a metrics reader and a billing reader need different answers.
5. Does each subscriber get every message, or do several workers share them? The prompt asks for fan-out, so each subscription gets every message.
6. Do handlers mostly wait on I/O or use the CPU? This decides the threading model.

**Out of scope for the first version:** The first version has no replay, wildcards, filters, network access or persistence.

## **Scale:**

The rates below are assumptions for the exercise.

| Quantity | Arithmetic | Result |
|---|---|---|
| Subscriptions | 100 topics x 10 subscribers | 1,000 |
| Deliveries | 5,000 publishes/s x 10 subscribers | 50,000 per second |
| Rate per topic | 5,000 / 100 | 50 publishes per second |
| Handler time limit | 1 s / 50 messages | 20 ms on average, or its queue grows |
| Time covered by a queue of 1,000 | 1,000 / 50 per second | 20 s of a fully stalled handler |
| Queue references | 1,000 queues x 1,000 slots x 8 bytes | about 8 MB |
| Payload memory, queues hold the same messages | 100 topics x 1,000 messages x 1 KB | about 100 MB |
| Payload memory, queues hold different messages | 1,000 queues x 1,000 messages x 1 KB | about 1 GB |
| Busy handlers at 1 ms each | 50,000/s x 0.001 s | 50 at any moment |

The table leads to three decisions.

- **Queues must have a limit:** The worst case is already about 1 GB of payload. Unbounded queues would let one stalled handler use up all memory.
- **One thread per subscription is acceptable at first:** One thousand mostly idle threads fit on a normal server. Ten thousand would call for a shared pool.
- **The kind of handler work matters:** Fifty busy handlers are easy if they wait on I/O. If they use the CPU, they need about 50 cores. Standard CPython would also need several processes, because its global interpreter lock runs one thread of Python code at a time.

## **API:**

```text
broker.create_topic(name)
broker.publish(topic, payload)               -> PublishResult(seq, accepted, targeted)
broker.subscribe(topic, handler, **options)  -> Subscription
subscription.unsubscribe(drain=False)
subscription.join(timeout)                   -> True if its worker has stopped
broker.close(timeout)                        -> True if every registered queue drained in time

options: capacity, overflow, block_timeout, max_attempts, backoff, on_dead
handler(message): a normal return means success, and an exception means failure
```

- `accepted < targeted` tells the publisher that some subscriber refused the message. Losing it silently would be worse.
- `subscribe` returns a handle, so the same function can subscribe twice and each copy can be removed alone.
- Publishing to an unknown topic raises an error. Publishing to a topic with no subscribers succeeds with `targeted = 0`.

## **Data model:**

| Class | Holds | Responsibility |
|---|---|---|
| `Broker` | Map from name to `Topic`, closed flag | It is the public entry point and runs shutdown. |
| `Topic` | Sequence counter, immutable tuple of subscriptions, two locks | It orders messages and fans them out. |
| `Subscription` | Handler, bounded queue, policy, state, counters, worker | It isolates one subscriber and tracks its messages. |
| `Message` | Topic, sequence number, payload, publish time | It is immutable and shared by all queues. |
| `Overflow` | `DROP_OLDEST`, `DROP_NEWEST`, `BLOCK` | It names the action for a full queue. |

The overflow choice is an enum because there are three small cases. I would move it to a strategy interface if teams needed their own policies.

## **Architecture:**

```text
 publisher threads
     |  publish("orders", payload)
     v
 +--------+   name lookup   +--------------------------------+
 | Broker | --------------> | Topic "orders"                 |
 +--------+                 |  publish lock: seq + fan-out   |
                            |  snapshot: (sub A, sub B, C)   |
                            +---+-----------+------------+---+
                                | ref       | ref        | ref
                                v           v            v
                            [queue A]   [queue B]    [queue C]   bounded
                                |           |            |
                             worker A    worker B     worker C
                                |           |            |
                            handler A   handler B    handler C
                                            |
                                 fails 3 times -> dead-letter hook
```

**Path of one message:**

1. The broker finds the topic in its map.
2. The topic takes its publish lock, assigns the next sequence number and reads the current subscriber tuple.
3. It offers the same message object to each queue. A full queue applies its own policy.
4. The publisher gets its result.
5. Each worker removes a message, releases its lock and calls the handler.
6. The worker retries a failure with a growing wait, then calls the dead-letter hook.

**Core code (Python):** In an interview, write `Topic.publish`, `Subscription.offer` and the worker loop first. Add shutdown and retries after the interviewer agrees with that core.

```python
import threading, time
from collections import Counter, deque
from dataclasses import dataclass
from enum import Enum

class Overflow(Enum):
    DROP_OLDEST = 1      # keep the newest data
    DROP_NEWEST = 2      # keep the backlog, refuse the new message
    BLOCK = 3            # make the publisher wait, up to a limit

class State(Enum):
    OPEN = 1
    DRAINING = 2         # refuse new messages, finish the queue
    CLOSED = 3           # discard the queue

class BrokerClosed(Exception):
    pass

@dataclass(frozen=True)
class Message:
    topic: str
    seq: int
    payload: object      # shared by reference, so treat it as read-only
    published_at: float

@dataclass(frozen=True)
class PublishResult:
    seq: int
    accepted: int
    targeted: int

class Subscription:
    def __init__(self, topic, handler, capacity=1000,
                 overflow=Overflow.DROP_NEWEST, block_timeout=0.05,
                 max_attempts=3, backoff=0.1, on_dead=None):
        if capacity < 1 or max_attempts < 1:
            raise ValueError("capacity and max_attempts must be at least 1")
        self._topic, self._handler, self._capacity = topic, handler, capacity
        self._overflow, self._block_timeout = overflow, block_timeout
        self._max_attempts, self._backoff = max_attempts, backoff
        self._on_dead = on_dead
        self._queue = deque()
        self._cond = threading.Condition()
        self._state = State.OPEN
        self.counts = Counter()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def offer(self, msg):                       # called by Topic.publish
        with self._cond:
            if len(self._queue) >= self._capacity and self._overflow is Overflow.BLOCK:
                self._cond.wait_for(
                    lambda: len(self._queue) < self._capacity
                    or self._state is not State.OPEN, self._block_timeout)
            if self._state is not State.OPEN:
                self.counts["rejected"] += 1
                return False
            if len(self._queue) >= self._capacity:
                if self._overflow is not Overflow.DROP_OLDEST:
                    self.counts["rejected"] += 1
                    return False
                self._queue.popleft()
                self.counts["evicted"] += 1
            self._queue.append(msg)
            self.counts["accepted"] += 1
            self._cond.notify_all()
            return True

    def _run(self):
        while True:
            with self._cond:
                self._cond.wait_for(
                    lambda: self._queue or self._state is not State.OPEN)
                if not self._queue:             # stopping, nothing left
                    return
                msg = self._queue.popleft()
                self._cond.notify_all()         # wake a blocked publisher
            outcome = self._deliver(msg)        # no lock is held here
            with self._cond:
                self.counts[outcome] += 1

    def _deliver(self, msg):
        for attempt in range(1, self._max_attempts + 1):
            try:
                self._handler(msg)
                return "delivered"
            except Exception as exc:
                error = exc
            if attempt < self._max_attempts:
                with self._cond:
                    if self._cond.wait_for(lambda: self._state is State.CLOSED,
                                           self._backoff * 2 ** (attempt - 1)):
                        return "discarded"
        if self._on_dead:
            try:
                self._on_dead(msg, error)
            except Exception:
                with self._cond:
                    self.counts["dead_hook_errors"] += 1
        return "dead"

    def stop(self, drain):
        with self._cond:
            if self._state is State.CLOSED:
                return
            self._state = State.DRAINING if drain else State.CLOSED
            if not drain:
                self.counts["discarded"] += len(self._queue)
                self._queue.clear()
            self._cond.notify_all()

    def join(self, timeout):
        if threading.current_thread() is not self._thread:
            self._thread.join(timeout)
        return not self._thread.is_alive()

    def unsubscribe(self, drain=False):
        self._topic.remove(self)
        self.stop(drain)

class Topic:
    def __init__(self, name):
        self.name = name
        self._publish_lock = threading.Lock()   # gives one order per topic
        self._registry_lock = threading.Lock()  # guards changes to _subs
        self._subs = ()                         # immutable, replaced on change
        self._seq = 0
        self._closed = False

    def publish(self, payload):
        with self._publish_lock:
            if self._closed:
                raise BrokerClosed(self.name)
            self._seq += 1
            msg = Message(self.name, self._seq, payload, time.monotonic())
            targets = self._subs                # snapshot
            accepted = sum(s.offer(msg) for s in targets)
            return PublishResult(msg.seq, accepted, len(targets))

    def subscribe(self, handler, **options):
        with self._registry_lock:
            if self._closed:
                raise BrokerClosed(self.name)
            sub = Subscription(self, handler, **options)
            self._subs = self._subs + (sub,)
            return sub

    def remove(self, sub):
        with self._registry_lock:
            self._subs = tuple(s for s in self._subs if s is not sub)

    def close(self):
        with self._registry_lock:
            self._closed = True
            return self._subs

class Broker:
    def __init__(self):
        self._lock = threading.Lock()
        self._topics = {}
        self._closed = False

    def create_topic(self, name):
        with self._lock:
            if self._closed:
                raise BrokerClosed(name)
            if name in self._topics:
                raise ValueError(f"topic {name!r} already exists")
            self._topics[name] = Topic(name)

    def _topic(self, name):
        with self._lock:
            return self._topics[name]           # KeyError for an unknown topic

    def publish(self, name, payload):
        return self._topic(name).publish(payload)

    def subscribe(self, name, handler, **options):
        return self._topic(name).subscribe(handler, **options)

    def close(self, timeout=5.0):
        with self._lock:
            self._closed = True
            topics = list(self._topics.values())
        subs = [s for t in topics for s in t.close()]
        for s in subs:
            s.stop(drain=True)
        deadline = time.monotonic() + timeout
        drained = True
        for s in subs:
            if not s.join(max(0.0, deadline - time.monotonic())):
                drained = False
                s.stop(drain=False)
        return drained
```

**Cost:** Publish takes O(S) time for S subscribers, plus any time spent blocking. Subscribe and unsubscribe take O(S) time because they copy the tuple. Memory is O(S x C) references for queue capacity C, plus the payloads still in use.

## **Deep dives:**

**1. Concurrency and locks:** The design has four kinds of lock, and each has one job.

| Lock | Protects |
|---|---|
| Broker lock | The topic map and the closed flag |
| Topic publish lock | The sequence number and the order of appends |
| Topic registry lock | Replacement of the subscriber tuple |
| Subscription condition | One queue, its state and its counters |

- The subscriber tuple is copy-on-write. A publisher reads one reference and then loops over a tuple that never changes, so a change to the list cannot break the loop.
- The publish lock and the registry lock are separate for a reason. A publisher may be waiting on a full queue. Unsubscribe can still remove that subscription and wake the publisher.
- A thread holds the publish lock and then one subscription condition. No code takes them in the opposite order, so these locks cannot form a deadlock cycle.
- The broker calls handlers and the dead-letter hook without holding any lock. A handler can therefore publish or unsubscribe.
- One risk remains with `BLOCK`. A handler that publishes to its own full queue waits for itself, because it is the only reader. The timeout ends that wait and the message is refused.
- A second case needs two threads. A publisher holds the topic lock and waits for space in a queue. The handler of that queue publishes to the same topic and waits for the lock. Neither can move until the timeout ends. `BLOCK` therefore always needs a finite `block_timeout`, and handlers should not publish back to a topic that has a blocking subscriber.

**2. Ordering:** Two publishers could get numbers 7 and 8 and then append in the order 8, 7. Holding the publish lock across numbering and all appends prevents this. Every queue then receives the same order. One worker per subscription keeps that order during handling, and retries happen in place.

A retry therefore delays later messages of that subscription. With the defaults, the waits add up to 0.1 + 0.2 = 0.3 seconds. About 15 messages arrive in that time at 50 per second, so the queue absorbs them. A subscriber that does not need order can move failures to a separate retry queue.

**3. Slow subscribers:** A bounded queue must do something when it is full.

| Policy | Good for | Cost |
|---|---|---|
| `DROP_NEWEST` (default) | Callers that check the result | The newest message is refused. |
| `DROP_OLDEST` | Live prices or positions, where new data replaces old | Accepted messages can be evicted. |
| `BLOCK` with a timeout | Work that should slow the producer | The whole topic waits. |

`BLOCK` gives up isolation. Each full subscriber can add 50 ms to a publish under the topic lock. If all ten subscribers block, one publish takes about 500 ms and the topic falls to about 2 publishes per second. I would allow this policy only where slowing the producer is the goal.

**4. Delivery guarantee:** State the guarantee together with its limits.

- **At most once:** The broker forgets the message before it calls the handler, and it never retries.
- **At least once:** The broker forgets the message only after the handler succeeds. A handler can fail after half of its work, so a retry may repeat that work.
- **This design:** An accepted message is attempted at least once while the process lives. The exceptions are eviction, unsubscribe without draining and a shutdown timeout. A message that fails three times goes to the dead-letter hook, so an attempt is not a promise of success.
- **After a crash:** All queued messages are lost. No in-memory design can avoid this.
- **Exactly once:** The broker cannot promise exactly-once effects by itself. The handler must be idempotent, which means that a repeat changes nothing. It can store the message identifier in the same transaction as its result. Sequence numbers restart with the process, so a durable version needs a unique identifier from the producer.

**5. Subscribe, unsubscribe and shutdown:**

- A new subscription sees every publish that starts after `subscribe` returns. A publish that overlaps the call may or may not reach it.
- After `unsubscribe()` returns, the subscription accepts no new message. A handler call that has already started will finish. A caller that needs certainty then calls `join`.
- A handler may unsubscribe itself. `join` skips waiting when it runs on the worker's own thread, because a thread cannot wait for itself.
- `close` rejects new publishes, lets the workers empty their queues and waits until one shared deadline. It then discards what remains and returns `False`. Python cannot safely kill a stuck thread, so the workers are daemon threads and do not keep the process alive.
- `close` covers only the subscriptions that are still registered. A caller that uses `unsubscribe(drain=True)` must call `join` on that subscription before the program exits, or its remaining messages can be lost.
- Code outside the handlers should call `close`. If a handler calls it, its own worker cannot finish in time, so `close` returns `False` and discards the rest of that queue.

**6. From one thread per subscription to a shared pool:** For tens of thousands of subscriptions, use a small pool with a `scheduled` flag on each subscription. The first append sets the flag and puts the subscription on a ready list. A pool worker handles a small batch, such as 16 messages, and puts the subscription back if work remains. The flag ensures that only one worker serves a subscription at a time, so order holds. The batch limit keeps a busy subscription from holding a worker. Slow handlers can still fill the pool, so blocking handlers need a separate pool or asynchronous I/O.

## **Trade-offs:**

| Choice | Alternative | Reason |
|---|---|---|
| Queue per subscription | Call handlers inside publish | Direct calls are simpler, but one slow handler delays everyone. |
| Queue per subscription | One shared log with a cursor per subscriber | A log stores each message once and allows replay. It needs a retention rule for slow readers. |
| Push to a handler | Subscriber pulls with `poll` and `ack` | Pull gives the reader control of its pace. Push needs less code in each subscriber. |
| Publish lock per topic | Append without a topic lock | The lock limits one topic to one publish at a time. It gives one order for all subscribers. |
| Copy the subscriber tuple | Lock a mutable list | Publishes are far more common than subscriptions, so reads should be cheap. |
| Refuse when full | Unbounded queue | A refusal is visible. An unbounded queue hides the problem until memory runs out. |

I would choose direct calls for a small program with fast, trusted handlers. I would choose the shared log if replay were a requirement.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Handler raises an exception | One message is delayed | Retry with backoff, then call the dead-letter hook. |
| Handler never returns | One subscription stops and its queue fills | Alert on the time spent in the current call. Require timeouts inside handlers. |
| Handler is slower than the arrival rate | Its queue grows until the policy acts | Alert on message age before the queue is full. |
| Dead-letter hook raises an exception | The dead message could be lost | Catch it, count it and keep the worker alive. |
| Subscriber changes a shared payload | Other subscribers read wrong data | Use immutable payloads, or copy at the edge. |
| Handler publishes back to its own topic without end | Queues fill with repeated messages | Carry a hop count and refuse past a limit. |
| Process crashes | Queued messages are lost | Accept this, or add the durable log below. |

**Metrics for each subscription:** Track queue depth, age of the oldest message, handler time at p50 and p99, retries, and the accepted, rejected, evicted, discarded and dead counts.

**The best early alert is message age:** Depth alone misleads, because 500 queued messages may mean 10 seconds or 10 milliseconds. At 50 messages per second, a queue of 1,000 covers 20 seconds. An alert at an age of 5 seconds leaves about 15 seconds to act if the handler has stalled.

**A conservation check:** This equation must hold for each subscription at all times.

```text
accepted = delivered + dead + evicted + discarded + queued + in progress
```

The value of `in progress` is 0 or 1, because each subscription has one worker. The code does not store it, so a live check needs one more field. After `close` returns `True`, `queued` and `in progress` are both zero, and the check needs only the counters.

**Tests I would write:**

- Four publishers run at once, and all subscribers must record the same sequence.
- A handler is held on an event, and each overflow policy is checked on a queue of size 2.
- A handler that always fails must be called three times, reach the dead-letter hook once and not stop the next message.
- Unsubscribe must wake a publisher that is blocked on a full queue.
- Close must return `False` within its timeout when a handler hangs.

Tests should use events and short timeouts. Fixed sleeps make them slow and unreliable.

## **Follow-ups:**

1. **Several threads use the broker at once:** Use a publish lock per topic, a copied subscriber tuple and one condition per queue. Topics do not block each other, apart from a short map lookup.
2. **Which delivery guarantee does it give:** Accepted messages get at least one attempt while the process lives, with the exceptions listed above. Duplicated work is possible after a retry, so handlers should be idempotent.
3. **One subscriber is slow:** Its own queue fills and its own policy acts. Other subscribers continue unless that policy is `BLOCK`.
4. **A handler throws:** The worker makes three attempts with growing waits, then calls the dead-letter hook. The worker survives and takes the next message.
5. **Order of messages:** Every subscriber of a topic sees one order. Topics have no order between them.
6. **A subscriber leaves during a publish:** The publisher may still hold the old tuple. The closed subscription refuses the offer, so no message is queued after unsubscribe returns.
7. **Clean shutdown:** Stop new publishes, drain with a deadline, discard the rest and report it.
8. **Many thousands of subscribers:** Use the shared pool with one active worker per subscription. Very large fan-out can also be split into groups, so that one publish does not loop over every queue.
9. **Several workers share one subscription:** Let N workers read one queue. Each message then goes to one worker, and order is lost. To keep order for each customer, hash the customer key to one of N queues with one worker each.
10. **Messages must survive a crash:** Append each message to a log on disk before publish returns, and store a committed position for each subscription. After a restart, resume from that position, which can repeat some messages. Flush in groups to control cost. If a flush takes 5 ms, one flush per message allows about 200 per second. A group of 50 allows about 10,000 per second.
11. **Many machines:** Use a managed service before building one. On AWS, a common pattern sends an SNS topic to one SQS queue per subscriber, which has the same shape as this design. A partitioned log such as Kafka or Kinesis fits when replay and order by key matter. Network retries make duplicates normal, so idempotent handlers become necessary.
12. **Filters or wildcards:** Let a subscription carry a filter that runs before the append, so unwanted messages use no queue space. Keep filters cheap, because they run in the publisher's path.

## **What a strong answer shows at each level:**

The report has no level tag. These bars are coaching guidance.

- **L4:** The candidate defines clear classes, gets fan-out right and protects shared state. They can explain why the subscriber list must not change during a loop. They fix the slow-handler problem after a hint.
- **L5:** The candidate gives each subscriber a bounded queue without being asked. They define ordering and the guarantee exactly, call handlers outside locks, and cover retries, unsubscribe races and shutdown. They dry-run a race by hand.
- **L6:** The candidate links each policy to a customer need and shows with numbers when the thread model fails. They name the exceptions to the guarantee, plan monitoring, and explain when to replace the broker with a managed service. They also keep the first version small.

**Common mistakes:**

- The candidate holds a lock while calling a handler.
- The candidate uses an unbounded queue and does not mention memory.
- The candidate claims exactly-once delivery without discussing idempotent handlers.
- The candidate designs a distributed Kafka clone when the prompt says in-process.
