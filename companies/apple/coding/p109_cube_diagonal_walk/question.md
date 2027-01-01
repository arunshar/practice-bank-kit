# p109: Chance that a diagonal walker is still inside an 8 by 8 by 8 cube

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** SWE, services engineering | **Level:** ICT4 | **Round:** phone screen, the second of two coding screens | **Reported:** Nov 2026 | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** single report

**Source:** a reported Apple interview (Nov 2026). The source gives the statement and two small checks.

## Problem

Picture a cube of cells, 8 cells long on each side. A cell has whole-number coordinates `(x, y, z)`, and each coordinate runs from 0 to 7.

A walker starts on one cell and takes exactly `steps` steps. At each step the walker moves to a cell that touches the current one only at a corner. This means that `x`, `y` and `z` each change by exactly 1, up or down. There are 8 such directions, and each one is chosen with the same chance.

A direction can lead out of the cube. It still has chance 1/8, and the walker then leaves the cube and never comes back.

Write `probability_inside(x, y, z, steps)`. It returns the probability that the walker is inside the cube after exactly `steps` steps.

## Examples

**Checks from the source:**

| Start | Steps | Answer | Reason |
|---|---|---|---|
| any cell | 0 | 1 | The walker has not moved. |
| `(0, 0, 0)` | 1 | 1/8 = 0.125 | Only the direction `(+1, +1, +1)` stays inside. |

**More examples (mine):**

| Start | Steps | Answer |
|---|---|---|
| `(7, 0, 3)` | 1 | 0.25 |
| `(0, 0, 0)` | 2 | 0.125 |
| `(0, 0, 0)` | 3 | 27/512 = 0.052734375 |
| `(3, 4, 3)` | 3 | 1 |
| `(3, 4, 3)` | 4 | 3375/4096 = 0.823974609375 |
| `(2, 5, 1)` | 5 | 0.3814697265625 |

## Constraints

- The cube always has 8 cells on each side (source).
- `0 <= x, y, z < 8` (source).
- `steps < 20` (source), and `steps >= 0`.

## Variants

The source lists no variants. Its preparation notes suggest that you solve the flat version first, and variant 1 covers that. The other two are mine.

1. **Any box:** Write `probability_inside_box(start, sizes, steps)`. The box has one size per dimension, and every step changes every coordinate by 1, up or down. A flat 8 by 8 board is `sizes = (8, 8)`. For `start = (0, 3)` and 1 step, the answer is 0.5.
2. **The walker may come back:** Only the last position counts, so the walker can leave the cube and return. Write `probability_ends_inside(x, y, z, steps)`. For `(0, 0, 0)` and 2 steps the answer is 27/64 = 0.421875, and the base answer is 0.125.
3. **Traps:** Some cells of the cube end the walk as soon as the walker stands on them. Write `probability_inside_with_traps(x, y, z, steps, traps)`. For `(3, 3, 3)`, 1 step and the trap `(4, 4, 4)`, the answer is 0.875.

## Follow-ups

The first two come from the source's preparation notes. The others are mine.

1. How much memory do you need, and can you use less?
2. How would you solve the same walk on a flat board first, and what changes in three dimensions?
3. What changes if the 8 directions do not have equal chances?
4. What changes if the walker moves through the 6 faces of a cell, or to any of its 26 neighbors?
5. How would you answer the question for all 512 starting cells?
6. What happens to the answer when the number of steps grows far beyond 20?
7. How do you know that the decimal result is accurate?

## Assumptions

- **Leaving is final:** The source states the goal through the final position. Its notes then tell you to ask whether leaving the cube ends the walk, and its own method assumes that it does. The base problem uses that rule, and variant 2 uses the other one.
- **Chances are not rescaled:** Each direction has chance 1/8, even when some directions lead outside (source).
- **Result:** The functions return a float. A test may compare it with a fraction.
- **More than 19 steps:** The functions accept any step count of at least 0.
- **Bad input:** A start outside the cube or box raises `ValueError`. So does a coordinate, size or step count that is negative, a Boolean or not an integer. In variant 1, `start` and `sizes` must have the same length, which is at least 1, and every size must be at least 1.
- **Traps:** A trap outside the cube raises `ValueError`. A walker that starts on a trap is lost, so the answer is 0 even for 0 steps.
