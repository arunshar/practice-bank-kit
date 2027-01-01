# u132: Fewest water cells to connect two islands

**Metadata:** kind: coding | topic: shortest paths and grid search | roles: SWE | level: not given | round: phone screen | reported month: Feb 2026 (last asked 2026-02-21) | mentions: 1 | difficulty: medium | listed frequency: single report

**Source:** a reported Uber interview (Feb 2026). The full question page was available, with limits and two worked examples. It gave no function name, so the names below are mine.

## Problem

You receive a square grid of `n` rows and `n` columns. A cell holds `1` for land or `0` for water.

An island is a largest possible group of land cells that are joined through their sides. The grid holds exactly two islands.

You may turn water cells into land. Return the smallest number of water cells that you must turn so that the two islands become one.

Implement `fewest_flips(grid)`, where `grid` is a list of rows and each row is a list of integers.

## Examples

The first two examples come from the source. The last two are mine.

| # | `grid` | Result | Reason | Origin |
|---|---|---|---|---|
| 1 | `[[0, 1], [1, 0]]` | 1 | Turning either water cell joins the two corners. | source |
| 2 | `[[0, 1, 0], [0, 0, 0], [0, 0, 1]]` | 2 | The islands are two rows and one column apart, so two cells lie between them. | source |
| 3 | `[[1, 0, 0, 1], [1, 0, 0, 0], [1, 1, 0, 1], [0, 0, 0, 1]]` | `ValueError` | There are three islands, so the input breaks the rule. | bank |
| 4 | see below | 1 | The inner island sits in the middle of a closed ring. | bank |

Example 4 is this grid:

```text
1 1 1 1 1
1 0 0 0 1
1 0 1 0 1
1 0 0 0 1
1 1 1 1 1
```

## Constraints

These limits come from the source.

- `2 <= n <= 100`, and every row has `n` cells.
- Each cell is `0` or `1`.
- The grid holds exactly two islands.

## Variants

The source lists no variant. I added these two for practice.

1. **Show the cells:** Return one smallest set of water cells that connects the islands, as a list of `(row, column)` pairs. The cells form a path from one island to the other, and the list follows that path. Write `connecting_cells(grid)`. Any smallest set is accepted.
2. **Two or more islands:** The grid now holds at least two islands. Return the smallest number of water cells that joins some pair of them, where you choose the pair. Write `fewest_flips_any_pair(grid)`.

## Follow-ups

The first follow-up comes from the source's preparation notes. I added the others.

1. Suppose you start a separate search from every land cell of one island. What does that cost, and how can you do better?
2. Does the answer change if diagonal neighbors also count as joined?
3. Each water cell now has its own price. How do you find the cheapest connection?
4. The grid is far larger than the gap between the islands. How can you look at fewer water cells?
5. There are many islands, and all of them must become one. Is the same method enough?

## Assumptions

- **Joined cells:** Only cells that share a side are joined. The source does not say so directly, but its first example needs this rule. With diagonal joins, that grid would hold one island.
- **Number of islands:** `fewest_flips` and `connecting_cells` raise `ValueError` when the grid does not hold exactly two islands. `fewest_flips_any_pair` raises it for fewer than two.
- **Smallest answer:** Two different islands never share a side, so the answer is at least 1.
- **Grid shape:** The source promises a square grid. The code accepts any rectangle with at least one cell, and it raises `ValueError` for an empty grid or for rows of different lengths.
- **Cell values:** Every cell must be the integer `0` or `1`. Any other value raises `ValueError`, and so does a boolean or the text `"1"`.
- **Size limits:** The code does not enforce the upper limit of 100.
- **Input safety:** No function changes `grid`.
