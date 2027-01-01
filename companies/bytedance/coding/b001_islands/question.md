# b001: Count islands on a grid, with its follow-up family

**Metadata:** kind coding, topic graph traversal, topological order and union-find, roles SWE and Infra Eng, level untagged (a note mentions senior SDE screens), round phone screen and onsite coding (60 minutes), reported Aug 2026, difficulty medium, mentions 10.

**Source:** a reported ByteDance interview (Aug 2026). The full question page was available, and the listing card gave only a short summary.

## Problem

You are given a map as a grid with $m$ rows and $n$ columns. Each cell is land (`1`) or water (`0`).

Two land cells belong to the same island when you can walk from one to the other over land, one step up, down, left or right at a time. Write `num_islands(grid)`, which returns how many separate islands the map holds.

## Examples

The source gives no example. All of these are our own, and the tests check each one.

| Grid (rows from top to bottom) | Answer | Reason |
|---|---|---|
| `11001`, `10001`, `00100`, `10011` | 5 | The islands have 3, 2, 1, 1 and 2 cells. |
| `101`, `010`, `101` | 5 | Cells that touch only at a corner are separate. |
| `11111`, `10001`, `10101`, `10001`, `11111` | 2 | The ring and its center cell are not joined. |
| `000`, `000` | 0 | The map has no land. |
| an empty grid | 0 | The map has no cells. |

## Constraints

- The source gives no size limits.
- Neighbors are up, down, left and right only.

## Variants

The source lists seven variants. Interviewers add one of them after the base count. The examples are our own.

1. **Read-only grid:** Count the islands with BFS and leave the input unchanged. This is `num_islands`. The version that may write to the input is `num_islands_in_place(grid)`.
2. **Matching shapes:** Report how many islands have the same shape as another island. Compare shapes by cell positions relative to an origin inside each island. The functions are `count_islands_sharing_shape(grid)`, `count_distinct_shapes(grid)` and `shape_counts(grid)`.
   - Example: `11011`, `10010`, `00000`, `11000`, `01000` holds three corner-shaped islands. Two of them match exactly, so the answer is 2, and there are 2 distinct shapes.
3. **Grid larger than memory:** Split the map into blocks, label the components inside each block, and merge the components that meet across block edges. The functions are `summarize_block(block)`, `merge_block_summaries(blocks)`, `num_islands_in_blocks(grid, block_rows, block_cols)`, and `num_islands_streaming(rows)` for rows that arrive one at a time.
4. **Water flow:** Each cell now holds a height. Water moves only to a neighbor that is strictly lower. Return every cell from which water can reach at least one edge of the grid. The function is `cells_reaching_edge(heights)`.
   - Example: in `[[5, 5, 5], [5, 1, 5], [5, 5, 5]]` the answer is every cell except the center, because the center is a pit.
5. **From 1D to 2D:** First return the length of the longest run of 1s in an array, with `longest_run(cells)`. Then return the size of the largest connected region of 1s in a grid, with `largest_region(grid)`.
   - Example: `[0, 1, 0, 1, 1, 1]` gives 3. The grid `110`, `011`, `000`, `111` gives 4.
6. **Perimeter:** After the count, compute the length of the island boundary. The functions are `island_perimeters(grid)` for each island and `total_perimeter(grid)` for all of them.
   - Example: the first grid in the table gives 8, 6, 4, 4 and 6, for a total of 28. The ring `111`, `101`, `111` gives 16.
7. **Largest area:** Return the island count and the size of the largest island from one traversal. The function is `count_and_max_area(grid)`.
   - Example: the first grid in the table gives `(5, 3)`.

## Follow-ups

The source lists no separate follow-ups, because the variants play that role. Its notes show what interviewers want to hear, and questions 1 to 4 come from those notes. Questions 5 to 7 are our own.

1. Would you use BFS or DFS, and what happens to recursion on a large grid?
2. When exactly do you mark a cell as visited, and what goes wrong if you mark it later?
3. What does the read-only version cost compared with the in-place version?
4. For the huge map, what must each block report so that the merge is correct?
5. How would you extend the block merge to the largest area or to the perimeter?
6. What changes if land cells are added one at a time and the count is needed after each one?
7. What would you deliver if only 15 minutes remain?

## Round notes

- **Short coding slot:** In some senior SDE phone screens, for example with Trust & Safety, the resume and an AI-related system design took about 45 minutes. About 15 minutes were left for the base count, and no variant followed.

## Assumptions

- **Cell encoding:** The source leaves this open. Land is the integer `1` or the string `"1"`, and water is `0` or `"0"`. Any other cell raises `ValueError`, including `True`, `1.0` and digits from other scripts.
- **Grid form:** All rows have the same length, and a ragged grid raises `ValueError`. A grid with no cells has 0 islands. The in-place version needs rows that are lists, and no list object may appear twice (as in `[[1, 0]] * 3`). It raises `ValueError` otherwise.
- **Touching rule:** Cells that share a side are joined. Cells that share only a corner are not joined. The outside of the grid is water, and opposite edges do not connect.
- **Shape answer:** The main answer is the number of islands whose shape appears at least twice. The number of distinct shapes and the count for each shape are also returned by their own functions.
- **Turned shapes:** Two shapes match only when a shift maps one onto the other. The option `allow_turns=True` also accepts rotations and mirror images.
- **Water at the border:** A border cell already counts as being at the edge, so every border cell is in the answer.
- **Equal heights:** Water does not move between cells of equal height. Heights are integers and may be negative. The answer is a list of `(row, column)` pairs in row-major order.
- **Perimeter rule:** A cell side counts when water or the outside of the grid lies across it. The shore of an inner lake therefore counts.
- **Block input:** The source gives no block size or file format. The caller picks the block size, and the last row or column of blocks may be smaller. Both sizes must be at least 1.
- **Block summary:** The tests build `BlockSummary` objects, so its fields have fixed meanings. `interior_count` is the number of components that touch no side of the block, and `edge_count` is the number that touch at least one side. The tuples `top`, `bottom`, `left` and `right` list the border cells, where 0 is water and 1 to `edge_count` are labels that are local to the block. A negative count, a border label outside 0 to `edge_count`, two facing sides of different lengths, or a row of blocks with a different length raises `ValueError`. The merge does not check for other mistakes, such as an `edge_count` that is larger than the number of labels in use.
- **Scaling the 2D grid:** The listing card says only that the grid must be scaled. We read this as the larger-than-memory variant.
- **No land:** The largest area is 0 when the grid has no land.
