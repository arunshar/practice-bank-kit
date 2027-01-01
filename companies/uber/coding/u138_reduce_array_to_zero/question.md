# u138: Can range queries reduce an array to zeros

**Metadata:** kind: coding | topic: arrays, hashing and prefix sums | roles: SWE | level: not given | round: online assessment | reported month: Mar 2026 (last asked 2026-03-08) | mentions: 1 | difficulty: medium | listed frequency: single report

**Source:** a reported Uber interview (Mar 2026). The source gives a full statement, three examples with reasons, the limits and one extension.

## Problem

You get an array `nums` of integers that are at least 0, and a list `queries`. Each query is a triple `[left, right, value]`.

A query acts on every index from `left` to `right`, both included. At each of these indexes you may lower the number by any whole amount from 0 to `value`. You choose the amount for each index on its own, so the amounts inside one query can differ.

Every query is applied once. Return `True` if the choices can be made so that every number ends at exactly 0, and `False` otherwise.

Implement `can_reach_zero(nums, queries)`.

## Examples

The first three examples come from the source. The others are mine.

| `nums` | `queries` | Answer | Reason |
|---|---|---|---|
| `[1, 0, 1]` | `[[0, 2, 1]]` | `True` | Lower the indexes 0 and 2 by 1, and lower index 1 by 0. |
| `[4, 3, 2, 1]` | `[[1, 3, 2], [0, 2, 1]]` | `False` | Index 0 can go down by at most 1, and it starts at 4. |
| `[2, 2]` | `[[0, 1, 1], [0, 1, 1]]` | `True` | Each index can go down by 1 twice. |
| `[0, 3, 0]` | `[[1, 1, 5]]` | `True` | The query may take 3 of its 5. |
| `[1, 1, 1]` | `[[0, 1, 9]]` | `False` | No query covers index 2. |

## Constraints

These limits come from the source.

- `1 <= len(nums) <= 10^5`
- `0 <= nums[i] <= 10^9`
- `0 <= len(queries) <= 10^5`
- `0 <= left <= right < len(nums)`
- `0 <= value <= 10^4`

## Variants

1. **Fewest leading queries (source):** The queries must be used in the given order, and you may stop early. Return the smallest `k` such that the first `k` queries are enough. Return -1 when all of them together are not enough. Write `fewest_leading_queries(nums, queries)`. For `nums = [2, 0, 1]` and `queries = [[0, 0, 1], [2, 2, 1], [0, 1, 1], [0, 2, 4]]`, the answer is 3. This example is mine.
2. **Most queries removed (mine):** Every query has the value 1, so it is only a pair `[left, right]`. Return the largest number of queries that you can delete so that the others are still enough. Return -1 when all of them together are not enough. Write `most_removable_queries(nums, ranges)`. For `nums = [1, 2, 1]` and `ranges = [[0, 1], [1, 2], [0, 2], [1, 1]]`, the answer is 2.

## Follow-ups

All of these are mine.

1. Solve variant 1 with a different method. The coding form is `fewest_leading_queries_second_method(nums, queries)`.
2. Each query must lower all indexes of its range by the same amount. Does your method still work?
3. Queries are added and removed while the program runs, and you must give the answer after every change. What would you use?
4. Return the amounts that you chose, and not only `True`.
5. Can a total in your code overflow a 32-bit integer?

## Assumptions

- **Exactly zero:** A number may not go below 0. This never blocks a solution, because each amount may be smaller than `value`.
- **Early zeros:** An array of zeros needs no query, so the base answer is `True` and variant 1 gives 0. Variant 2 can then delete every query.
- **Useless queries:** In variant 1, every query before the last needed one counts, even if it does not help.
- **Order in variant 2:** The pairs may come in any order, and two equal pairs are two different queries.
- **Empty array:** The source starts at length 1. This bank also accepts an empty array with no queries, and the base answer is `True`. Any query on an empty array has an invalid range.
- **Invalid input:** A negative number, a range outside the array, `left > right`, a negative `value`, a query of the wrong length and a value that is not an integer raise `ValueError`. A Boolean does not count as an integer.
- **Upper limits:** The code does not check the largest sizes or values.
- **Side effects:** No function changes its input.
