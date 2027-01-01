# u114: Choose K shuttle pickup points for N riders

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** SWE, MLE | **Level:** not stated | **Round:** onsite coding | **Reported month:** Jan 2026 | **Mentions:** 1, marked as a single report | **Difficulty:** medium

**Source:** a reported Uber interview (Jan 2026). The page gives the task, the distance, some notes on what the interviewer looks for, and three ways in which the task may change. It gives no examples and no limits. It also shows a reference program, and the signature of the base function comes from there.

## Problem

A shuttle service has `N` riders, and it knows the coordinates of each one. It wants to open `K` pickup locations. Each rider walks to the nearest pickup location. Walking follows a street grid, so the distance between two points is the L1 distance:

$$\text{dist}((x_1, y_1), (x_2, y_2)) = |x_1 - x_2| + |y_1 - y_2|$$

Choose the `K` locations so that the total walking distance of all riders is as small as possible. A location may be anywhere on the plane, and it does not have to be at a rider.

The interviewer wants to see a correct formulation, a practical method and an honest statement of what the method guarantees.

Write two functions.

- `total_distance(points, pickups)` returns the sum over all riders of the distance to the nearest pickup location.
- `k_shuttle_pickups(points, k, max_iters=50)` returns a list of `k` locations. The order of the list does not matter.

The result of `k_shuttle_pickups` must meet these rules. I wrote them so that the task can be tested.

1. For `k = 1`, the total distance is the smallest possible.
2. For `k > 1`, the result must be stable, and it does not have to be the best one. Put each rider in the group of the closest location, and let the earlier one in the list win a tie. The result is stable when no single pickup location can lower the total distance of its own riders by moving.
3. If the method works in rounds, `max_iters` is the largest number of rounds. Rule 2 may fail when this limit stops the method early.

## Examples

The source shows no example. All of these are mine. The last column is the smallest possible total distance.

| # | Riders | `k` | One best choice | Total |
|---|---|---|---|---|
| 1 | `(0,0) (4,0) (2,6)` | 1 | `(2,0)` | 10 |
| 2 | `(0,0) (4,0)` | 1 | `(4,0)`, or any other point between the two riders | 4 |
| 3 | `(0,0) (10,10) (0,2) (2,0) (10,12) (12,10)` | 2 | `(0,0) (10,10)` | 8 |
| 4 | `(0,0) (0,2) (10,0) (10,2)` | 2 | `(0,1) (10,1)` | 4 |
| 5 | `(1,1) (1,1) (5,5)` | 2 | `(1,1) (5,5)` | 0 |

For example 4, the locations `(10,0) (10,2)` are stable too, and their total is 20. Rule 2 accepts both answers.

## Constraints

The source gives no limits, except that `k` lies between 1 and the number of riders. I chose the others.

- `1 <= k <= N`
- Coordinates are integers and may be negative.
- `N * k * max_iters` is at most about $10^7$ for pure Python.

## Variants

Variant 1 follows a note in the source. Variants 2 and 3 are changes that the source names. The interfaces are mine.

1. **Better totals:** Write `better_pickups(points, k, effort=20, max_iters=50, seed=0)`. Its total is never larger than the total of `k_shuttle_pickups` with the same `max_iters`. The argument `effort` is an integer of at least 0, and a larger value allows more work. With `effort = 0` the two totals are equal. Equal arguments give equal results. With the default arguments it must reach the best total in examples 3 to 5.
2. **Riders on one street:** All riders stand on a line, so each one has a single coordinate. Write `pickups_on_a_line(positions, k)`. It returns the pair of the smallest possible total distance and a sorted list of `k` positions that reaches it. This answer must be exact for every `k`. For the positions `1 2 3 10 11 30`, `k = 3` gives the total 3, and `k = 2` gives the total 18.
3. **Only some locations are allowed:** Pickup locations must come from a given list, such as street intersections or the riders' own positions. Write `pickups_from_allowed(points, k, allowed, max_iters=50)`. Rules 1 to 3 hold again, but every location, and every possible move, is limited to `allowed`. For the riders `(0,0) (0,2) (9,1) (10,2)`, `k = 2` and the allowed locations `(5,5) (0,1) (9,2) (1,0)`, the only best choice is `(0,1) (9,2)`, and its total is 4. As in the base task, a stable answer with a larger total is accepted.

## Follow-ups

Questions 1 to 4 come from the source. I added the others.

1. Why is your answer for `k = 1` exact? Prove it in two minutes.
2. Can your method return a poor answer for `k > 1`? Build a small input on which it does.
3. What does your code do when a pickup location has no riders?
4. What does one round cost, and can you promise the best answer for `k > 1`?
5. Does your method stop without the round limit?
6. How would you choose `k`?
7. Each shuttle has a limited number of seats. What changes?
8. There are ten million riders. What changes?
9. The distance is the straight-line distance, or the real walking time. What changes?

## Assumptions

1. **Result size:** The list always has `k` entries. Two entries may be equal, for example when several riders stand at the same point.
2. **Riders at the same point:** They are separate riders, and each one counts.
3. **Pickup without riders:** Such a location is allowed in the result, and rule 2 does not restrict it.
4. **Allowed list:** In variant 3, `k` is at most the number of entries in `allowed`, and it may be larger than the number of riders.
5. **Bad input:** `ValueError` is raised for an empty list of riders, pickup locations or allowed locations. It is also raised for a point that is not a pair of integers, for a `k` outside its range, for `max_iters` below 1 and for `effort` below 0. A boolean is not accepted as an integer.
6. **Input:** The functions do not change their arguments.
