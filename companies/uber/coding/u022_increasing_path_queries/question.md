# u022: Strictly increasing grid paths for repeated target lookups

**Metadata:** kind coding | topic graph traversal, topological order and union-find | roles SWE and infrastructure or backend engineer | level L5a | round onsite coding | reported month Sep 2026 (last asked 18 Sep 2026) | mentions 1

**Source:** a reported Uber interview (Sep 2026). Two write-ups of the same single report were available. One is a full question page. The other is the candidate's short summary with a reconstructed statement.

## Problem

You receive a grid of integers. A path starts at the top-left cell and moves one step up, down, left or right. Each step must land on a value that is strictly larger than the value it leaves.

Build an object that takes the grid once and then answers many `find(target)` calls. Each call returns a shortest legal path from the top-left cell to any cell that holds `target`. The path is a list of the cell values, and it includes the start value and the target value. The call returns `[]` when no legal path reaches the target.

The calls repeat on the same grid, so a call must not search the whole grid again. The interviewer said that dynamic programming or stored results are required.

```python
class IncreasingPathFinder:
    def __init__(self, grid: list[list[int]]) -> None: ...
    def find(self, target: int) -> list[int]: ...
```

## Examples

The first two rows come from the source. The other rows are mine.

| Grid | Call | Result | Origin |
|---|---|---|---|
| `[[1,2,3],[4,5,8],[7,9,6]]` | `find(5)` | `[1,2,5]` or `[1,4,5]` | source |
| `[[1,2,3],[4,5,8],[7,9,6]]` | `find(6)` | `[]` | source |
| `[[1,2,3],[4,5,8],[7,9,6]]` | `find(1)` | `[1]` | mine |
| `[[1,2,3],[4,5,8],[7,9,6]]` | `find(42)` | `[]` | mine |
| `[[1,2,3],[9,8,4],[7,6,5]]` | `find(9)` | `[1,9]` | mine |
| `[[5,5],[4,6]]` | `find(6)` | `[]` | mine |
| `[]` | `find(1)` | `[]` | mine |

In the source grid, the value 6 sits next to 9 and 8 only. Both are larger than 6, so no legal step enters that cell.

## Constraints

- The reconstructed statement gives $1 \le m, n \le 500$ for an $m$ by $n$ grid.
- The reconstructed statement says that values are signed 32-bit integers, so they can be negative.
- `find` can be called many times.
- The question page itself gives no size limits, and it says to ask about them.

## Variants

1. **Any legal path (source):** The reconstructed statement accepts any strictly increasing path, and it need not be shortest.
2. **Every answer ready in advance (source discussion):** The candidate stored a full path for each cell. Implement `ReadyPathFinder` with the same `find`, and add `stored_values()`, which reports how many values all the stored paths hold together.
3. **Distances only (mine):** Implement `fewest_moves(grid)`, which returns a grid of the fewest legal moves from the start to each cell. Use `None` for a cell that no legal path reaches.
4. **One exact cell (mine):** Implement `path_to_cell(row, col)`, which helps when duplicate values must be told apart.

## Follow-ups

1. What is the trade-off between memory and query speed? (source)
2. Which other dynamic programming formulations would work? (source)
3. How many entries does each storage choice hold on one long increasing chain, and why does returning a path still cost time after the preparation? (source, as a practice task)
4. How would you test this when the interviewer gives no large cases? (source: the candidate had to write the tests)
5. What changes if equal values are allowed on a step? (mine)
6. What changes if single cells of the grid can be updated between calls? (mine)
7. What changes if each query brings its own start cell? (mine)

## Assumptions

- **Path length:** The write-ups differ, because the page and the candidate ask for a shortest path and the reconstruction accepts any path. This entry requires a shortest path, which satisfies both.
- **Ties:** When several shortest paths exist, any one of them is correct.
- **Duplicate targets:** The page leaves this open, and the reconstruction accepts any reachable match. This entry returns a path to a reachable match with the fewest moves, so the answer is shortest over all matches.
- **Equal neighbors:** A step between equal values is not legal.
- **Target at the start:** If the start cell holds the target, the answer is the one-value path, even when other cells hold the same value.
- **Missing or unreachable target:** Both cases return `[]`, and the caller cannot tell them apart.
- **Empty grid:** `[]` and a grid of empty rows are accepted, and every `find` returns `[]`. `fewest_moves` returns a grid of the same empty shape.
- **Ragged grid:** Rows of different lengths raise `ValueError`.
- **Cell indices:** `path_to_cell` raises `ValueError` for a negative or too large index. It returns `[]` for a valid cell that no legal path reaches.
- **Ownership:** Later changes to the caller's grid or to a returned list do not change later answers.
