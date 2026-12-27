# a055: Maximum frequency stack

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** not tagged | **Round:** phone screen, with about 15 minutes left for the code | **Reported:** Sep 2026 | **Mentions:** 1 | **Difficulty:** not tagged | **Frequency:** single report

**Source:** a reported Amazon interview (Sep 2026). The full question page was available, but it is short and shows no examples. The candidate confirmed that the public problem, LeetCode 895, was asked without changes.

## Problem

Build a container of integers that works like a stack with a different removal rule. It supports two operations:

- `push(val)` adds one copy of the integer `val`. It returns nothing.
- `pop()` removes one copy of the value that currently has the most copies in the container, and it returns that value.

Several values can share the highest number of copies. In that case, `pop()` picks the tied value whose latest remaining copy is closest to the top, which means that it was pushed most recently.

The base class is `FrequencyStack`.

In the reported round, three Leadership Principles questions came first and left about 15 minutes for coding. Practice this problem with a 15-minute timer.

## Examples

The source page shows no examples. Example 1 is the well-known example of the public problem, and I wrote the others.

**Example 1:** The calls are `push(5)`, `push(7)`, `push(5)`, `push(7)`, `push(4)`, `push(5)`, and then four calls to `pop()`.

| Call | Returns | Container after the call, bottom to top |
|---|---|---|
| `pop()` | 5 | 5, 7, 5, 7, 4 |
| `pop()` | 7 | 5, 7, 5, 4 |
| `pop()` | 5 | 5, 7, 4 |
| `pop()` | 4 | 5, 7 |

**Example 2 (mine):** After `push(1)`, `push(2)`, `push(3)`, three pops return 3, 2, 1. Every count is 1, so the container behaves like a normal stack.

**Example 3 (mine):** After `push(9)`, `push(9)`, `push(8)`, three pops return 9, 8, 9.

**Example 4 (mine):** The calls are `push(1)`, `push(1)`, `pop()`, `push(2)`, `pop()`, `push(1)`, `pop()`, `pop()`. The pops return 1, 2, 1, 1.

## Constraints

The source page states no numeric limits. The public problem uses these limits, which I recalled from memory:

- Each value satisfies `0 <= val <= 10^9`.
- There are at most `2 * 10^4` calls to `push` and `pop` in total.
- `pop()` is called only when the container is not empty. The source page confirms this rule.

## Variants

The source shows no variants. I added these three for practice.

1. **Look without removing:** Add `peek()` to `FrequencyStack`. It returns the value that the next `pop()` would return, and it changes nothing.
2. **Smallest value wins a tie:** `SmallestTieFrequencyStack` has the same `push` and `pop`, but a tie goes to the smallest value. Recency plays no part. After `push(5)`, `push(3)`, `push(5)`, `push(3)`, `push(4)`, five pops return 3, 5, 3, 4, 5.
3. **Remove a chosen value:** `DiscardFrequencyStack` adds `discard(val)`. It removes the most recently pushed remaining copy of `val` and returns `True`. It returns `False` when `val` has no copies. After `push(1)`, `push(2)`, `push(1)`, `push(2)`, `discard(2)`, three pops return 1, 2, 1.

## Follow-ups

The source shows no follow-ups. These are likely ones that I added.

1. What should `pop()` do on an empty container?
2. How would you test this without a judge?
3. Are your time bounds worst case, average or amortized?
4. How would you make the class safe for many threads?
5. What changes when the data is too large for one machine?

## Assumptions

- **Empty container:** `pop()` and `peek()` raise `IndexError`, as Python's own list does. The source leaves this case open.
- **Tie rule:** Only copies that are still in the container count. The tied value with the latest remaining copy wins. Two copies never share a position, so the winner is unique.
- **Which copy leaves:** `pop()` removes the latest copy of the chosen value. The older copies keep their positions.
- **Accepted values:** Any Python integer is accepted, including zero and negative numbers, which is wider than the public limits. A `bool`, a float, a string or `None` raises `ValueError` and leaves the container unchanged.
- **Discard argument:** `discard` checks its argument in the same way as `push`.
- **Threads:** The classes serve one thread at a time.
