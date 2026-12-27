# c031: Wait or go at the lights of a grid

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** quant researcher, quant finance | **Level:** new grad, PhD | **Round:** tech phone screen on CoderPad | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported Citadel interview (Sep 2026). The interview itself took place between April and June 2026. A full statement was available, but it had no numeric example and no input limits. The interviewer asked briefly about past research and then moved to this task. The candidate called the question not difficult. The candidate spent half of the time on understanding it and did not pass. The candidate later confirmed that it is a coding question, and thought that the code probably has to run. A reader of the report doubted that a closed form exists. The candidate heard back within about a week.

## Problem

A city is an $n \times n$ grid of intersections. You start at the top left, $(0, 0)$, and you want to reach the bottom right, $(n-1, n-1)$. Driving between intersections takes no time, so the only cost is the time you spend waiting at lights.

Every intersection has one light with two colors:

- Green lets you drive one step down.
- Red lets you drive one step right.

When you arrive, you see the color and the time $t$ until the light switches. You then choose one of two actions:

1. Go now, in the direction that the current color allows.
2. Wait for time $t$, and then go in the other direction.

On each arrival the color is green or red with equal chance. The time $t$ is uniform on $(0, 1)$, and it is independent of everything you saw before.

Find the rule that makes the expected total waiting time as small as possible. Say what the rule is at every intersection, and compute the expected remaining wait at every intersection.

The source gives no function names. This bank uses these:

- `expected_waits(n)` returns the $n \times n$ table of the smallest expected remaining waits. Entry `[i][j]` is the value on arrival at $(i, j)$, before you see the light there.
- `should_wait(n, row, col, color, time_left)` gives the best decision for one light that you see at `(row, col)`. It returns `True` to wait for the switch and `False` to go now.
- `drive(n, lights)` follows the best rule on a given list of `(color, time_left)` pairs, one for each intersection you reach. It returns the total wait and the path. The colors are the constants `GREEN` and `RED`.

## Examples

The source has no examples. All of these were written for this bank.

| Example | Call | Result |
|---|---|---|
| 1 | `expected_waits(1)` | `[[0.0]]` |
| 2 | `expected_waits(2)` | `[[0.25, 0.25], [0.25, 0.0]]` |
| 3 | `expected_waits(3)[0]` | `[0.359375, 0.359375, 0.5]` |
| 4 | `expected_waits(4)[0][0]` | about `0.431783` |
| 5a | `should_wait(3, 0, 1, RED, 0.125)` | `True` |
| 5b | `should_wait(3, 0, 1, RED, 0.5)` | `False` |
| 5c | `should_wait(3, 0, 2, RED, 1)` | `True`, because a right move leaves the grid |

**Example 6:** Call `drive(3, [(RED, 0.5), (RED, 0.125), (GREEN, 0.75), (GREEN, 0.5)])`.

- At $(0, 0)$ you go right now.
- At $(0, 1)$ the light is red with 0.125 left. You wait and then go down.
- At $(1, 1)$ you go down now.
- At $(2, 1)$ the light is green on the bottom row, so you must wait 0.5 and then go right.

The result is `(0.625, [(0, 0), (0, 1), (1, 1), (2, 1), (2, 2)])`.

## Constraints

The source states no limits. This bank uses the following ones.

- $1 \le n \le 1000$ for `expected_waits`, `should_wait` and `drive`
- $0 \le$ `time_left` $\le 1$
- Results are floats, and an error of $10^{-9}$ is accepted.

## Variants

The source shows no variants. These two were written for this bank, and the tests cover them.

- **Uneven grid and uneven lights:** `start_wait(rows, cols, p_green, max_time)` returns only the value at the start. The grid has `rows` rows and `cols` columns, each light is green with probability `p_green`, and $t$ is uniform on $(0, \texttt{max\_time})$. Do not store the whole table.
- **Hidden timer:** `hidden_timer_wait(n)` returns the smallest expected total wait for the base grid when you see only the color. The time left is still uniform on $(0, 1)$, but nobody shows it to you. You may start to wait and give up later.

## Follow-ups

The source shows no follow-ups. These were written for this bank.

1. Could it ever help to wait for two switches at one intersection, or to wait for part of $t$ and then go?
2. Can you describe the best rule in words, without a table?
3. How would you check your numbers without trusting your formula?
4. The time left follows some other known distribution. What changes?
5. Some streets are closed, and each street now takes a known time to drive. What changes?
6. How much is the timer worth to the driver, and how does the answer grow with $n$?
7. You want a small chance of a very long trip, and not only a small average. What changes?

## Assumptions

1. **Red means right:** The candidate wrote that red allows a move to the left. A left move cannot help you reach the bottom right from the top left, so the source page reads it as right. This bank does the same. Ask the interviewer to confirm it.
2. **Equal colors:** The candidate did not give the chance of each color. The source page adds that both are equally likely, and this bank does the same. The first variant drops this assumption.
3. **You see the timer:** The candidate confirmed that the time left is visible.
4. **Ties:** When going now and waiting have the same expected cost, you go now. So you wait only when waiting is strictly cheaper.
5. **Zero and full times:** The values $t = 0$ and $t = 1$ are accepted, although a uniform draw hits them with probability zero. A light with $t = 0$ still counts as its current color, and waiting for the switch costs nothing.
6. **Walls:** On the bottom row a down move leaves the grid, and in the last column a right move does. You must wait whenever the color allows only such a move.
7. **The target:** The trip ends on arrival, so the light at the target does not matter.
8. **Lights for the drive:** Every trip has $2(n-1)$ moves. `drive` reads that many lights, ignores extra ones, and raises `ValueError` when there are too few.
9. **Bad input:** A size that is not an integer of at least 1, an unknown color, a time outside its range, a probability outside $[0, 1]$, or a `max_time` that is not positive and finite raises `ValueError`. So does a call to `should_wait` at the target or outside the grid.
