# m017: Sum of search tree values in a range, then average and repeated queries

**Metadata:** kind coding | topic trees, tries and linked lists | difficulty easy (one new grad report calls it medium) | roles SWE, MLE | level new grad and L6 | round phone screen and onsite coding | reported Aug 2026 | mentions 3

**Source:** a reported Meta interview (Aug 2026). One source gives a full statement with an example and limits. Two others give only a short summary with notes. The new grad account is from Aug 2026, but it describes an onsite from Oct 2025, where this was the first question of the third coding round.

## Problem

The input is a binary search tree, given by its root, together with two integers `low` and `high`. Every value in a node's left subtree is smaller than the node's value, and every value in its right subtree is larger. Add up every value `v` in the tree that satisfies `low <= v <= high`, and return the total.

Write `range_sum(root, low, high)`. A node has the fields `val`, `left` and `right`, and a missing child is `None`.

## Examples

All rows except the last use the tree `[10, 5, 15, 3, 7, null, 18]`, written level by level. The first row is from the source, and the other rows are mine.

| Tree | `low` | `high` | Result | Reason |
|---|---|---|---|---|
| source tree | 7 | 15 | 32 | 7 + 10 + 15 = 32, and both ends count. |
| source tree | 0 | 100 | 58 | Every node is in range. |
| source tree | 3 | 3 | 3 | The range holds one value. |
| source tree | 6 | 14 | 17 | 7 + 10 = 17, and neither end is in the tree. |
| source tree | 8 | 9 | 0 | No node is in range. |
| source tree | 15 | 7 | 0 | The range is reversed, so it is empty. |
| `[0]` | 0 | 0 | 0 | The one value in range is 0. |

## Constraints

- The tree has 1 to $2 \cdot 10^4$ nodes.
- Node values are integers from 0 to $10^5$.
- The source does not limit the height, so the tree may be one long chain.
- The source budgets 40 minutes for the round. It advises having the base function written in under 5 minutes.
- The tests count the nodes whose value you read. Reading the whole tree for a narrow range fails.

## Variants

Both variants come from the source. The names and the exact contracts are mine.

1. **Average (code required):** Return the mean of the in-range values. Write `range_average(root, low, high)`. For the source tree with `low = 7` and `high = 15`, the result is 32 / 3. For `low = 8` and `high = 9`, the result is `None`.
2. **Many ranges on one fixed tree:** The tree stays the same while the ranges change. The new grad candidate only had to explain this part. Here you also write it, as the class `FixedTreeRanges(root)` with the methods `range_sum(low, high)` and `range_average(low, high)`. A query must not read the tree again.

## Follow-ups

These come from the source:

1. How does the search tree order reduce the work, and what is the running time?
2. How would you speed up many range queries on the same tree?
3. One L6 onsite paired this problem with a streaming interface that returns the product of the last K values. That problem has its own entry, m077. How would you sketch it?

These are mine:

4. What changes when values are inserted and deleted between queries?
5. What changes when the tree may hold equal values?
6. Can you use constant extra space for the base problem?

## Assumptions

- **Range ends:** Both ends are inclusive. A range with `low == high` can match one node.
- **Reversed range:** The source does not cover `low > high`. I treat it as an empty range and do not raise an error.
- **Nothing in range:** The sum is 0. The source does not define the average here, so I return `None`. An average of `0.0` means that values were found and their mean is zero.
- **Average type:** The average is a float, computed as the exact integer sum divided by the count.
- **Empty tree:** The source promises at least one node. I also accept `None` as the root and treat it as a tree with no values.
- **Value limits:** The code also accepts negative integers and values above $10^5$.
- **Equal values:** The source says strictly smaller and strictly larger, so values are distinct.
- **Broken trees:** `FixedTreeRanges` reads every node once, so it checks the order and raises `ValueError` for a wrong order or a repeated value. `range_sum` and `range_average` trust the input, because a full check would read the whole tree.
- **Later edits:** `FixedTreeRanges` answers for the tree as it was at construction. It does not see later changes.
