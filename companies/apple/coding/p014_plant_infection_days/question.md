# p014: Plant infection spread: days until stable

**Metadata:** kind coding, topic graph traversal, topological order and union-find, role SWE, level not tagged, round phone screen, difficulty medium, reported Oct 2026, 1 mention, reported frequency single report.

**Source:** a reported Apple interview (Oct 2026). The question page gave the full rules and two follow-ups, but it showed no examples and no size limits.

**Round context:** The round was scheduled as coding, but questions about the candidate's resume took about 20 minutes before any code. The interviewer accepted a slow correct version first and then asked for a faster one. The candidate did not advance.

## Problem

A field is a grid with `m` rows and `n` columns, and every cell holds one plant. The value `0` means that the plant is healthy, and `1` means that it is infected. You also get an integer `K`.

The infection moves once per day. On each day, a healthy plant becomes infected when `K` or more of the plants around it are infected. The plants around a cell are its 8 neighbors: left, right, up, down and the four diagonals. An infected plant stays infected.

The field is stable when a day would infect no new plant. Write `days_until_stable(grid, k)`, which returns how many days the field needs to become stable.

## Examples

The source shows no examples. All six examples below are mine.

**Example 1:** `grid = [[1,0,0,0]]` and `k = 1` give `3`. One more plant falls sick each day.

**Example 2:** the answer is `3` for `k = 2`.

```text
start      day 1      day 2      day 3
1 1 0      1 1 0      1 1 1      1 1 1
0 0 0      1 1 0      1 1 1      1 1 1
0 0 0      0 0 0      1 1 0      1 1 1
```

**Example 3:** `grid = [[1,0,1],[0,0,0],[1,0,1]]` and `k = 3` give `2`. The center falls sick on day 1, and the four side cells follow on day 2.

**Example 4:** `grid = [[1,1,0],[1,1,0],[0,0,0]]` and `k = 3` give `0`, because no healthy plant has 3 infected neighbors.

**Example 5:** `grid = [[0,0],[0,0]]` and `k = 1` give `0`, because no infection exists.

**Example 6:** `grid = [[0,1],[0,0]]` and `k = 0` give `1`, because every healthy plant meets a threshold of 0 on day 1.

## Constraints

- Every cell is the integer 0 or the integer 1.
- All rows have the same length.
- The source gives no limits on `m`, `n` or `K`. The assumptions below fix the open cases.

## Variants

1. **A very large field with few infected plants (from the source, as a spoken follow-up):** The source asked only for an explanation. This bank also asks for code. Write `days_until_stable_from_cells(rows, cols, infected_cells, k)`. The input lists the `(row, col)` pairs that are infected at the start, and `rows` and `cols` can be a billion each. For a field of 1 by 4 with `[(0,0)]` and `k = 1`, the answer is `3`.
2. **The day of each infection (my addition):** Write `infection_days(grid, k)`, which returns a table with the day on which each plant falls sick. A plant that is infected at the start gets 0, and a plant that is never infected gets the constant `NEVER`, which is -1. Example 2 gives `[[0,0,2],[1,1,2],[2,2,3]]`.

## Follow-ups

Follow-ups 1 and 2 come from the source. Follow-ups 3 to 6 are mine.

1. Checking the whole grid again on each day costs $O(m \cdot n \cdot p)$ for $p$ days. How do you do better?
2. The grid is extremely large. How do you represent it and process it as a sparse matrix?
3. How many days can the process take at most?
4. The infected area itself is too large for one machine. What do you do?
5. What changes if an infected plant recovers after `D` days?
6. What changes if the field has no borders at all? Does the process still have to stop?

## Assumptions

- **Same-day infections:** All infections of one day happen at the same moment. A plant that falls sick today counts for its neighbors from tomorrow. The source calls this the natural reading and advises you to confirm it.
- **Last day:** The answer counts only the days that infect at least one plant. The quiet day that reveals stability is not counted. An interviewer who counts it wants this answer plus 1.
- **Threshold:** "At least K" includes exactly `K`.
- **K = 0:** Every healthy plant falls sick on day 1. The answer is 1 when a healthy plant exists, and 0 otherwise.
- **K above 8:** This is allowed, and the answer is 0 because a plant has at most 8 neighbors.
- **Bad K:** A negative value, a boolean or a value that is not an integer raises `ValueError`.
- **Border:** Cells outside the grid do not exist, so a corner plant has at most 3 neighbors. The borders do not wrap around.
- **Cell values:** Only the integers 0 and 1 are valid. Strings, booleans and other values raise `ValueError`.
- **Shape:** Rows of different lengths raise `ValueError`.
- **Empty input:** `[]` and `[[]]` return 0.
- **Input safety:** The functions do not change the grid.
- **Variant 1:** `rows` and `cols` must be at least 1. A repeated pair counts once. A pair outside the field raises `ValueError`.
