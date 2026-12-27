# g107: Flower placement on a grid with house adjacency rules

**Metadata:** kind coding, topic backtracking and recursion, roles SWE, level not stated, round onsite coding (45 minutes), reported month May 2026, mentions 1.

**Source:** a reported Google interview (May 2026).

## Problem

You get an $N \times N$ grid. A cell marked `H` is a house. A cell marked `0` (digit) or `O` (letter) is empty, and you may plant one flower `F` on it. You cannot plant on a house.

A placement is valid when both of these rules hold:

1. Each row holds at most one flower, and each column holds at most one flower.
2. Every house has exactly one flower among its four neighbors (up, down, left and right). Diagonal cells do not count.

Return a valid placement if one exists. The interviewer may instead ask only whether one exists.

Your functions should accept two switches that change the rules:

- `exactly_one` (default off): every row and every column must hold exactly one flower.
- `allow_shared` (default on): when it is off, no flower may be a neighbor of two or more houses.

Write these three functions:

- `find_placement(grid, *, exactly_one=False, allow_shared=True)` returns one valid filled grid, or `None`.
- `can_place(grid, *, exactly_one=False, allow_shared=True)` returns `True` or `False`.
- `all_placements(grid, *, exactly_one=False, allow_shared=True)` returns every valid filled grid once, in any order.

A filled grid is a list of row strings. It equals the input with `F` written where a flower is planted.

## Examples

**Example 1 (from the source, partly reconstructed):** The source shows only the last three columns, and it gives no expected output. The first column here is an assumption.

```
0 0 0 0
0 0 0 0
0 0 0 H
0 0 0 0
```

One valid answer under the default rules is a single flower directly above the house:

```
0 0 0 0
0 0 0 F
0 0 0 H
0 0 0 0
```

Under the default rules there are 74 valid filled grids. With `exactly_one` on there are 10. These counts were computed for this reconstruction.

**Example 2 (added for practice):** Two houses sit in the top row of a 3 by 3 grid.

```
H 0 H
0 0 0
0 0 0
```

Under the default rules an answer exists, because one flower between the houses serves both. With `allow_shared` off the answer is `None`.

**Example 3 (added for practice):** The grid `["H"]` has no valid placement, so `find_placement` returns `None` and `all_placements` returns `[]`.

## Constraints

The source states no constraints. These were chosen for this bank.

- $0 \le N \le 500$. A larger or non-square grid raises `ValueError`.
- A row is a string, or a list of one-character strings.
- Any cell other than `H`, `0` or `O` raises `ValueError`. This includes `F` and lowercase letters.
- The search can take exponential time, so expect full enumeration only for small $N$.

## Variants

- Each row and column holds at most one flower, or exactly one.
- Two houses may share a flower, or they may not.

## Follow-ups

- Return all valid grid states.

## Assumptions

- **Default row rule:** At most one flower per row and column. The source says to clarify this, and its headline summary uses "at most".
- **Default sharing rule:** Sharing is allowed. The source conflicts with itself here. Its headline summary forbids sharing in the main task, while its requirements list calls that a stricter variant. This entry follows the requirements list.
- **Meaning of no sharing:** A flower may touch at most one house. A flower that touches no house is still allowed.
- **Extra flowers:** Under "at most", a flower away from every house is legal, so it produces additional distinct grids in `all_placements`.
- **Which placement:** `find_placement` may return any valid one.
- **Empty grid:** `[]` has exactly one valid filled grid, which is `[]`. So `find_placement([])` returns `[]`, which is different from `None`.
- **Example grid:** The hidden first column holds only empty cells.
