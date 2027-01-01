# f003: Nearest bathroom from each desk on a grid

**Metadata:** kind coding | topic shortest paths and grid search | difficulty medium | roles SWE | level not stated | round phone screen and onsite coding, 60 minutes | reported month Jul 2026 | mentions 9

**Source:** a reported Snowflake interview (Jul 2026). The full question page was available. It describes the tasks but gives no function signatures. Interviewers usually give no signature and no sample input either, so you must settle both before you code. The function names below are my choices.

## Problem

An office floor is a rectangular grid of characters. Each cell holds one of three values:

- `B` is a bathroom.
- `D` is a desk.
- `_` is an empty cell.

One step moves up, down, left or right into a neighboring cell. The base problem has no obstacles, so a person can walk through every cell.

Write `desk_distances(grid)`. It returns a dictionary that maps the `(row, col)` of each desk to the number of steps from that desk to its nearest bathroom. The value is `-1` when the grid has no bathroom. You are also expected to write your own test cases.

## Examples

The source shows no example for the grid. All of these are mine.

| Input rows | Result | Reason |
|---|---|---|
| `B__D`, `_D__`, `D__B` | `{(0, 3): 2, (1, 1): 2, (2, 0): 2}` | Each desk is two steps from its nearest bathroom. |
| `BDD` | `{(0, 1): 1, (0, 2): 2}` | The last desk is reached through the other desk. |
| `D_`, `_D` | `{(0, 0): -1, (1, 1): -1}` | There is no bathroom. |
| `[]` | `{}` | An empty grid has no desks. |

## Constraints

- The source gives no size limits. I use up to $10^6$ cells as a working size.
- All rows have the same length.
- An empty grid and a grid without desks are valid inputs.
- The input does not change.

## Variants

Variants 1 to 7 come from the source. Variants 8 and 9 are mine, and they code two points that the source tells you to ask about or practice.

1. **Closest person and cake:** A one-dimensional array holds `0` (empty), `1` (person) and `2` (cake). Write `closest_person_cake(cells)`. It returns the smallest index distance between any person and any cake. The source gives this example: `[0, 1, 0, 0, 2, 0, 1]` gives `2`, from the person at index 6 and the cake at index 4.
2. **Nearest opposite:** The array is the same. Write `nearest_opposite_distances(cells)`. It returns, for each person, the distance to the nearest cake, and for each cake, the distance to the nearest person. An empty cell gives `None`. For the array above the result is `[None, 3, None, None, 2, None, 2]` (my example).
3. **Nearest target character:** An array holds values such as `a`, `b` and `c`. Write `nearest_target_distances(values, target)`. It returns the distance from every position to the nearest target. For `abcab` and target `c` the result is `[2, 1, 0, 1, 2]` (my example). The stream version of this task is in the follow-ups.
4. **Point to point:** An `m x n` grid holds `0` (free) and `1` (blocked). Write `shortest_path(grid, start, target)`. It returns the cells of one shortest path that never steps on a `1`. For `[[0, 1, 0], [0, 1, 0], [0, 0, 0]]` from `(0, 0)` to `(0, 2)` the path has 6 steps (my example). One AI-team screen asked this task and the `{0, 1, 2}` array task back to back, and said at the start that AI tools were not allowed.
5. **Nearest cake from one index:** An array `A` holds `1` for a cake and `0` for an empty cell. Write `nearest_cake_from(cells, start)`. It returns the distance from `start` to the nearest cake, or `-1` when there is no cake. It rejects a `start` that is out of range. For `[0, 1, 0, 0, 0, 1]` and start `3` the result is `2` (my example).
6. **Closest pairs first:** Some interviewers word the matching follow-up in this way. Write `closest_pairs_first(cells)` for the `{0, 1, 2}` array. It repeatedly pairs the closest remaining person and cake, removes both, and returns the `(person, cake)` pairs in that order. Ask whether the interviewer wants this or the smallest total from follow-up 1.
7. **Walls and gates:** One trend guide lists this standard problem (LeetCode 286) by name only, so the details follow its standard form. A grid holds `-1` (wall), `0` (gate) and `2147483647` (empty room). Write `fill_gate_distances(rooms)`. It replaces each empty room in place with the distance to its nearest gate. A room that cannot reach a gate does not change.
8. **Obstacles:** Write `desk_distances_with_obstacles(grid, desks_block=False)`. A `#` cell is a wall. With `desks_block=True`, a trip may start at a desk but may not pass through another desk. For the rows `BDD`, `___` the results are `{(0, 1): 1, (0, 2): 2}` without blocking and `{(0, 1): 1, (0, 2): 4}` with blocking.
9. **Distances in the same grid:** Write `overwrite_with_distances(grid)` for the base grid without obstacles. It replaces every cell, not only desks, with its distance to the nearest bathroom. Apart from the grid itself, use only a fixed number of extra variables. For the first grid example the result is `[[0, 1, 2, 2], [1, 2, 2, 1], [2, 2, 1, 0]]`.

