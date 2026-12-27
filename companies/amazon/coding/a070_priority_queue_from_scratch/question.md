# a070: Min priority queue without a library heap

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SDE | **Level:** L6 | **Round:** bar raiser round of a virtual onsite, held by a principal engineer | **Reported:** Aug 2026 | **Mentions:** 1 | **Difficulty:** not tagged

**Source:** a reported Amazon interview (Aug 2026). The candidate's own report gives this question one line. The full statement below comes from the practice version that the page attaches to that line, so its input format may differ from what the interviewer said. The page's hints and test cases were not available.

## Problem

Write a min priority queue for integers. You may not use a priority queue or heap that comes with the language. The page asks you to store the queue as a binary min-heap in an array.

The queue supports four operations.

- `push x` adds the integer `x`. The same value may be added many times.
- `peek` reports the smallest value and leaves it in place. It reports `EMPTY` when nothing is stored.
- `pop` reports the smallest value and removes one copy of it. It reports `EMPTY` when nothing is stored.
- `size` reports how many values are stored now.

The first input line holds `q`, the number of operations. Each of the next `q` lines holds one operation. Print one line for every `peek`, `pop` and `size`. A `push` prints nothing.

In Python, write the class `MinPriorityQueue` with these four operations as methods. Then write `run_operations(lines)`, which takes the input lines and returns the list of output lines.

## Examples

This example comes from the source.

| Input line | Output line |
|---|---|
| `8` | none |
| `push 5` | none |
| `push 2` | none |
| `push 8` | none |
| `peek` | `2` |
| `pop` | `2` |
| `peek` | `5` |
| `size` | `2` |
| `pop` | `5` |

This second example is mine. It covers an empty queue, a repeated value and a negative value.

| Input line | Output line |
|---|---|
| `9` | none |
| `pop` | `EMPTY` |
| `size` | `0` |
| `push 3` | none |
| `push -1` | none |
| `push -1` | none |
| `pop` | `-1` |
| `pop` | `-1` |
| `pop` | `3` |
| `peek` | `EMPTY` |

## Constraints

- $1 \le q \le 200{,}000$.
- Every pushed value fits in a signed 32-bit integer.
- `push` and `pop` must each run in $O(\log n)$ time, where $n$ is the number of stored values.

## Variants

1. **The queue inside a larger problem:** In the interview, the candidate first got a simple problem that needed a priority queue. The interviewer then asked for a queue written by hand, and the candidate did not finish it. The report does not describe the simple problem. I use my own stand-in for practice: `k_largest(values, k)` returns the `k` largest values, largest first, and it must use your own queue.

## Follow-ups

The source shows no follow-ups. I wrote all of these for practice.

1. You receive all $n$ values at once. Build the queue in $O(n)$ time. The method is `MinPriorityQueue.from_values(values)`.
2. Each entry is now a named task with a priority. A caller can change the priority of a waiting task or cancel it. Tasks with equal priority must leave in arrival order. The class is `TaskPriorityQueue`.
3. How do you turn the min queue into a max queue?
4. How would you test this code when the interview editor cannot run it?
5. How do you make the queue safe for many threads?
6. Would a sorted array or a balanced search tree also work?

## Assumptions

The source leaves these points open, so I made each choice below.

- **Empty queue:** The methods `peek` and `pop` return `None` when nothing is stored. Only `run_operations` turns that into the text `EMPTY`.
- **Equal values:** Equal integers look the same, so each `pop` removes one copy and the choice of copy does not matter.
- **Valid values:** A value is an `int` from $-2^{31}$ to $2^{31}-1$, and both ends are allowed. A boolean, a float, a string or an integer outside the range raises `ValueError` and leaves the queue unchanged.
- **Input lines:** An operation is written in lower case, and spaces around its words are ignored. Blank lines at the end are ignored. A blank line in the middle is an error.
- **Numbers in text:** A number is an optional `-` followed by the digits 0 to 9. A plus sign, an underscore or a digit from another script raises `ValueError`. Leading zeros are allowed.
- **Bad input:** A missing or out-of-range `q`, a count that differs from the number of lines, an unknown operation, a missing argument or an extra argument raises `ValueError`.
- **k_largest:** `k` is an integer from 0 to `len(values)`, and any other `k` raises `ValueError`. Repeated values count separately. The input list is not changed.
- **from_values:** It copies the values, so later changes to the caller's list have no effect on the queue.
- **Task order:** The smallest priority leaves first. Among equal priorities, the task that was added first leaves first. Changing a priority keeps the task's original arrival place. A task that left and was added again counts as a new arrival.
- **Task names:** A task name is any hashable object. Task priorities follow the same rule as values.
- **Threads:** The base class is for one thread.
