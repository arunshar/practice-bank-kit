# u003: Find robots by distances to the nearest blockers

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE, MLE, and a machine learning candidate on the PhD track | **Level:** not stated | **Round:** phone screen, 60 minutes (one report describes 45 minutes of coding and 15 minutes of design) | **Reported month:** Aug and Oct 2026 | **Mentions:** 4 (May to Oct 2026) | **Source:** a reported Uber interview (Oct 2026)

One report gives the full problem. A second report only names it "Find Robot" and describes the discussion, so its link to this statement is an inference.

## Problem

You get a rectangular board of characters. Each cell holds one of three values:

- `O` is a robot.
- `E` is an empty cell.
- `X` is a blocker.

You also get a query of four integers in the order **left, top, bottom, right**. Take care with this order, because bottom comes before right.

Stand on a robot and look in one direction until you meet the nearest blocker. The area just outside the board counts as a blocker on every side. The distance is the number of steps from the robot onto that blocker, so a blocker in the next cell is at distance 1.

Return the `[row, col]` position of every robot whose four distances all equal the query. Positions start at 0. Any order is accepted, and the result is `[]` when no robot matches.

```python
def matching_robots(board: list[list[str]], distance: list[int]) -> list[list[int]]: ...
```

The source contradicts itself on the distance rule. Its text says that the blocker cell is not counted, but both of its examples count the step onto the blocker. This entry follows the examples, and Variant 1 covers the other reading. Ask the interviewer about this rule before you code.

## Examples

Examples 1 and 2 come from the source. Examples 3 to 5 are mine.

**Example 1:**

```text
O E E E X
E O X X X
E E E E E
X E O E E
X E X E X
```

The query `[2, 2, 4, 1]` gives `[[1, 1]]`. The robot at (1, 1) is 2 steps from the left edge, 2 from the top edge, 4 from the bottom edge and 1 from the `X` on its right.

**Example 2:**

```text
O X O
E O X
O X O
```

The query `[1, 1, 1, 1]` gives `[[0, 2], [2, 2]]` in any order.

**Example 3:** On the board of Example 1, the query `[1, 1, 3, 4]` gives `[[0, 0]]`, and the query `[2, 2, 1, 3]` gives `[[3, 2]]`.

**Example 4:** The one-row board `O O X` with the query `[1, 1, 1, 2]` gives `[[0, 0]]`. The second robot does not stop the view of the first one.

**Example 5:** The one-cell board `O` with the query `[1, 1, 1, 1]` gives `[[0, 0]]`. The one-cell board `X` gives `[]` for the same query.

## Constraints

- The board has at least 1 row and at least 1 column.
- Every cell is `O`, `E` or `X`.
- The query has exactly 4 non-negative integers.
- The source gives no upper limit on the board size.

## Variants

1. **The blocker cell is not counted:** The distance is now the number of cells strictly between the robot and the blocker, so an adjacent blocker is at distance 0. This is the literal reading of the source text. On the board of Example 1, the query `[1, 1, 3, 0]` gives `[[1, 1]]`.
2. **Other robots block the view:** A reader of the source asked whether a robot in the path matters, and no answer was shown. In this variant a robot stops the view exactly as an `X` does. The board `O O X` with the query `[1, 1, 1, 1]` then gives `[[0, 0], [0, 1]]`.
3. **Many queries on one board:** The board is fixed and many queries arrive. Build an object once, and then answer each query cheaply.
4. **A very sparse board:** This input form is mine, and it extends the sparse board follow-up of the source. The board has far more empty cells than robots and blockers. The input is the size of the board, a list of robot positions and a list of blocker positions.

```python
matching_robots(board, distance, count_blocker=True, robots_block=False)
RobotLocator(board).find(distance)
matching_robots_sparse(rows, cols, robots, blockers, distance)
```

## Follow-ups

1. Write a sensible set of unit tests for your function. The source says that this step is graded and advises at least five distinct tests. One Oct 2026 candidate was not asked for tests and only traced the given cases aloud.
2. Is there anything better than brute force? One candidate reports that the interviewer was not satisfied with brute force alone, and that the interviewer named no special setting such as many queries.
3. The board is sparse, or many queries hit the same board. How do you make one query cheap?
4. Does the better method help when there is only one query? One reader claimed that brute force is already optimal in that case.
5. Does another robot in the path change the distance?

## Assumptions

1. **Distance rule:** The step onto the blocker counts, because both source examples count it. No robot can match a query that contains 0 under this rule, so the result is `[]`.
2. **Source test idea:** The source also lists "robot next to a blocker, distance 0" as a test. That line follows Variant 1 and conflicts with the examples, so the base problem uses distance 1.
3. **Robots in the path:** Only `X` and the area outside the board stop the view. Robots and empty cells are transparent, except in Variant 2.
4. **Touching the edge:** A robot in row 0 has top distance 1, and a robot in the last column has right distance 1.
5. **Exact match:** All four numbers must be equal. A robot that is farther away than the query does not match.
6. **Output order:** The functions here return positions in row order and then column order. The tests accept any order.
7. **Bad input:** An empty board, rows of different lengths, an unknown character, a query without 4 entries, and a negative or non-integer query entry all raise `ValueError`. A boolean is not accepted as an integer.
8. **Large query values:** A distance greater than the board size is valid and matches nothing.
9. **Board snapshot:** `RobotLocator` answers for the board as it was when the object was built. A later change to the board or to a returned list does not affect it.
10. **Sparse input:** Each position must lie inside the board. A repeated position, or one that is both a robot and a blocker, raises `ValueError`. The result uses the base distance rule.