## Follow-ups

Follow-ups 1 to 4 come from the source. Follow-up 5 comes from a trend guide that names it as common for nearly every coding problem. Follow-ups 6 and 7 are mine.

1. **Global assignment:** Give every person in the `{0, 1, 2}` array a different cake so that the total walking distance is as small as possible. This cannot be done when there are more people than cakes. Given the index of one person, return the cake that this person gets. Write `best_assignment(cells)` for the full mapping and `assigned_cake(cells, person)` for one person. With people at 0 and 3 and cakes at 2 and 5, the best total is 4. Taking the closest pair first gives a total of 6. The source gives these numbers.
2. **Streaming input:** The values of variant 3 now arrive one at a time. How does the contract change? May an earlier answer be revised when a later target appears, and how much delay is allowed? Write a class `NearestTargetStream(target)` with `push(value)` and `finish()`. It reports `(index, distance)` pairs that are never revised.
3. **Cost of a search per desk:** What does it cost to search separately from every desk, and can you do better?
4. **Search order:** Why does your search give a shortest path in variant 4? Would a depth-first search also give one?
5. **Threads:** How would you use several threads, and what must be protected?
6. **Diagonal steps:** What changes when diagonal steps are allowed?
7. **Matching on the grid:** Each bathroom now serves only one desk, and the total distance must be smallest. Does your method for the line still work?

## Assumptions

- **Output shape:** The source leaves this open. I return a dictionary keyed by desk, because only desks need an answer.
- **No reachable bathroom:** The source leaves this open for the grid. I use `-1`, which matches the value that the source states for variant 5.
- **Do desks block:** The source says that the base case has no obstacles, so a person can walk through desks and bathrooms. Variant 8 covers the other reading.
- **Touching cells:** Only the four side neighbors count. Two cells that touch at a corner are two steps apart in an open grid.
- **Zero distance:** A target has distance 0 to itself. A path whose start is also its target holds one cell and has 0 steps.
- **One kind is missing:** `closest_person_cake` returns `-1`. In `nearest_opposite_distances`, a person or cake with no opposite gets `-1`.
- **No path:** `shortest_path` returns `[]`. This includes a blocked start or a blocked target. Any shortest path is accepted when there are several.
- **Which objective:** "Matching" can mean closest pairs first or the smallest total. I answer both, and `best_assignment` uses the smallest total.
- **Too few cakes:** `best_assignment` returns `None` and `assigned_cake` returns `-1`. `closest_pairs_first` pairs as many as it can and then stops.
- **Ties in the best assignment:** Write the cakes in order of person index, and choose the smallest list. For `[1, 1, 2, 2]`, person 0 gets cake 2 and person 1 gets cake 3.
- **Ties in closest pairs first:** Take the smaller person index, then the smaller cake index.
- **Stream contract:** Answers come out in index order. Each one comes out as soon as no future value can change it. `finish()` reports the rest. A call after `finish()` raises `ValueError`.
- **Bad input:** Rows of different lengths, a cell value outside the allowed set, and an index outside the array or grid raise `ValueError`. A negative index is outside. `assigned_cake` also raises `ValueError` when `person` is the index of a cell that holds no person. A boolean does not count as 0 or 1. An in-place function changes nothing when it raises.
