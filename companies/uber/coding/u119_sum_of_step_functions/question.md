# u119: Add two step functions given as time and value checkpoints

**Metadata:** kind: coding | topic: two pointers and sliding window | roles: SWE | level: untagged | round: onsite coding | reported month: May 2026 (last asked 13 May 2026) | mentions: 1 | difficulty: medium | listed frequency: single report

**Source:** a reported Uber interview (May 2026). A full question page was available. It lists one related report, a software engineer onsite from Apr 2026, and only its title was visible. That title calls the coding task ambiguous, so settle the meaning of a checkpoint before you write code.

## Problem

A step function gives a value for every moment in time, and the value changes only at certain timestamps. You get it as a list of checkpoints `[t, v]`, sorted by `t`.

A checkpoint describes the segment that **ends** at `t`. The value `v` holds from just after the previous checkpoint up to `t`, and `t` itself is included. The first value holds for all earlier times too. After the last checkpoint the function is not defined, and it counts as 0 in a sum.

You get two such functions, `a` and `b`. Add them, and return the sum in the same checkpoint form. The result has one checkpoint for each distinct timestamp that appears in `a` or `b`. Keep a checkpoint even when the next segment has the same value.

Write `add_step_functions(a, b) -> list[list[int]]`.

## Examples

Examples 1 to 3 come from the source. Examples 4 and 5 are mine.

| # | `a` | `b` | Result |
|---|---|---|---|
| 1 | `[[1,3],[3,1],[5,3],[6,4],[10,1]]` | `[[2,3],[6,3],[11,2]]` | `[[1,6],[2,4],[3,4],[5,6],[6,7],[10,3],[11,2]]` |
| 2 | `[[5,1]]` | `[[5,2]]` | `[[5,3]]` |
| 3 | `[]` | `[[1,7],[4,2]]` | `[[1,7],[4,2]]` |
| 4 | `[[4,5]]` | `[[9,-5]]` | `[[4,0],[9,-5]]` |
| 5 | `[[2,1],[7,1]]` | `[[7,4]]` | `[[2,5],[7,5]]` |

The source also spells out the segments of example 1:

| Function | Segments |
|---|---|
| `a` | 3 up to time 1, then 1 on (1, 3], 3 on (3, 5], 4 on (5, 6], 1 on (6, 10] |
| `b` | 3 up to time 2, then 3 on (2, 6], 2 on (6, 11] |

In example 1, `a` has ended after time 10, so the last checkpoint holds only the value of `b`. In examples 1 and 5, two neighboring checkpoints have the same value and both stay.

## Constraints

These come from the source.

- `0 <= len(a), len(b) <= 10^5`
- `0 <= t <= 10^9` for every timestamp
- `-10^4 <= v <= 10^4` for every value
- The timestamps of one input strictly increase.

## Variants

1. **Any number of functions (from the source):** You get `k` step functions with `N` checkpoints in total. Write `add_many_step_functions(functions)`. For `[[2,1],[5,4]]`, `[[5,10]]` and `[[3,7],[5,0]]` the answer is `[[2,18],[3,21],[5,14]]`. This example is mine.
2. **Inputs that do not fit in memory (mine):** Each of the `k` functions is a stream that you can read only once. Write `iter_sum_of_step_functions(functions)`, which returns an iterator over the same checkpoints and keeps little in memory.
3. **Shortest form (mine):** Write `drop_repeated_values(function)`, which returns the shortest list of checkpoints for the same function. The result of example 1 becomes `[[1,6],[3,4],[5,6],[6,7],[10,3],[11,2]]`.
4. **Values that start at the checkpoint (mine):** Now `[t, v]` means that the value `v` starts at `t` and holds until just before the next checkpoint. The function is 0 before its first checkpoint, and it keeps its last value forever. Write `add_functions_that_start_at_checkpoints(a, b)`. The inputs of example 1 then give `[[1,3],[2,6],[3,4],[5,6],[6,7],[10,4],[11,3]]`.

## Follow-ups

The first one comes from the source. The others are mine.

1. What is the running time for `k` functions, and how does it compare with adding them one after another?
2. Many callers ask for the value of one function at a given time. Write `value_at(function, time)`.
3. What changes when you want the maximum or the product of the functions?
4. What can go wrong when the values are floating-point numbers?
5. How would you test the code without an answer key?

## Assumptions

- **End of a function:** The value at the last timestamp still counts. At any later time the function contributes 0.
- **Empty input:** An empty list is a function that contributes 0 everywhere. The sum of two empty lists, and the sum of no functions, is `[]`.
- **Equal timestamps:** When several inputs have a checkpoint at the same time, the result has one checkpoint for that time.
- **Shortest form:** The last checkpoint stays even when its value is 0, because it marks where the function ends.
- **Bad input:** A checkpoint that is not a pair of integers raises `ValueError`, and so do timestamps of one input that do not strictly increase. A boolean is not accepted as an integer. `iter_sum_of_step_functions` raises the error when it reaches the bad checkpoint, so earlier results may already be out.
- **`value_at`:** It trusts that the function follows the rules and does not check them.
- **Limits:** The code does not enforce the limits on length, timestamps and values.
- **Output:** The result is a new list of two-element lists. No function changes its input, except that reading uses up an iterator.
