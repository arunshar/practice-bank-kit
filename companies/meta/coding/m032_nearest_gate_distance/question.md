# m032: Distance from every room to its nearest gate

**Metadata:** kind coding | topic shortest paths and grid search | difficulty medium | roles SWE, MLE, Infra Eng | level not stated | round not stated (listed as a 40-minute coding slot) | reported month not stated | mentions 1

**Source:** a reported Meta interview (month not stated). Only a short summary was available. It names the standard public problem (LeetCode 286) and calls it a warm-up. It gives no signature, examples or limits, so those details follow the standard form of the problem or are my choices. The same card also names the largest island problem, which is m033 in this bank.

## Problem

A building floor is a rectangular grid of integers. Each cell holds one of three values:

- `-1` is a wall, and nobody can enter it.
- `0` is a gate.
- `2147483647` (which is $2^{31} - 1$) is an empty room.

One step moves up, down, left or right into a neighboring cell that is not a wall. Write `fill_gate_distances(rooms)`. It replaces the value of each empty room with the smallest number of steps from that room to any gate. A room that cannot reach a gate keeps the value `2147483647`. Change the grid in place and return `None`.

## Examples

The source shows no examples. All of these are mine. `E` stands for `2147483647`.

| Input | Grid after the call | Reason |
|---|---|---|
| `[[E, 0, E, E], [E, -1, -1, E], [E, E, E, 0]]` | `[[1, 0, 1, 2], [2, -1, -1, 1], [3, 2, 1, 0]]` | Each room takes the closer of the two gates. |
| `[[0, -1, E], [E, -1, E], [E, E, E]]` | `[[0, -1, 6], [1, -1, 5], [2, 3, 4]]` | The top-right room must walk around the wall. |
| `[[0, -1, E]]` | `[[0, -1, E]]` | The wall cuts the room off, so it does not change. |
| `[[E, E], [E, E]]` | `[[E, E], [E, E]]` | There is no gate. |

## Constraints

- The source gives no size limits. I use up to $10^6$ cells as a working size.
- All rows have the same length.
- The input holds only the three values above.

## Variants

The source names no variants. All of these are mine.

1. **Which gate:** Write `nearest_gates(rooms)`. Return a new grid that holds the `(row, col)` of the nearest gate for each room. A gate names itself. A wall and a room that cannot reach a gate hold `None`. On a tie, choose the gate with the smaller row, then the smaller column. Do not change the input. For the first example the result is `[[(0, 1), (0, 1), (0, 1), (0, 1)], [(0, 1), None, None, (2, 3)], [(0, 1), (2, 3), (2, 3), (2, 3)]]`.
2. **A new gate opens:** Write `open_gate(rooms, row, col)`. The grid was already filled by `fill_gate_distances`. Turn the given room into a gate, correct the distances in place, and return how many cells changed, including the new gate. If you fill the first example and then open `(2, 0)`, the grid becomes `[[1, 0, 1, 2], [1, -1, -1, 1], [0, 1, 1, 0]]` and the result is 3.
3. **Slow rooms:** Write `cheapest_gate_costs(costs)`. A wall is `-1`, a gate is `0`, and a room holds a positive integer, which is the time needed to leave it. A trip costs the sum over the starting room and every room it passes through, and the gate adds nothing. Return a new grid with the smallest cost for each room. Walls stay `-1`, gates stay `0`, and a room that cannot reach a gate holds `None`. For `[[0, 9, 1], [1, -1, 1], [1, 1, 1]]` the result is `[[0, 9, 6], [1, -1, 5], [2, 3, 4]]`.

## Follow-ups

The source names no follow-ups. These are the ones that I would expect.

1. What does it cost to search separately from every room, and when is that acceptable?
2. Would a depth-first search give the right answer?
3. What changes if diagonal steps are allowed?
4. A gate closes. How do you repair the distances?
5. The grid is too large for the memory of one machine. What do you do?

## Assumptions

- **Signature:** The base function changes the grid in place and returns `None`, as in the standard problem.
- **Steps:** Only the four side neighbors count. Two cells that touch at a corner are not neighbors.
- **Gates:** A gate has distance 0. A path may pass through a gate, but this never makes the answer smaller.
- **Unreachable rooms:** They keep `2147483647` in the base problem. The variants that return a new grid use `None`.
- **Ties:** A tie does not matter for distances. `nearest_gates` breaks it by the smaller row and then the smaller column.
- **Empty input:** `[]` and `[[]]` are valid and hold no cells. The base function leaves them alone, and the other two grid functions return an equal empty grid.
- **Bad input:** Rows of different lengths, or a cell value outside the allowed set, raise `ValueError`. A boolean is not an allowed value. The grid does not change when this happens. A grid that is already filled can hold values such as 1, so a second call to `fill_gate_distances` can raise.
- **`open_gate` input:** An index outside the grid, including a negative one, raises `ValueError`, and so does a wall. A cell that is already a gate returns 0 and changes nothing. The function trusts that the distances in the grid are correct.
