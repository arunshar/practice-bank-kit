# t021: House robber series

**Metadata:** kind: coding | topic: dynamic programming on 1-D arrays and grids | roles: SWE | level: untagged | round: not shown | reported month: not shown | mentions: 1 (single report) | difficulty: medium

**Source:** a reported Databricks interview (month not shown). Only a two-line summary was available. It gives the street task and names two follow-ups, a circular street and a binary tree. It shows no examples, no limits and no function signature, so the wording, the signatures and the numbers below were written for this bank.

## Problem

Houses stand in a row along a straight street. House `i` holds `nums[i]` units of money. Two houses are neighbors when their positions differ by exactly 1.

You may collect the money from any set of houses, as long as no two of them are neighbors. A house gives all of its money or none of it.

**Base task:** Return the largest total that you can collect.

**Function to write:** `max_loot_row(nums) -> int`

## Examples

The source shows no examples. All of these were written for this bank.

| Example | nums | Answer | Reason |
|---|---|---|---|
| 1 | `[2, 7, 9, 3, 1]` | `12` | Houses 0, 2 and 4 give 2 + 9 + 1. |
| 2 | `[1, 2, 3, 1]` | `4` | Houses 0 and 2 give 1 + 3. |
| 3 | `[10, 1, 1, 10]` | `20` | Houses 0 and 3 are not neighbors, and two houses in a row may be left out. |
| 4 | `[3, 4, 3, 0]` | `6` | Houses 0 and 2 beat the richest house. |
| 5 | `[4, 9]` | `9` | The two houses are neighbors. |
| 6 | `[7]` | `7` | The only house can be used. |
| 7 | `[]` | `0` | There is nothing to collect. |

## Constraints

The source shows no limits. This bank uses the following limits, which are a choice.

- `0 <= len(nums) <= 100000`
- Every amount is an integer of at least 0.
- A tree in variant 2 has at most 100000 houses, and it may be one long path.

## Variants

The source names variants 1 and 2 as follow-ups to the base task. Variants 3 and 4 were added for practice. All example data here belongs to this bank.

1. **Circular street (from the source):** The houses now stand around a closed ring, so the last house is also a neighbor of house `0`. Write `max_loot_circle(nums) -> int`.

   | nums | Answer | Reason |
   |---|---|---|
   | `[2, 3, 2]` | `3` | Houses 0 and 2 are neighbors on the ring. |
   | `[1, 2, 3, 1]` | `4` | Houses 0 and 2 give 1 + 3. |
   | `[5, 1, 1, 5, 1, 1]` | `10` | Houses 0 and 3 give 5 + 5. |
   | `[10, 1, 1, 10]` | `11` | The two rich houses are now neighbors. |

2. **Binary tree (from the source):** Each house is a node of a binary tree, and two houses are neighbors when one is the parent of the other. A tree is `None` when it is empty. Otherwise it is a tuple `(amount, left, right)`, where `left` and `right` are trees. Write `max_loot_tree(root) -> int`.

   | root | Answer | Reason |
   |---|---|---|
   | `(3, (2, None, (3, None, None)), (3, None, (1, None, None)))` | `7` | The root and its two grandchildren give 3 + 3 + 1. |
   | `(3, (4, (1, None, None), (3, None, None)), (5, None, (1, None, None)))` | `9` | The two children of the root give 4 + 5. |
   | `(10, (1, (1, (10, None, None), None), None), None)` | `20` | The top and bottom of this path are not neighbors. |

3. **Report the houses:** Return the chosen house indices on the ring in increasing order. Write `choose_houses_circle(nums) -> list[int]`. For `[1, 2, 3, 1]` the answer is `[0, 2]`.
4. **Wider spacing:** Two chosen houses must be more than `gap` steps apart, counted along the shorter way around the ring. Write `max_loot_circle_with_gap(nums, gap) -> int`. For `[5, 1, 1, 5, 1, 1]`, the answer is `10` with `gap = 2` and `5` with `gap = 3`.

## Follow-ups

The source names only the first two. The others were added for practice.

1. The street is circular. How does your method change? Code it as variant 1.
2. The houses form a binary tree. How does your method change? Code it as variant 2.
3. Argue aloud that your method is correct, and state its time and memory cost.
4. What changes if a house can hold a negative amount?
5. The houses arrive one at a time, and you do not know how many will come. How do you report the ring answer after each arrival?
6. The street is too long for one machine, or the amount in one house changes often. What do you store so that you do not start over?
7. The neighbor relation is now an arbitrary graph. Does your method still work?

## Assumptions

- **Return value:** The function returns the best total. Only variant 3 returns the houses.
- **Empty input:** The total is `0` for an empty street, an empty ring and an empty tree. The list of chosen houses is empty.
- **One house on a ring:** The house is not its own neighbor, so it can be used.
- **Two houses on a ring:** They are neighbors, so at most one can be used.
- **Tree neighbors:** Only a parent and its child are neighbors. Two children of the same parent may both be used.
- **Zero amounts:** A house with `0` may be chosen or skipped. Both choices are accepted in variant 3.
- **Ties:** Totals do not depend on ties. In variant 3, any valid set with the largest total is accepted.
- **Spacing rule:** The distance between ring houses `i` and `j` is `min(|i - j|, n - |i - j|)`. A distance equal to `gap` is not allowed, and `gap + 1` is allowed. So `gap = 1` is the ring task and `gap = 0` allows every house.
- **Invalid input:** A negative amount, a negative `gap`, a boolean or any other non-integer raises `ValueError`. A tree node that is neither `None` nor a tuple of length 3 also raises `ValueError`.
- **Input safety:** The functions do not change the input.
- **Round length:** The source does not state it. Use 45 minutes for a drill that covers the base task and variants 1 and 2.
