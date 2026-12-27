# l005: Max stack with popMax

**Kind:** coding. **Topic:** stacks, queues and monotonic structures. **Roles:** SWE. **Level:** Senior in one variant, otherwise untagged. **Round:** phone screen and onsite coding, listed as 55 minutes. **Difficulty:** medium. **Reported month:** Sep to Oct 2026. **Mentions:** 4 related discussions, with 2 reports in the Q4 window.

**Source:** a reported LinkedIn interview (Oct 2026). The question page was available, but its approach panel and both follow-up panels were closed. It is the same task as LeetCode 716.

## Problem

Design a class `MaxStack` that stores integers. It behaves like an ordinary stack, and it can also report and remove its largest value.

| Reported name | Python name in this bank | Behavior |
|---|---|---|
| `push(x)` | `push(x)` | Puts `x` on top and returns nothing. |
| `pop()` | `pop()` | Removes the top value and returns it. |
| `top()` | `top()` | Returns the top value and leaves it in place. |
| `peekMax()` | `peek_max()` | Returns the largest value and leaves it in place. |
| `popMax()` | `pop_max()` | Removes the largest value and returns it. |

Several copies of the largest value may be present. In that case `pop_max()` removes the copy that was pushed last. All other values keep their relative order.

This bank also asks for `len(stack)`, which returns the number of stored values.

## Examples

**Example 1 (from the source):** The stack is written from bottom to top.

| Call | Returns | Stack afterwards | Maximum afterwards |
|---|---|---|---|
| `push(5)` | | `[5]` | 5 |
| `push(1)` | | `[5, 1]` | 5 |
| `push(5)` | | `[5, 1, 5]` | 5 |
| `peek_max()` | 5 | `[5, 1, 5]` | 5 |
| `pop_max()` | 5 | `[5, 1]` | 5 |
| `top()` | 1 | `[5, 1]` | 5 |
| `pop_max()` | 5 | `[1]` | 1 |
| `top()` | 1 | `[1]` | 1 |

**Example 2 (added for this bank):** The largest value sits in the middle. Start from `[2, 9, 4, 3]`.

| Call | Returns | Stack afterwards | Maximum afterwards |
|---|---|---|---|
| `pop_max()` | 9 | `[2, 4, 3]` | 4 |
| `top()` | 3 | `[2, 4, 3]` | 4 |
| `pop()` | 3 | `[2, 4]` | 4 |

**Example 3 (added for this bank):** Start from `[7, 1, 7, 2]`. After `pop_max()` returns 7, the stack is `[7, 1, 2]`.

## Constraints

- The values are integers, because the reported interface uses `int`.
- The source gives no limit on the number of calls or on the size of the values.
- The source sets $O(\log N)$ as the target for `popMax`, where $N$ is the number of stored values.
- This bank adds one condition. Memory must stay proportional to the number of values that are stored now, even after a long run of calls.

## Variants

1. **Different name:** One onsite interface calls the top lookup `peek` instead of `top`. The other four operations keep their names. In this bank, `MaxStack` offers both names.
2. **Min Stack style screen:** One Senior phone screen asked for a design in the style of Min Stack with $O(1)$ operations. The one-hour session was split evenly between a resume discussion and coding. The report does not list the exact operations, so ask which ones must take constant time. In this bank, the class is `MinStack` with `push`, `pop`, `top` and `get_min`.

## Follow-ups

The source shows only the titles of the first two follow-ups. Their wording here is this bank's reading of those titles.

1. **popMax is not a frequent call:** How does the design change when `popMax` is rare and the other operations are frequent? Implement `RarePopMaxStack` with the same five operations.
2. **Concurrency:** Several threads share one stack. Implement `ThreadSafeMaxStack` with the same five operations, plus `pop_or_none()` and `pop_max_or_none()`, which return `None` when the stack is empty.
3. **Cost of each operation (added for this bank):** Can `push` and `popMax` both take constant time?

## Assumptions

- **Ties:** `pop_max()` removes the most recently pushed copy of the maximum. The source states this rule and advises confirming it with the interviewer.
- **Empty stack:** `pop`, `top`, `peek`, `peek_max`, `pop_max` and `get_min` raise `IndexError`. The source does not say what happens.
- **Input type:** `push` accepts integers of any size, including zero and negative values. It raises `TypeError` for anything else, including booleans and floats, and the stack stays unchanged.
- **Names:** The Python methods use snake_case. The behavior is the same as in the reported interface.
- **Min Stack variant:** `get_min()` returns the smallest value and removes nothing. No operation removes the minimum from the middle.
- **Threads:** Each single call must be atomic, which means that no other thread sees it half done. A pair of separate calls has no such promise. Calls do not wait for new values.
