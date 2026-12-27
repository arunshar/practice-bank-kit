# f067: Min stack

**Metadata:** kind coding | topic stacks, queues and monotonic structures | difficulty untagged | roles untagged | level untagged | round untagged | reported month Oct 2026 | mentions 1

**Source:** a reported Snowflake interview (Oct 2026). Only titles and two keywords were available. The trend guide lists this question together with an in-place string reverse (f066) as one report, so the same round probably held both. A list of bare titles also names one plain min stack and one min stack with follow-ups. The source shows no statement, no example and no follow-up text. The statement below is the standard form of the problem, and everything marked as ours was written for this bank.

## Problem

Build a stack of integers that can also report its smallest value. Write a class `MinStack` with four methods:

- `push(value)` puts a value on top.
- `pop()` removes the top value and returns it.
- `top()` returns the top value and leaves it in place.
- `getMin()` returns the smallest value that is in the stack now, and leaves the stack unchanged.

The minimum covers only the values that are present. After a pop, `getMin()` must give the smallest of the values that remain.

## Examples

The source shows no example, so all of these traces are ours.

| Steps | Results |
|---|---|
| push 5, 3, 7, 3, then `getMin`, `pop`, `top`, `getMin` | 3, 3, 7, 3 |
| continue with `pop`, `pop`, `top`, `getMin` | 7, 3, 5, 5 |
| push 2, 1, 1, then `pop`, `getMin`, `pop`, `getMin` | 1, 1, 1, 2 |
| new stack, then `getMin` | raises `IndexError` |

## Constraints

- Each of the four methods must run in $O(1)$ time. A push may be amortized $O(1)$, because the storage sometimes has to grow.
- The source gives no limits on the values or on the number of calls. The tests use up to 200,000 values, and the values may be negative or repeated.

## Variants

The source names no variant. These three are ours, and they are common extensions of this problem.

1. **Fewer extra records:** Write `LeanMinStack` with the same four methods. A stack of a million equal values, or of values that only grow, may hold at most one record besides the values themselves. The method `extra_records()` returns how many such records are held now. The count must equal the number of values in the stack that are strictly smaller than everything below them, where the bottom value counts as one.
2. **One integer per entry:** Write `SingleSlotMinStack` with the same four methods. It may store one integer per entry and one more integer for the whole stack.
3. **Remove the minimum:** Write `PopMinStack`, which adds `popMin()`. This method removes the smallest value from wherever it sits and returns it. The order of the other values does not change. `len(stack)` gives the number of values. `top` and `getMin` must stay $O(1)$, and the other operations may take amortized $O(\log n)$.

## Follow-ups

The source says that one version has follow-ups, but it does not list them. These are ours.

1. Do the same for a first-in, first-out queue. Write `MinQueue` with `enqueue(value)`, `dequeue()`, `front()` and `getMin()`, each in amortized $O(1)$ time.
2. How would you use that queue to get the minimum of every window of $k$ neighboring values? Write `window_minimums(values, k)`.
3. What changes if the stack must report the maximum as well, or must hold objects with a custom order?
4. Many threads share the stack. What must be protected, and what goes wrong when a caller uses `top()` and then `pop()`?
5. A caller wants to keep old versions of the stack and read them later. How would you store the stack so that a snapshot takes $O(1)$ time?

## Assumptions

The source settles none of these points, so each one is a choice of this bank.

- **Empty structure:** `pop`, `top`, `getMin`, `popMin`, `dequeue` and `front` raise `IndexError` and change nothing. Confirm this in the interview, because the common online version promises that such calls never happen.
- **Return value of pop:** `pop`, `popMin` and `dequeue` return the value that they remove. The common online version of `pop` returns nothing.
- **Duplicates:** Every copy counts separately. Popping one copy of the minimum leaves the minimum unchanged while another copy remains.
- **Ties in popMin:** When several copies of the minimum exist, `popMin` removes the copy nearest the top.
- **Values:** Only integers are allowed, of any size. A bool, a float, a string or `None` raises `TypeError` and changes nothing.
- **Windows:** `window_minimums` returns `len(values) - k + 1` results from left to right. When `k` is larger than the number of values, it returns an empty list. A `k` below 1 raises `ValueError`, and a `k` that is not an integer raises `TypeError`.
- **Threads:** The classes are for one thread. Follow-ups 3, 4 and 5 are discussion only and have no tests.
