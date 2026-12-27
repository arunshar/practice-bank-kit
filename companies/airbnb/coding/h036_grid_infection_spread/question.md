# h036: Grid infection spread with a diagonal follow-up

**Kind:** coding | **Topic:** shortest paths and grid search | **Difficulty:** untagged | **Roles:** SWE | **Level:** G9 | **Round:** first technical round, before the virtual onsite | **Reported:** Jun 2026 | **Mentions:** 1

**Source:** a reported Airbnb interview (Jun 2026). Only a short summary was available. It says that an infection spreads up, down, left and right on a grid, and that the follow-up lets it spread diagonally. It gives no prompt, signature, example or size limit, and it does not say what the function returns. The return value below is this bank's choice of a common form of the task.

**Round context:** The candidate explained for too long and had little time for the follow-up. The candidate wrote code for it but did not run tests, and still passed. The recruiter praised the communication.

## Problem

You get a grid with `m` rows and `n` columns. Each cell holds one of three values:

- `0` is an empty cell. It never becomes infected and never passes the infection on.
- `1` is a healthy person.
- `2` is an infected person.

The infection moves in rounds. In each round, every healthy person who is directly above, below, left or right of an infected person becomes infected. All infections of one round happen at the same moment, and an infected person stays infected.

Write `rounds_to_infect_all(grid, diagonal=False)`. It returns the number of rounds until no healthy person is left. It returns `-1` when some healthy person can never be infected.

When `diagonal` is `True`, the infection also passes between two cells that touch only at a corner. This is the reported follow-up, so solve the base version first.

## Examples

The source shows no examples. All five examples below are mine.

| # | Grid | `diagonal=False` | `diagonal=True` |
|---|---|---|---|
| 1 | `[[2,1,1],[1,1,1]]` | `3` | `2` |
| 2 | `[[2,1,0],[0,1,1],[1,0,1]]` | `-1` | `2` |
| 3 | `[[2,0],[0,1]]` | `-1` | `1` |
| 4 | `[[0,2]]` | `0` | `0` |
| 5 | `[[0,1]]` | `-1` | `-1` |

In example 2, the person in the bottom left corner has only empty cells above and to the right. That person can be reached only through a corner.

## Constraints

- Every cell is the integer 0, 1 or 2, and all rows have the same length.
- The source gives no size limits. Plan for a grid with about a million cells.

## Variants

1. **Diagonal spread (from the source):** Set `diagonal=True`. The infection then moves in 8 directions.
2. **The round of each infection (my addition):** Write `infection_rounds(grid, diagonal=False)`. It returns a table with the round in which each person falls sick. A person who is infected at the start gets 0. An empty cell and a person who is never infected both get the constant `NEVER`, which is -1. Example 2 with diagonal spread gives `[[0,1,-1],[-1,1,2],[2,-1,2]]`.
3. **The worst first patient (my addition):** Write `largest_outbreak(grid, diagonal=False)`. Here the grid holds only 0 and 1, so nobody is sick yet. Exactly one healthy person will be infected first. Return the largest number of people that can end up infected, and count the first person. For `[[1,1,0],[0,0,1],[1,0,1]]` the answer is `2`, and with diagonal spread it is `4`. The comments on the report compare the question with a chain of bombs and with counting islands, so this form may be close to the real one. That is a guess.

## Follow-ups

Follow-up 1 comes from the source. The others are mine.

1. The infection can now also spread diagonally. What changes in the code and in the cost?
2. A diagonal step is blocked when both cells beside that corner are empty. What changes?
3. A diagonal step takes 3 rounds and a straight step takes 2. What changes?
4. Each infected person has their own radius and infects everyone within it. What changes for variant 3?
5. A person falls sick only when at least `k` neighbors are infected. What changes?
6. The grid does not fit on one machine. What do you do?

## Assumptions

- **Return value:** The report does not say what to return. This bank returns the number of rounds, as in the known problem about rotting oranges (LeetCode 994). The candidate named LeetCode 302, a comment seems to point to 2101, and another comment names 200. None of them is confirmed, so ask what the output is.
- **Diagonal spread:** It adds the 4 corner directions to the 4 straight ones. It does not replace them.
- **Corner between two empty cells:** The infection passes through it when `diagonal=True`, as example 3 shows.
- **Same-round infections:** A person who falls sick in this round infects others only from the next round.
- **Last round:** Only rounds that infect somebody are counted. The final quiet round is not counted.
- **Nobody healthy at the start:** The answer is 0, even when nobody is infected.
- **Healthy people but no infected person:** The answer is -1.
- **Empty input:** `[]` and `[[]]` return 0 from `rounds_to_infect_all` and `largest_outbreak`. `infection_rounds` returns a table of the same shape.
- **Nobody in the grid for variant 3:** The answer is 0.
- **Border:** The borders do not wrap around.
- **Bad input:** Rows of different lengths and any cell outside the allowed integers raise `ValueError`. Booleans, strings, floats and negative numbers count as bad cells. A `2` is also bad in variant 3. A `diagonal` value that is not a boolean raises `ValueError`.
- **Input safety:** The functions do not change the grid.
