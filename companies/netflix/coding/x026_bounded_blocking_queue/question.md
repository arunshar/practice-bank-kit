# x026: Bounded queue that blocks when full or empty

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** Software Engineer, Data Platform and Infra | **Level:** not stated | **Round:** not stated | **Difficulty:** untagged | **Reported:** Apr 2026 (trend guide) | **Mentions:** 1

**Source:** a reported Netflix interview (Apr 2026). Only a title and a few keywords were available. The guide lists a blocking queue in one row together with an atomic counter and other concurrency basics, and it counts 2 mentions for that joint row. No full report describes this part. The statement below is the standard form of the problem, so it is not confirmed as the real prompt.

**Round context:** The guide calls these concurrency basics core topics for Data Platform and Infra, and it advises practice in both Java and Python. Reports from other questions describe a phone screen of about 60 minutes in which communication and clarification count heavily. The two other parts of the joint row are x024 (shared counter) and x025 (shared instance).

## Problem

Several threads create work, and several other threads process it. Build the queue that sits between them. It must be safe when many threads use it at the same time.

Write a class `BoundedBlockingQueue(capacity)` with three methods.

- `enqueue(item)` adds an item at the back. If the queue already holds `capacity` items, the call waits until there is room.
- `dequeue()` removes the item at the front and returns it. If the queue is empty, the call waits until an item arrives.
- `size()` returns the number of items that the queue holds now. It does not wait for room or for an item.

Items leave in the order in which they entered. You may use the basic locking and waiting tools of your language. You may not use a ready-made thread-safe queue.

The base problem does not ask for time limits, shutdown or fairness between waiting threads.

## Examples

The source shows no example. All of these examples are mine.

**Example 1:** The queue has capacity 2, and one thread makes every call.

| Call | Result |
|---|---|
| `enqueue(4)` | returns at once |
| `enqueue(1)` | returns at once |
| `size()` | 2 |
| `dequeue()` | 4 |
| `dequeue()` | 1 |
| `size()` | 0 |

**Example 2:** The queue has capacity 2 and starts empty.

| Step | Call | What happens |
|---|---|---|
| 1 | Thread A calls `enqueue(4)` | It returns at once. |
| 2 | Thread A calls `enqueue(1)` | It returns at once, and the queue is now full. |
| 3 | Thread A calls `enqueue(7)` | It blocks, and `size()` still returns 2. |
| 4 | Thread B calls `dequeue()` | It returns 4, and the `enqueue(7)` call can now finish. |
| 5 | Thread B calls `dequeue()` twice | The calls return 1 and then 7. |

**Example 3:** Thread B calls `dequeue()` on an empty queue and blocks. Thread A then calls `enqueue(9)`, and the blocked call returns 9.

## Constraints

The source gives no limits. These limits are mine.

- 1 <= capacity <= 10^4
- The class must support many producer threads and many consumer threads.
- A blocked call should not use CPU time while it waits.
- All threads belong to one process.

## Variants

The source shows no variants. These two are mine, and they add the features that the base problem leaves out.

- **Variant A, time limits and shutdown:** Write `ClosableBlockingQueue(capacity)`. `enqueue(value, timeout=None)` and `dequeue(timeout=None)` raise `TimeoutError` when they cannot finish within the time limit. `close()` refuses new items and releases every blocked call. Items that are already in the queue can still be removed. `size()` works as before.
- **Variant B, fair service with plain locks only:** Write `FairBlockingQueue(capacity)`. Blocked calls of one kind must finish in the order in which they started to wait. Condition variables are not allowed, so the only tool is a plain mutex type. Add `waiting()`, which returns the number of blocked enqueue calls and the number of blocked dequeue calls.

## Follow-ups

The source shows no follow-ups. These are mine.

1. Why does a waiting thread need to check its condition again after it wakes up?
2. Could you use one condition variable for both kinds of waiters?
3. Should you signal while you hold the mutex or after you release it?
4. Is the queue fair to waiting threads?
5. How would you stop the consumers cleanly?
6. How would you build the queue with semaphores?
7. The mutex is now the bottleneck. What would you change?
8. Can a caller trust the number that `size()` returns?
9. What changes when the producers and consumers are separate processes?
10. How do you test code like this?

## Assumptions

1. The queue is bounded. The source says only "blocking queue", and the bounded form is the standard one.
2. The capacity must be an integer of at least 1. Zero, negative numbers, booleans and other types raise `ValueError`. The class does not enforce the upper limit of 10^4.
3. The queue stores any Python value, including `None`, and it keeps duplicates.
4. An enqueue blocks when the size equals the capacity exactly. An enqueue that brings the size up to the capacity returns at once.
5. The order of items is the order in which the enqueue calls take effect. Two enqueue calls that overlap in time may take effect in either order.
6. `size()` counts only stored items. The item of a blocked enqueue call does not count until it enters the queue. The number may be out of date by the time the caller reads it.
7. The base class makes no promise about which blocked thread goes first.
8. In Variant A, a timeout of `None` means no limit, and 0 means one attempt without blocking. A negative timeout or NaN raises `ValueError`.
9. In Variant A, a call that wakes up at its deadline succeeds if it can proceed at that moment. The time limit covers the wait for room or for an item. It does not cover the short wait for the mutex.
10. In Variant A, a closed queue takes priority over the time limit. An enqueue on a closed queue raises `QueueClosed`, even if there is room. A dequeue raises `QueueClosed` only after the queue is empty. A second `close()` has no effect.
11. In Variant B, "started to wait" means the moment at which the call registered inside the queue. The mutex itself may admit new callers in any order.
