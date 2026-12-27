# g041: Implement Python's itertools.tee

**Metadata:** kind coding, topic stacks, queues and monotonic structures, roles SWE (useful for Research Engineer prep), level not stated, round onsite coding, reported Aug 2026, mentions 1, difficulty medium.

Source: a reported Google interview (Aug 2026).

## Problem

Write your own version of the `tee` function from Python's `itertools` module. The function receives one iterable and a whole number `n`. It returns `n` iterators, and every one of them yields the full sequence that the source produces, in the original order.

The returned iterators must be independent. Pulling from one iterator must not skip, consume, or reorder values for any other iterator. Each iterator may move at its own speed, so one can be far ahead while another has not started.

The source may be a one-shot iterator such as a generator, so your code may read it only once. You choose the function signature and any helper classes. The interviewer expects a simple correct design first and then an improved design that shares state across the iterators.

## Examples

Example 1: The source is `iter([1, 2, 3])` and `n = 2`. Call the results `a` and `b`.

| Step | Call | Result |
|---|---|---|
| 1 | `next(a)` | 1 |
| 2 | `next(a)` | 2 |
| 3 | `next(b)` | 1 |
| 4 | `list(a)` | [3] |
| 5 | `list(b)` | [2, 3] |

Example 2: The source is `range(5)` and `n = 3`. Each of `list(t0)`, `list(t1)` and `list(t2)` returns `[0, 1, 2, 3, 4]`, in any order of calls.

Example 3: The source is empty and `n = 2`. Both iterators raise `StopIteration` on the first call.

Example 4: `n = 0` returns an empty tuple, and `n = -1` raises `ValueError`.

Example 5: The source is an infinite counter. One iterator takes 3 values and a second takes 1 value. The shared design must hold only the 2 values that the slow iterator has not yet seen.

## Variants

1. **Simple design:** Give each returned iterator its own queue. A pull from the source appends the new value to every queue.
2. **Optimal shared-state design:** Keep one shared buffer (a linked list or an indexed deque) plus one cursor per iterator. Drop a value once every cursor has moved past it.

## Follow-ups

1. Is the function lazy, and when does it read from the source?
2. What happens when the source runs out, and what happens on later calls?
3. What should an invalid `n` do?
4. Is concurrent consumption from several threads in scope, and how would you make it safe?

## Assumptions

- The function signature is `tee(iterable, n=2)` and it returns a tuple of `n` iterators, matching the standard library.
- The function is lazy. It reads nothing from the source until some returned iterator asks for a value, and each source value is read exactly once.
- When the source raises `StopIteration`, the shared state records that it is finished. Each iterator still yields its remaining buffered values and then raises `StopIteration` on every later call.
- `n = 0` returns an empty tuple. A negative `n` raises `ValueError`, and a non-integer `n` raises `TypeError`.
- An exception other than `StopIteration` from the source reaches the consumer that triggered the pull. The shared buffer is left unchanged, so the other iterators keep working. The class-based linked version also lets the same iterator retry, while a generator-based iterator ends after the error.
- The base solution is single-threaded. Thread safety is a follow-up and is handled with an optional lock.
- After calling `tee`, the caller stops using the original iterator directly, because outside reads would bypass the buffer.
- The "gap" $g$ is the number of values between the slowest and the fastest cursor at a given moment.
