# l087: Tallest tower from blocks with load limits and weights

**Kind:** coding | **Topic:** dynamic programming on sequences, knapsack and intervals | **Roles:** untagged (a linked post title says Staff AI Engineer) | **Level:** Staff (from that title, not confirmed) | **Round:** Onsite (from that title) | **Reported month:** Dec 2026 (date of the linked post, not confirmed) | **Mentions:** 1

**Source:** a reported LinkedIn interview (Dec 2026).

## Problem

You have `n` blocks. Block `i` weighs `B[i]` and can carry a load of at most `A[i]`.

You build one tower with one block on each level. You may use any subset of the blocks, in any order. For every block in the tower, the total weight of all blocks above it must be at most its `A[i]`.

Write `max_levels(capacity, weight)`, where `capacity` is `A` and `weight` is `B`. Return the largest number of levels that a valid tower can have.

In the source, the input is `n`, then a line of `n` integers `A`, then a line of `n` integers `B`. The output is one integer.

## Examples

Both examples come from the source.

| `A` | `B` | Answer |
|---|---|---|
| `[3, 1, 0]` | `[1, 1, 2]` | `2` |
| `[0]` | `[5]` | `1` |

The next two examples are mine.

| `A` | `B` | Answer | Why it is worth checking |
|---|---|---|---|
| `[2, 0]` | `[9, 2]` | `2` | The load equals the limit exactly, and that is allowed. |
| `[0, 0, 0]` | `[4, 4, 4]` | `1` | No block can carry any positive weight. |

## Constraints

The source says that the original post gave no constraints. These limits are the source's own assumption.

- `1 <= n <= 2000`
- `0 <= A[i], B[i] <= 10^9`

## Variants

The source shows no variants. These are my practice variants.

1. Return the tower itself, as block indices from bottom to top, and not only its number of levels. Write `tallest_tower(capacity, weight)`.
2. The limit `A[i]` includes the block's own weight. A block and everything above it must weigh at most `A[i]`. Write `max_levels_own_weight_counts(strength, weight)`.
3. Block `i` also has a height `H[i] >= 0`. Maximize the total height and not the number of blocks. Write `max_total_height(capacity, weight, height)`.

## Follow-ups

The source shows no follow-ups. These are my practice follow-ups.

1. Why is your answer correct? Argue it, and do not rely on the examples.
2. Can you handle `n = 10^5`?
3. What changes when some blocks weigh zero?
4. What changes when the goal is total height (variant 3)?
5. Blocks arrive one at a time, and you must report the best answer after each arrival. What would you do?

## Assumptions

- **Meaning of load:** The load on a block is the total weight of all blocks above it. Its own weight does not count. The source states this as its assumption.
- **Touching the limit:** A load equal to `A[i]` is allowed.
- **Top block:** The top block carries nothing, so any block can be a top block, even with `A[i] = 0`.
- **Zero weight:** A block with `B[i] = 0` is legal and adds no load.
- **Empty input:** The source assumes `n >= 1`. I return `0` for two empty lists.
- **Bad input:** Lists of different lengths and negative values raise `ValueError`.
- **Interface:** The code takes Python lists. It does not read standard input.
- **Ties:** Several towers can reach the same height. Variant 1 accepts any of them.
