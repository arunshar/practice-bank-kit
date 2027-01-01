# g144: Remove one link from a gold chain, then cut the rest into two pieces of equal weight

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE, level not stated (full-time), round onsite coding (interview 1), 45 minutes, last asked Apr 2026, mentions 1, difficulty medium.

**Source:** a reported Google interview (Apr 2026). The page rates the frequency as a single report. It gives no examples. Variant 1 covers how this question differs from LC 724.

## Problem

A gold chain is a list of links, and `a[i]` is the weight of link $i$. You do two things, in this order.

1. Remove exactly one link. The links on both sides of it are joined, so you have one chain that is one link shorter.
2. Cut this new chain at exactly one place, which gives two pieces. Both pieces must have the same total weight.

Return `true` when some choice of the removed link and the cut works.

Write `can_split_after_removal(weights: Sequence[int]) -> bool`.

**Follow-up from the source:** Return every pair of a removed link and a cut that works. Write `find_remove_cut_pairs(weights) -> list[tuple[int, int]]`. In a pair `(removed, cut)`, `removed` is the index of the link, counted from 0. The number `cut` says how many links the left piece has after the link is removed.

## Examples

All of these are mine.

| # | weights | possible? | all pairs | reason |
|---|---|---|---|---|
| 1 | `[1, 2, 3, 3]` | true | `[(2, 2), (3, 2)]` | Removing either 3 leaves `[1, 2, 3]`, which cuts into 3 and 3 |
| 2 | `[2, 5, 2]` | true | `[(1, 1)]` | The cut is exactly where the 5 was |
| 3 | `[9, 3, 1, 2]` | true | `[(0, 1)]` | `[3, 1, 2]` cuts into 3 and 3 |
| 4 | `[4, 1, 2, 1]` | false | `[]` | No removal leaves a chain that cuts evenly |
| 5 | `[1, 1]` | false | `[]` | One link is left, so there is nothing to cut |

## Constraints

- The source gives no limits. I design for up to $10^5$ links.
- Weights are positive integers, as the source's notes suggest.

## Variants

These are mine, for practice.

1. **The cut must be where the link was:** Find the one link whose left side and right side weigh the same. This is LC 724 with positive weights and with a link required on both sides. Write `balance_link(weights)`, which returns the index or `None`.
2. **Weights can be zero or negative:** Return all pairs again. Write `find_remove_cut_pairs_any_weights(weights)`.

**Example for variant 2:** `[1, 0, 1, 5]` gives `[(3, 1), (3, 2)]`, because the 0 can be on either side of the cut.

## Follow-ups

The source's own follow-up is listed under Problem. These are mine.

1. Cut the shorter chain into $p$ equal pieces. Return each link whose removal makes this possible. Write `removals_for_equal_pieces(weights, pieces)`.
2. What is the worst-case time of your yes/no version? Can you guarantee $O(n \log n)$ for every input?
3. Removing a link is now optional. What changes?
4. The weights are decimal numbers, such as 0.1 grams. What changes?

## Assumptions

- **No empty piece:** Each piece has at least one link, so a chain with fewer than three links gives `false`. The source's notes ask for this.
- **One cut, listed once:** Cutting just before the removed link and just after it gives the same two pieces. The pair appears only once.
- **Equal links:** Two links of the same weight at different places are different removals, as in Example 1.
- **Order of the pairs:** Pairs are sorted by `removed`, and then by `cut`.
- **Bad input:** A weight of 0 or less raises `ValueError`, except in variant 2. A `pieces` value below 2 raises `ValueError`. The code does not check that weights are integers.
