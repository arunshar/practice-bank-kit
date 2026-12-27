# f032: Turn one number into another with add, double and halve

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged | **Round:** phone screen | **Reported:** Jun 2026 (last asked 17 Jun 2026) | **Mentions:** 1

**Source:** a reported Snowflake interview (Jun 2026). The full page was available, but it is short. It gives the three operations, the task and two points to clarify. It has no example inputs, so every example below is ours.

## Problem

You have three operations on a positive integer `n`.

- `add` replaces `n` with `n + 2`.
- `dub` replaces `n` with `n * 2`.
- `split` replaces `n` with `n / 2`, rounded down.

Write `func(a, b)`. It takes two positive integers and returns a list of operations that turns `a` into `b` when they run in order. Any valid list is accepted, and it does not have to be the shortest one.

Return the operations as the strings `"add"`, `"dub"` and `"split"`.

## Examples

The source gives no examples. These four are ours, and each one shows one valid answer out of many.

| a | b | One valid answer | Values visited |
|---|---|---|---|
| 10 | 7 | `["split", "add"]` | 10, 5, 7 |
| 3 | 8 | `["dub", "add"]` | 3, 6, 8 |
| 5 | 5 | `[]` | 5 |
| 1 | 2 | `["dub"]` | 1, 2 |

## Constraints

- `a` and `b` are positive integers. The source gives no upper limit.
- Every value along the way must also be a positive integer.
- For `func`, the tests use `a` up to $10^{12}$ and `b` up to 3000.

## Variants

The source lists no variants. These are ours, and the tests cover them.

1. **Replay:** Write `replay(start, operations)`, which returns every value visited, beginning with `start`. It raises `ValueError` for an unknown name or a step that gives 0.
2. **Short list for large numbers:** Write `short_sequence(a, b)`. Its list may have at most `a.bit_length() + 2 * b.bit_length()` operations. The tests use numbers with 2000 bits.
3. **Fewest operations:** Write `shortest_sequence(a, b)`, which returns a valid list of the smallest possible length.
4. **Bounded values:** Write `shortest_sequence(a, b, limit)`. No visited value may be greater than `limit`, and the list must be the shortest one under that rule.

## Follow-ups

The source tells the candidate to clarify the first two points. The other three are ours.

1. Is any valid path acceptable, or must it be the shortest?
2. Are the values in between bounded? What changes if no value may exceed the larger of `a` and `b`?
3. Can you prove that your code always stops and that a path exists for every pair?
4. How long is your list when `b` is one billion, and can you make it shorter?
5. How would you test a function that has many correct answers?

## Assumptions

1. **Output form:** The source does not say whether to return names or values. We return operation names, and `replay` turns them into values.
2. **Value 0:** `split` on 1 gives 0, which is not positive. That step is not allowed, even in the middle of a path.
3. **Equal inputs:** When `a` equals `b`, `func` and the two variants return an empty list.
4. **Bounds:** `func` has no cap on the values in between. A caller who needs a cap uses `limit`.
5. **Limit rule:** A value equal to `limit` is allowed. A `limit` smaller than `a` or `b` raises `ValueError`.
6. **Ties:** Several lists can have the same smallest length, and any one of them is accepted.
7. **Bad input:** Zero, negative numbers, booleans, floats and strings raise `ValueError`.
