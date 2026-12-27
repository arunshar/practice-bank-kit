# b057: Queue built from scratch without library containers

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** intern | **Round:** round 2, about 25 minutes on this task | **Reported month:** Oct 2026 (interview between Apr and Jun 2026) | **Mentions:** 1 | **Difficulty:** untagged

**Source:** This is a reported ByteDance interview (Oct 2026). Only a short summary was available. The exact statement, the interface and the limits are missing. The candidate called the task non-standard, spent about 25 minutes on it and did not finish.

## Problem

Build a first-in, first-out queue yourself. The original task banned the ready-made containers of the C++ standard library, so `std::queue`, `std::deque`, `std::vector` and `std::list` are all out.

The report gives no interface. A trend table from the same quarter describes the question as a circular queue over an array, so this entry uses that standard fixed-capacity form as the base problem.

Write a class `CircularQueue(k)` that holds at most `k` integers:

- `enQueue(value)` adds the value at the rear and returns `True`. It returns `False` and changes nothing when the queue is full.
- `deQueue()` removes the front value and returns `True`. It returns `False` when the queue is empty.
- `Front()` and `Rear()` return the oldest and the newest value, or `-1` when the queue is empty.
- `isEmpty()` and `isFull()` report the state.

In Python, a list may serve only as a raw array. Create it once with a fixed length, and then use only index reads and writes. Do not call `append`, `pop` or `insert`, and do not use `collections.deque`.

## Examples

The source shows no example. All the examples here were written for this bank.

**Example 1:** The capacity is 3, and a freed cell is used again.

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

- The source gives one rule, which is that C++ library containers are not allowed. It gives no size limits.
- This bank adds two targets. Every operation of the base class takes O(1) time, and the class uses O(k) space.

## Variants

The source lists no separate variant. These two classes turn its follow-up question into code, and their interface was chosen for this bank. Both classes are unbounded and share these methods: `push(value)`, `pop()`, `front()`, `rear()`, `is_empty()` and `len(queue)`.

**Variant A, a ring that resizes:** Write `GrowableQueue(min_capacity=4)`. It doubles its array when a push finds it full. After a pop, it halves its array when at most a quarter of the cells are used, and it never goes below `min_capacity`. The property `capacity` returns the current array length. The property `cells_moved` counts every element copied by a resize.

**Example 3 (Variant A):** Start with `GrowableQueue(4)` and push 1, 2, 3, 4. Two pops return 1 and 2. After pushing 5 and 6, `capacity` is 4 and `cells_moved` is 0. After pushing 7, they are 8 and 4. Two pops return 3 and 4, and nothing is copied. The next pop returns 5 and leaves two elements, so the array shrinks. Now `capacity` is 4 and `cells_moved` is 6. The last two pops return 6 and 7.

**Variant B, linked blocks:** Write `BlockQueue(block_size=64)`. It stores the elements in a linked list of small arrays, and it never moves an element after the push. It keeps at most one emptied block as a spare for the next push that needs a block. The property `blocks_held` counts the blocks owned now, with the spare included. The property `blocks_allocated` counts the blocks created so far, and reusing the spare does not add to it.

**Example 4 (Variant B):** Start with `BlockQueue(2)` and push 1, 2, 3, 4, 5. Both counters are 3. Two pops return 1 and 2, and the first block becomes the spare, so both counters stay at 3. Pushing 6 and 7 uses the spare, so both counters are still 3. Five pops return 3, 4, 5, 6, 7.

## Follow-ups

Asked in the report:

1. How would you improve this design? The interviewer returned to this question several times.
2. How do you avoid moving the internal storage often without wasting space overall?

Added by this bank for practice:

3. One slow push is not acceptable. How do you bound the worst case of a single operation?
4. How would you choose the block size when you do not know how large the queue will get?
5. How would you read the element at position `i` from the front?
6. One thread pushes and another thread pops. What changes?

## Assumptions

1. **Interface:** The report gives none. The base class uses the well-known circular queue method names, and the variants use shorter names.
2. **Fixed or growing capacity:** The report does not say. The base class has a fixed capacity, and the variants grow.
3. **Element type:** The base class stores integers. The variants store any value, and `None` is an ordinary value.
4. **Full or empty base queue:** The methods return `False` or `-1` and change nothing. A stored `-1` looks the same as the empty answer, so the caller checks `isEmpty()` to tell them apart.
5. **Empty unbounded queue:** `pop()`, `front()` and `rear()` raise `IndexError`.
6. **Bad sizes:** `k`, `min_capacity` and `block_size` must be integers of at least 1. Anything else raises `ValueError`, and that includes `0`, negative numbers, floats and booleans.
7. **Exact resize rule:** Growth happens inside a push that finds `size == capacity`, before the new value is stored. Shrinking happens after a pop when `4 * size <= capacity` and `capacity > min_capacity`. Equality does trigger the shrink.
8. **Exact block rule:** A push into a full tail block takes the spare, or a new block when there is no spare. Filling the last cell of a block does not allocate the next one. When the queue becomes empty, it starts again at the first cell of its single remaining block.
9. **Accepted waste:** The report does not say how much spare space is fine. Variant A keeps fewer than 4 cells per element above its minimum size. Variant B keeps at most two partly used blocks and one spare.
10. **Released values:** A popped value is no longer referenced by the queue, so its memory can be freed.
11. **Threads:** One thread uses the queue, except in follow-up 6.
