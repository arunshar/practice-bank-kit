# f046: Design a circular queue

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** untagged | **Round:** untagged | **Reported month:** untagged | **Mentions:** 1 (single report) | **Difficulty:** medium

**Source:** This is a reported Snowflake interview (month untagged). Only a title, a one-line summary and the topic tags (queue, array, data structure) were available. The method list below comes from the well-known standard form of this problem, so the real interview may have used other names or rules.

## Problem

Build a first-in, first-out queue that holds a limited number of integers. The limit is fixed when the queue is created. A place that a removed value leaves free must be usable again.

Write a class `CircularQueue(k)` that holds at most `k` integers:

- `enQueue(value)` adds the value at the rear and returns `True`. It returns `False` and changes nothing when the queue is full.
- `deQueue()` removes the front value and returns `True`. It returns `False` when the queue is empty.
- `Front()` returns the oldest value, or `-1` when the queue is empty.
- `Rear()` returns the newest value, or `-1` when the queue is empty.
- `isEmpty()` and `isFull()` report the state as `True` or `False`.

Do not use a ready-made queue such as `collections.deque` or `queue.Queue`. In Python, a list may serve only as a raw array. Create it once with a fixed length, and then use only index reads and writes. Do not call `append`, `pop` or `insert`.

## Examples

The source shows no example. All the examples here were written for private study.

**Example 1:** The capacity is 3, and a freed place is used again.

| Call | Result |
|---|---|
| `enQueue(10)`, `enQueue(20)`, `enQueue(30)` | `True`, `True`, `True` |
| `enQueue(40)` | `False` |
| `Front()`, `Rear()` | `10`, `30` |
| `deQueue()` | `True` |
| `enQueue(40)` | `True` |
| `Front()`, `Rear()`, `isFull()` | `20`, `40`, `True` |

**Example 2:** The capacity is 1.

| Call | Result |
|---|---|
| `isEmpty()`, `Front()`, `Rear()`, `deQueue()` | `True`, `-1`, `-1`, `False` |
| `enQueue(7)`, `enQueue(8)` | `True`, `False` |
| `Front()`, `Rear()` | `7`, `7` |
| `deQueue()`, `isEmpty()`, `isFull()` | `True`, `True`, `False` |

## Constraints

- The source gives no size limits.
- This bank adds two targets. Every operation takes O(1) time, and the class uses O(k) space.

## Variants

The source lists no variant. This bank adds one for practice, because it is a natural next step.

**Variant A, a queue without a fixed limit:** Write `GrowableQueue(min_capacity=4)` with the methods `push(value)`, `pop()`, `front()`, `rear()`, `is_empty()` and `len(queue)`.

- A push that finds the array full first doubles the array.
- After a pop, the array is halved when at most a quarter of its cells are used. It never goes below `min_capacity`.
- The property `capacity` returns the current array length.
- The property `cells_moved` counts every element that a resize has copied so far.

**Example 3 (Variant A):** This example was also written for this bank. Start with `GrowableQueue(4)`.

| Calls | Values returned | `capacity` | `cells_moved` |
|---|---|---|---|
| push 1, 2, 3, 4, then pop twice | 1, 2 | 4 | 0 |
| push 5, 6 | none | 4 | 0 |
| push 7 | none | 8 | 4 |
| pop twice | 3, 4 | 8 | 4 |
| pop once | 5 | 4 | 6 |
| pop twice | 6, 7 | 4 | 6 |

## Follow-ups

The source lists no follow-up. This bank adds these for practice:

1. How do you tell a full queue from an empty one, and what are the other ways to do it?
2. What changes when the queue must grow, and what does one slow call cost?
3. What changes when a full queue must drop its oldest value to accept a new one?
4. Several threads add and remove values. How do you make the queue safe, and how do you make callers wait?
5. There is exactly one adding thread and one removing thread. Can you avoid a lock?
6. How would you read the value at position `i` from the front?

## Assumptions

1. **Interface:** The card gives none. The base class uses the method names of the standard form, and Variant A uses shorter names.
2. **Bad sizes:** `k` and `min_capacity` must be integers of at least 1. Anything else raises `ValueError`, and that includes `0`, negative numbers, floats and booleans.
3. **Full or empty base queue:** The methods return `False` or `-1` and change nothing.
4. **Stored `-1`:** It is an ordinary value. It looks the same as the empty answer, so the caller checks `isEmpty()` to tell them apart.
5. **Element type:** The base class is meant for integers and does not check the type. Variant A stores any value, and `None` is an ordinary value there.
6. **Empty Variant A queue:** `pop()`, `front()` and `rear()` raise `IndexError`.
7. **Exact resize rule:** Growth happens inside a push that finds `size == capacity`, before the new value is stored. Shrinking happens after a pop when `4 * size <= capacity` and `capacity > min_capacity`. Equality does trigger the shrink.
8. **Released values:** The queue no longer references a removed value, so its memory can be freed.
9. **Threads:** One thread uses the queue, except in follow-ups 4 and 5.
