# u014: Construct a quad tree from a binary grid

**Kind:** coding | **Topic:** spatial structures (k-d tree, quadtree, geohash, nearest neighbor) | **Roles:** Software Engineer | **Level:** not stated | **Round:** online assessment and onsite coding | **Reported:** May 2026 and Jun 2026 (last asked 6 Jun 2026) | **Mentions:** 2 | **Difficulty:** medium

**Source:** a reported Uber interview (Jun 2026). The full problem page was available.

## Problem

You receive a square grid of 0 and 1 with n rows and n columns, where n is a power of 2. Describe the grid with a quad tree and return its root.

Each node of the tree stands for one square region, and the root stands for the whole grid.

- When all cells of the region hold the same value, the node is a leaf.
- Otherwise the node is internal. It has exactly four children, which stand for the top-left, top-right, bottom-left and bottom-right quarters of the region.

Each node has the fields `val`, `isLeaf`, `topLeft`, `topRight`, `bottomLeft` and `bottomRight`. A leaf has `val` true for 1 and false for 0, and its four children are null. Every internal node has `val` false, so that each grid has one expected output.

```python
def construct(grid) -> Node: ...
```

## Examples

The first two examples come from the source. The third was written for this bank.

**Example 1:** `grid = [[0,1],[1,0]]`. The root has val false and isLeaf false. Its children are all leaves.

| Child | val | isLeaf |
|---|---|---|
| topLeft | false | true |
| topRight | true | true |
| bottomLeft | true | true |
| bottomRight | false | true |

**Example 2:** `grid = [[1,1],[1,1]]`. All cells match, so the answer is one leaf with val true and four null children.

**Example 3:** the grid is

```
1 1 0 0
1 1 0 0
0 0 0 1
0 0 1 1
```

The root is internal. Its topLeft child is a leaf with val true. Its topRight and bottomLeft children are leaves with val false. Its bottomRight child is internal, and the four leaves below it are false, true, true, true in the usual order.

## Constraints

- The grid has n rows and n columns.
- 1 <= n <= 64, and n is a power of 2.
- Each cell is 0 or 1.

## Variants

1. **Any integers, and your own node class:** Some rounds drop the 0 and 1 limit and ask you to define the node yourself. A region is a leaf only when all its values are equal. Write `construct_values(grid)`.

## Follow-ups

1. **Reverse construction (from the source):** Given the root of a quad tree, rebuild the two-dimensional array. Write `rebuild_grid(root, side)`.
2. **Repeated scans (from a hint in the source):** How do you avoid reading the same cells again at each level?
3. **Side length (from a hint in the source):** Why does it matter that n is a power of 2, and what would you do when it is not?
4. **Point update (written for this bank):** One cell of the grid changes. How do you update the tree without building it again?
5. **Larger data (written for this bank):** The grid does not fit in memory. How do you build the tree?

## Assumptions

- **Internal val:** `construct` sets val to False on every internal node, as the source does for its practice version. Another judge may accept any value there, so ask.
- **Internal val for integers:** `construct_values` sets val to None on every internal node. The source does not state a rule, and False would be easy to confuse with the integer 0.
- **Largest leaves:** A uniform region is one leaf and is never split, so each grid has exactly one correct tree.
- **Smallest region:** A single cell is a leaf, so a 1 by 1 grid gives one leaf.
- **Bad input:** The functions raise ValueError for an empty grid, a grid that is not square, or a side that is not a power of 2. `construct` also rejects any cell other than 0 and 1, and `construct_values` rejects any cell that is not an integer.
- **Size limit:** The code does not enforce n <= 64, and larger powers of 2 also work.
- **Rebuilding needs the side:** The tree does not store n, and one leaf could stand for a grid of any size. `rebuild_grid` therefore takes `side` as an argument.
- **Rebuilt values:** `rebuild_grid` returns integers, so True becomes 1 and False becomes 0.
- **Malformed trees:** `rebuild_grid` raises ValueError when an internal node covers a single cell or lacks a child, or when a leaf has val None. It ignores any children that hang below a leaf.
