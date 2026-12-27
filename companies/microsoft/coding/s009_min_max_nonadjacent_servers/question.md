# s009: Pick k non-adjacent servers with the smallest possible largest value (House Robber IV)

**Metadata:** kind: coding | topic: binary search on index and on answer | roles: SWE | level: SWE II | round: online assessment on HackerRank, one of two coding questions | reported month: Sep 2026 and Oct 2026 | mentions: 2 | difficulty: medium

**Source:** This comes from reported Microsoft interviews (Sep 2026 and Oct 2026). The source gives a short restated task and one example. It does not show the original assessment text or the hidden tests. It says that the task is LeetCode 2560 (House Robber IV) with servers in place of houses. The trend guide says that this question came in a pair with s010.

## Problem

A row holds `n` servers, and server `i` has the integer value `values[i]`. Servers `i` and `i + 1` are neighbors.

Choose exactly `k` servers so that no two chosen servers are neighbors. The score of a choice is the largest value among the chosen servers. The sum of the values does not matter.

**Base task:** Return the smallest score that any valid choice can have.

**Function to write:** `min_largest_value(values, k) -> int`

## Examples

Example 1 comes from the source. The other examples were written for this bank.

| Example | values | k | Answer | Reason |
|---|---|---|---|---|
| 1 (source) | `[2, 3, 5, 9]` | 2 | `5` | Servers 0 and 2 have values 2 and 5. |
| 2 | `[6, 1, 4, 8, 2]` | 2 | `2` | Servers 1 and 4 have values 1 and 2. |
| 3 | `[6, 1, 4, 8, 2]` | 3 | `6` | Only servers 0, 2 and 4 fit, and their largest value is 6. |
| 4 | `[4, 4, 4, 4]` | 2 | `4` | Every server has the same value. |
| 5 | `[5]` | 1 | `5` | There is only one choice. |

## Constraints

The source states a nonempty list, positive values and a `k` that can be satisfied. It gives no size limits, but it warns that hidden tests reject slow solutions. This bank uses these limits, which are a choice.

- `1 <= n <= 100000`
- `1 <= values[i] <= 10**9`
- `1 <= k <= (n + 1) // 2`

## Variants

Variant 1 comes from the source. Variants 2 to 5 were added for practice.

1. **At least k:** The public problem asks for at least `k` servers, and the assessment asks for exactly `k`. Decide whether the answer can differ, and explain why.
2. **Report the servers:** Return the indices of a best choice of exactly `k` servers, in increasing order. When several choices have the best score, return the one whose index list comes first in dictionary order. Write `choose_servers(values, k) -> list[int]`. For `[6, 1, 4, 8, 2]` and `k = 2` the answer is `[1, 4]`.
3. **Wider spacing:** The indices of any two chosen servers must differ by at least `gap`. The base task has `gap = 2`. Write `min_largest_value_with_gap(values, k, gap) -> int`. For `[2, 3, 5, 9]`, `k = 2` and `gap = 3` the answer is `9`.
4. **Servers on a ring:** Server `n - 1` is also a neighbor of server `0`. Write `min_largest_value_on_ring(values, k) -> int`. For `[1, 7, 3, 9, 2]` and `k = 2` the answer is `3`.
5. **Every k at once:** Return a list that holds the base answer for `k = 1, 2, ..., (n + 1) // 2`, in that order. Write `min_largest_for_every_k(values) -> list[int]`. For `[6, 1, 4, 8, 2]` the answer is `[1, 2, 6]`.

## Follow-ups

The source reports no follow-up questions. These were added for practice.

1. Prove that your method gives the right answer.
2. The values can now be decimal numbers. What changes?
3. The values reach $10^{18}$ while `n` stays small. What do you change?
4. What do you return when `k` servers cannot be chosen?
5. The score is now the sum of the chosen values. Does the same method work?

## Assumptions

- **Exactly k:** The base task chooses exactly `k` servers, as the assessment says.
- **Neighbors:** Only indices that differ by 1 are neighbors in the base task. Indices that differ by 2 are allowed together.
- **Ties:** Equal values are separate servers. A chosen server may have a value equal to the score, because the score is the largest chosen value.
- **Choice that does not exist:** The source does not cover this case. The functions raise `ValueError` when `values` is empty, when `k < 1`, or when `k` is larger than the most servers that fit. In a real assessment, follow the return value that the assessment states.
- **Value types:** Values and `k` must be integers, and other types raise `ValueError`. `True` and `False` are rejected too. The source promises positive values, but zero and negative integers also work here.
- **Gap:** `gap` must be an integer of at least 1. With `gap = 1` any set of servers is allowed. Two indices that differ by exactly `gap` are allowed together.
- **Ring of one or two:** A single server is not its own neighbor, so it can be chosen. Two servers on a ring are neighbors, so only one can be chosen.
- **Input safety:** The functions do not change `values`.
