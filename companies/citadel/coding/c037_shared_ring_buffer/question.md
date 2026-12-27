# c037: Ring buffer with one producer and several consumers

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE (C++) | **Level:** not stated | **Round:** Citadel Securities phone screen, 60 min, with 30 min of resume talk first | **Reported:** month not stated | **Mentions:** 1 | **Difficulty:** not stated

**Source:** a reported Citadel interview (month not stated). Only a short summary was available, and its last line is cut off. The summary gives four facts. The task is a short object-oriented design, the buffer has one producer and several consumers, the storage is a circular array of fixed capacity, and the expected interface resembles a circular deque. Every other rule below is my choice of a standard form.

## Problem

One thread produces items, and several other threads consume them. Design a class that passes the items through a circular array whose capacity never changes. The role is a C++ one, so be ready to write C++. The practice file is in Python.

The summary does not say whether an item goes to one consumer or to all of them. Ask this first. In the base problem, each item goes to exactly one consumer. Variant 1 covers the other meaning.

Write the class `SharedRingBuffer(capacity)` with these calls. Any number of threads may call them at the same time.

- `push(item, timeout=None)` waits until a place is free and adds the item at the back. It returns `True`. It returns `False` when the time runs out, or when the buffer is closed.
- `try_push(item)` is the same call without any waiting.
- `pop(timeout=None)` waits until an item is there and removes the oldest one. It returns `(True, item)`. It returns `(False, None)` when the time runs out, or when the buffer is closed and empty.
- `try_pop()` is the same call without any waiting.
- `close()` says that no more items will come. Later pushes fail, but items already inside can still be popped. Every thread that is waiting for something that can no longer happen must return.
- `is_closed()` tells whether `close()` was called.
- `len(buffer)` is the number of items held at that moment.

`timeout` is a number of seconds, and `None` means no limit. A waiting thread must not burn CPU time in a loop.

## Examples

The source shows no examples, so all of these are mine.

**Example 1:** One thread uses a buffer with capacity 2.

```text
try_push("a")  -> True
try_push("b")  -> True
try_push("c")  -> False
try_pop()      -> (True, "a")
try_push("c")  -> True
try_pop()      -> (True, "b")
try_pop()      -> (True, "c")
try_pop()      -> (False, None)
```

**Example 2:** The buffer is closed while it still holds an item. No call here waits.

```text
push("x")   -> True
close()
push("y")   -> False
pop()       -> (True, "x")
pop()       -> (False, None)
```

**Example 3 (Variant 1):** Every consumer reads every item. The capacity is 2, and there are 2 consumers.

```text
try_push("a")  -> True
try_push("b")  -> True
try_pop(0)     -> (True, "a")
try_push("c")  -> False        consumer 1 has not read "a"
try_pop(1)     -> (True, "a")
try_push("c")  -> True
try_pop(0)     -> (True, "b")
try_pop(0)     -> (True, "c")
try_pop(0)     -> (False, None)
unread(1)      -> 2
```

**Example 4 (Variant 2):** The producer may overwrite. The capacity is 2, and there are 2 consumers.

```text
push("a")
try_pop(0)  -> (True, "a", 0)
push("b"), push("c"), push("d")
try_pop(0)  -> (True, "c", 1)    consumer 0 missed "b"
try_pop(0)  -> (True, "d", 0)
try_pop(0)  -> (False, None, 0)
try_pop(1)  -> (True, "c", 2)    consumer 1 missed "a" and "b"
```

**Example 5 (Variant 3):** One thread uses a circular deque with capacity 3.

```text
push_back(1)   -> True
push_back(2)   -> True
push_front(3)  -> True
push_front(4)  -> False
peek_back()    -> (True, 2)
pop_back()     -> (True, 2)
push_front(4)  -> True
peek_front()   -> (True, 4)
```

## Constraints

- The source gives no limits on the capacity, the number of consumers or the rate of items.
- The capacity is fixed, and storage for the items is allocated once.
- No item may be lost, and in the base problem no item may be delivered twice.
- Items leave the buffer in the order in which they were pushed.
- About 30 minutes remain for this task after the resume talk.

## Variants

All of these are mine, except that the deque interface comes from the summary.

1. **Every consumer reads every item:** Write `BroadcastRingBuffer(capacity, consumers)`. Consumers have the labels 0 to `consumers - 1`. `try_push(item)` returns `False` while some consumer still has to read the item in the place that would be reused. `try_pop(consumer)` returns the next item for that consumer. `unread(consumer)` returns how many items it still has to read.
2. **The producer never waits:** Write `OverwritingRingBuffer(capacity, consumers)`. Every consumer reads the stream, and `push(item)` replaces the oldest item when the buffer is full. `try_pop(consumer)` returns `(found, item, missed)`. `missed` is the number of items that this consumer lost since its last successful pop.
3. **Circular deque interface:** Write `CircularDeque(capacity)` for one thread, with `push_front`, `push_back`, `pop_front`, `pop_back`, `peek_front` and `peek_back`.
4. **No mutex:** Write the base problem in C++ without a mutex. Explain the memory order of each atomic operation.

## Follow-ups

The source shows no follow-ups. These are likely ones, and all of them are mine.

1. Your design uses a lock. What does it cost, and when would you replace it?
2. Why does the shared buffer have no call that looks at the front item without removing it?
3. How can consumers take several items at once? The practice file calls this `try_pop_many(limit)`. It never waits, and it returns a list with the oldest item first.
4. In Variant 1, one consumer crashes or becomes very slow. What happens, and what do you do? The practice file has `detach(consumer)` on `BroadcastRingBuffer`.
5. Items for the same stock symbol must be processed in order. Does the base design guarantee this?
6. What changes when there is more than one producer?
7. How do you test this class?

## Assumptions

Each choice here is mine, because the source leaves all of these points open.

- **Delivery:** In the base problem each item goes to exactly one consumer. Which consumer gets it is not specified, and fairness is not promised.
- **Order:** Items are removed in push order. Two consumers may still finish their work on two items in either order.
- **Capacity:** The buffer holds exactly `capacity` items, and the next push must wait or fail. `capacity`, `consumers` and `limit` are integers of at least 1. Any other value, including a bool, raises `ValueError`.
- **Items:** Any value may be stored, including `None`. The `found` flag separates an empty buffer from a stored `None`. The base buffer and the deque drop their reference to an item when it is removed.
- **Timeout:** It is `None` or a finite number of at least 0. A timeout of 0 never waits for space or for an item. A negative number, NaN, infinity, a bool or a string raises `ValueError`. A finite value above the limit of the threading module is cut to that limit.
- **Close:** It may be called more than once, and from any thread. It is final. A push that is waiting when the buffer closes returns `False`, and its item is not stored. When a buffer is closed and still holds items, `pop` returns the items first.
- **Failed calls:** A call that fails or raises changes nothing.
- **Consumer labels:** A label is an integer from 0 to `consumers - 1`. A negative label, a label that is too large or a bool raises `ValueError`.
- **Broadcast start:** All consumers start before the first item. None can join later.
- **Detach:** It is final, and every later call with that label raises `ValueError`. When no consumer is left, each push succeeds and nobody reads the item.
- **Overwriting:** A consumer that is exactly `capacity` items behind has missed nothing. A result with `found` = `False` always has `missed` = 0.
- **Waiting in the variants:** Variants 1 and 2 have only calls that return at once. The waiting versions would work as in the base problem.
