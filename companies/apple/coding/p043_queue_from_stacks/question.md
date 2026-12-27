# p043: Queue built from two stacks (LC 232)

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** not stated | **Level:** not stated | **Round:** coding round, stage not stated | **Difficulty:** not stated | **Reported:** Jun 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Jun 2026). Only the problem number and the two keywords "stack" and "queue" were available. The statement below is the standard form of that problem in new words, so the interviewer's exact wording is unknown.

## Problem

Build a first-in, first-out queue whose only storage is at most two stacks. A stack here gives you four calls and nothing else. You can push a value on top, pop the top, look at the top, and ask whether the stack is empty.

Write a class `StackQueue` with these methods:

- `push(value)` adds a value at the back of the queue.
- `pop()` removes the value at the front and returns it.
- `peek()` returns the value at the front and leaves the queue as it was.
- `empty()` returns `True` when the queue holds nothing, and `False` otherwise.

Over any sequence of $n$ calls that starts from an empty queue, the total work must be $O(n)$. One single call may cost more than the average.

The practice files add two pieces that the report does not mention:

- `StackQueue(make_stack=Stack)` gets its stacks by calling `make_stack()`. The tests pass in a stack that counts calls, so they can check the cost rule.
- `run_operations(operations, make_queue=StackQueue)` runs a list of calls and returns one result per call. A `push` gives `None`.

## Examples

The report gave no examples. Example 1 is a common short sequence for this problem, and the others are mine.

**Example 1 (common form):**

```
Input:  [["push",1],["push",2],["peek"],["pop"],["empty"]]
Output: [None, None, 1, 1, False]
```

**Example 2 (mine, new values arrive between removals):**

```
Input:  [["push",1],["push",2],["pop"],["push",3],["pop"],["push",4],["pop"],["pop"],["empty"]]
Output: [None, None, 1, None, 2, None, 3, 4, True]
```

**Example 3 (mine, a new queue is empty):**

```
Input:  [["empty"]]
Output: [True]
```

## Constraints

The report gave no limits, so these are my choices.

- The tests use up to 100,000 calls on one queue.
- A value can be any Python object, and repeated values and `None` are allowed.
- The queue uses at most two stacks, and it touches them only through the four stack calls.

## Variants

The report names no variant. These three are mine, and they are common next steps.

1. **`FrontReadyQueue`:** The behavior and the limit of two stacks stay the same. Now `pop`, `peek` and `empty` must each use a fixed number of stack calls, however long the queue is. A `push` may be slow.
2. **`QueueStack` (LC 225):** Do the reverse, and build a last-in, first-out stack whose only storage is one queue. The queue `FifoQueue` offers `enqueue`, `dequeue`, `front` and `size`. The methods of `QueueStack` are `push`, `pop`, `peek` and `empty`, where `pop` and `peek` act on the newest value.
3. **`MaxQueue`:** Add a method `max()` that returns the largest value now in the queue. The limit of two stacks and the $O(n)$ total for $n$ calls still hold.

## Follow-ups

The report names no follow-up. These are likely ones that I added.

1. One `pop` can be slow. Why is the average cost per call still constant?
2. Can every single call take constant time in the worst case?
3. Can you do it with only one explicit stack?
4. How would you make the queue safe for several threads?
5. Where would anyone use this structure in real code?

## Assumptions

- **Invalid calls:** The common statement promises that `pop` and `peek` are never called on an empty queue. This version raises `IndexError` in that case and leaves the queue usable. `max()` on an empty queue does the same, and so do `pop` and `peek` on an empty `QueueStack`.
- **Meaning of "constant on average":** The bound covers the total over a sequence that starts from an empty queue. It is not a statement about random input.
- **Ties:** Equal values are separate entries and leave in arrival order. `max()` returns a value equal to the largest one, and it does not promise which of several equal objects you get.
- **Values in `MaxQueue`:** All values must be comparable with each other, and NaN is not supported.
- **Runner input:** Each operation is a non-empty list or tuple with the name first. An unknown name, a name that the class does not support, or a wrong number of arguments raises `ValueError`.
- **Threads:** One thread uses the queue unless follow-up 4 is asked.
