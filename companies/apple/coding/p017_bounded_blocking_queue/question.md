# p017: Bounded producer and consumer queue

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE, Infra Eng (compute infrastructure) | **Level:** untagged | **Round:** phone round 1, 60 minutes, together with OS and networking basics | **Difficulty:** hard | **Reported:** Oct 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Oct 2026). The report itself gives only one fact, which is that the candidate had to build a producer and consumer queue. The interface, the capacity and the limits below come from a practice version that the source wrote around that fact. They are not confirmed as the real prompt.

**Round context:** The round lasted one hour, and the pace was intense. It covered the queue and OS and networking basics, and it closed with ten fundamentals questions in a row. The report also says that the topics announced by the recruiter did not match the real rounds, so prepare all three tools of this loop (p017, p018 and p019).

## Problem

Several threads create work, and several other threads process it. Build the queue that sits between them. It must be safe when many producers and many consumers call it at the same time.

Write a class `BoundedBlockingQueue(capacity)` with two methods.

- `put(value)` adds an integer at the back. If the queue already holds `capacity` values, the call blocks until there is room.
- `get()` removes the integer at the front and returns it. If the queue is empty, the call blocks until a value arrives.

Values leave in the order in which they entered. You may use a mutex and condition variables. You may not use a ready-made thread-safe queue.

The base problem does not ask for time limits, shutdown or fairness between waiting threads.

Also write a small driver. It reads a JSON object with `capacity` and an integer array `items`. One producer thread inserts all the items in order, and one consumer thread removes the same number of items. The driver outputs the consumed array. In `solution.py`, `run_pipeline(capacity, items)` runs the two threads, and `run_driver(text)` wraps it with JSON text on both sides.

## Examples

Example 1 comes from the source. Examples 2 to 4 are mine.

**Example 1:** The input `{"capacity":2,"items":[4,1,7]}` gives the output `[4,1,7]`.

**Example 2:** The input `{"capacity":1,"items":[]}` gives the output `[]`.

**Example 3:** The queue has capacity 2.

| Step | Call | What happens |
|---|---|---|
| 1 | Thread A calls put(4) | It returns at once. |
| 2 | Thread A calls put(1) | It returns at once, and the queue is now full. |
| 3 | Thread A calls put(7) | It blocks. |
| 4 | Thread B calls get() | It returns 4, and the put(7) call can now finish. |
| 5 | Thread B calls get() twice | The calls return 1 and then 7. |

**Example 4:** Thread B calls get() on an empty queue and blocks. Thread A then calls put(9), and the blocked call returns 9.

## Constraints

- 1 <= capacity <= 10^4
- 0 <= len(items) <= 10^5
- Values fit into a signed 32-bit integer.
- The driver uses one producer and one consumer, but the class must support many of each.

## Variants

The source groups this queue with two other tools that the same loop asked for in separate rounds. The bank keeps them as their own entries.

- **Cyclic barrier:** see p018.
- **Lock without any existing lock primitive:** see p019.

The next two variants are mine. They add the features that the base problem leaves out.

- **Variant A, time limits and shutdown:** Write `ClosableBlockingQueue(capacity)`. `put(value, timeout=None)` and `get(timeout=None)` raise `TimeoutError` when they cannot finish within the time limit. `close()` refuses new values and releases every blocked call. Values that are already in the queue can still be removed.
- **Variant B, fair service with plain locks only:** Write `FairBlockingQueue(capacity)`. Blocked calls of one kind must finish in the order in which they started to wait. Condition variables are not allowed, so the only tool is a plain mutex type. Add `waiting()`, which returns the number of blocked put calls and the number of blocked get calls.

## Follow-ups

The source lists no direct follow-up on the code. It says that this round also covered OS and networking basics, and that the lock round in the same loop covered fundamentals such as TLS. See p079 and p081 for those drills. The follow-ups below are mine.

1. Why does a waiting thread need to check its condition again after it wakes up?
2. Could you use one condition variable for both kinds of waiters?
3. Should you signal while you hold the mutex or after you release it?
4. Is the queue fair to waiting threads?
5. How would you stop the consumers cleanly?
6. How would you build the queue with semaphores?
7. The mutex is now the bottleneck. What would you change?
8. How does a bounded queue relate to TCP?
9. What changes when the producers and consumers are separate processes?
10. How do you test code like this?

## Assumptions

1. The capacity must be an integer of at least 1. Zero, negative numbers, booleans and other types raise `ValueError`. The class does not enforce the upper limit of 10^4.
2. The queue stores any Python value and does not check the 32-bit range. The driver raises `ValueError` when `items` is not an array of integers.
3. A put blocks when the size equals the capacity exactly. A put that brings the size up to the capacity returns at once.
4. The order of values is the order in which the put calls take effect. Two put calls that overlap in time may take effect in either order.
5. The base class makes no promise about which blocked thread goes first.
6. In Variant A, a timeout of `None` means no limit, and 0 means one attempt without blocking. A negative timeout or NaN raises `ValueError`.
7. In Variant A, a call that wakes up at its deadline succeeds if it can proceed at that moment. The time limit covers the wait for room or for a value. It does not cover the short wait for the mutex.
8. In Variant A, a closed queue takes priority over the time limit. A put on a closed queue raises `QueueClosed`, even if there is room. A get raises `QueueClosed` only after the queue is empty. A second `close()` has no effect.
9. In Variant B, "started to wait" means the moment at which the call registered inside the queue. The mutex itself may admit new callers in any order.
