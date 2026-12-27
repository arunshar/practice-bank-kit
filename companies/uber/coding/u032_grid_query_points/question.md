# u032: Maximum number of points from grid queries

**Metadata:** kind: coding | topic: heaps, top-k, intervals and sweep line | roles: SWE | level: not given | round: phone screen | reported month: May 2026 (last asked 29 May 2026) | mentions: 1 | difficulty: hard

**Source:** a reported Uber interview (May 2026). A complete but short question page was available, with one example and the limits. It is the well-known problem LeetCode 2503.

A second page may describe the same interview. It gives only a nickname for a phone screen question, and the nickname sounds like the digits 2503 in Mandarin. A reply dated 30 May calls that question quite hard. The match is likely, but it is not confirmed.

## Problem

You receive a rectangular matrix `grid` of integers and a list `queries` of integers.

Treat each query `q` as a separate walk that begins at the top-left cell. One step goes up, down, left or right to a neighboring cell. The walk may stand only on cells whose value is strictly less than `q`, and this rule covers the top-left cell too. Cells may be visited again, but each cell counts once.

For each `q`, find how many different cells the walk can reach. The title calls this count the points of the query.

Implement `max_points(grid, queries)`. It returns a list with one count per query, in the same order as `queries`.

## Examples

**Example 1 (from the source):** The answer is `[5, 8, 1]`.

```text
grid = [[1, 2, 3],
        [2, 5, 7],
        [3, 5, 1]]
queries = [5, 6, 2]
```

- For `q = 5`, the walk reaches the values 1, 2, 3, 2 and 3. The two cells with value 5 are closed.
- For `q = 6`, it reaches every cell except the one with value 7.
- For `q = 2`, it reaches only the top-left cell.

The other examples are mine.

**Example 2:** `grid = [[5, 2, 1], [1, 1, 2]]` and `queries = [3, 5, 6]` give `[0, 0, 6]`. The top-left cell is closed until the query exceeds 5.

**Example 3:** `grid = [[1, 7, 2, 3, 9]]` and `queries = [2, 7, 8, 9, 10]` give `[1, 1, 4, 4, 5]`. The cells with values 2 and 3 are low, but the 7 blocks the way to them.

## Constraints

- The grid has 2 to 1000 rows and 2 to 1000 columns.
- There are 1 to $10^4$ queries.
- Every grid value and every query is between 1 and $10^6$.

## Variants

The source gives no variants. These three are mine, for practice.

1. **Queries arrive one at a time:** The grid is fixed, and each query needs its answer before the next one arrives. Implement the class `GridPointCounter(grid)` with the method `count(q)`.
2. **Smallest query for each cell:** Implement `smallest_queries(grid)`. It returns a matrix of the same shape. Each entry is the smallest integer `q` for which that cell counts. The grid of Example 1 gives `[[2, 3, 4], [3, 6, 8], [4, 6, 6]]`.
3. **Each query has its own start:** Implement `points_from_starts(grid, requests)`. A request is `(row, col, q)`, and its walk begins at that cell. On the grid of Example 1, the requests `[(0, 0, 5), (2, 2, 5), (2, 2, 6), (1, 2, 7)]` give `[5, 1, 8, 0]`.

## Follow-ups

The source page lists no follow-ups. The first one comes from the second page, which may describe the same question. The others are mine.

1. The report says that a plain depth-first search works after many optimizations. Which optimizations would you add, and what do they cost?
2. What changes when the walk may also stand on cells equal to `q`?
3. All values are at most $10^6$. Can you use this limit to do better?
4. What changes when the walk may also step diagonally?
5. What do you do when single grid values change between queries?
6. How would you test your code when the interview editor cannot run it?

## Assumptions

1. **Equality:** A cell with a value equal to `q` is closed, because the source says strictly less.
2. **Start cell:** The start cell follows the same rule. When it is closed, the answer is 0.
3. **Points:** Each reached cell gives one point, however often the walk visits it.
4. **Touching:** Two cells touch only when they share a side. A corner touch does not connect them, and the grid does not wrap around.
5. **Repeated queries:** Queries may repeat and may come in any order. Each one gets its own entry in the result.
6. **Size limits:** The code does not enforce the source limits. It accepts one row, one column or a single cell.
7. **Value range:** The code accepts any integer, including zero and negative values. A float, a string or a bool raises `ValueError`.
8. **Empty input:** No queries give an empty list. A grid without rows or without columns raises `ValueError`, and so do rows of different lengths.
9. **Input changes:** No function modifies its input. A `GridPointCounter` ignores later changes to the caller's grid.
10. **Start positions:** In Variant 3, rows and columns count from 0. A start outside the grid raises `ValueError`, and this includes negative numbers. No requests give an empty list.
