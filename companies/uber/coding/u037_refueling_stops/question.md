# u037: Minimum number of refueling stops

- **Kind:** coding
- **Topic:** heaps, top-k, intervals and sweep line
- **Difficulty:** not given
- **Roles:** Software Engineer
- **Level:** SDE II
- **Round:** onsite data structures and algorithms round
- **Reported month:** Jul 2026
- **Mentions:** 1 between May and Oct 2026
- **Source:** a reported Uber interview (Jul 2026)

**What the source holds:** The candidate wrote two lines. They called the question a variant similar to LeetCode 871 and did not say what changed. The page adds a full statement of the standard problem with its input format and limits. It gave no test cases, so no source example is available.

## Problem

A car stands at position 0 on a straight road and must reach position `target`. It starts with `start_fuel` units of fuel and burns one unit for each unit of distance.

There are `n` fuel stations on the way. Station `i` is a pair `(position, fuel)`, and the stations are listed by strictly increasing position. When the car is at a station, it can drive past, or it can stop and take all the fuel there. A station can be used at most once.

Find the smallest number of stops that gets the car to `target`. Return `-1` when no plan gets there.

| Call | Result |
|---|---|
| `min_refuel_stops(target, start_fuel, stations)` | The fewest stops, or `-1`. |
| `solve(text)` | The same answer as a string, read from the text format below. |

The text format has `target start_fuel` on the first line, `n` on the second line, and then `n` lines of `position fuel`.

The interviewer asked for a solution that is optimal in both time and space. The candidate says that the round stressed the data structures, the time complexity and the code quality.

## Examples

All of these examples are mine, because the source page showed none.

| # | target | start_fuel | stations | Result | Reason |
|---|---|---|---|---|---|
| 1 | 50 | 15 | (10, 20), (15, 5), (30, 25), (40, 10) | 2 | Stops at 10 and 30 give 15 + 20 + 25 = 60 units. |
| 2 | 12 | 12 | (3, 9) | 0 | The starting fuel is exactly enough. |
| 3 | 20 | 5 | (6, 30) | -1 | The car runs dry one unit before the station. |
| 4 | 10 | 4 | (4, 6) | 1 | The car arrives with an empty tank and can still refuel. |
| 5 | 5 | 0 | (1, 10) | -1 | The car cannot move. |
| 6 | 7 | 6 | none | -1 | There is no station to use. |

Example 1 as text is `50 15`, `4`, `10 20`, `15 5`, `30 25`, `40 10`, one item per line. The output is `2`.

## Constraints

- $1 \le target \le 10^9$
- $0 \le start\_fuel \le 10^9$
- $0 \le n \le 10^5$
- $1 \le position < target$
- $1 \le fuel \le 10^9$

## Variants

The source does not describe the variant that was asked. These three are my own guesses at likely changes, and each one has code.

1. **Constant extra memory:** `min_refuel_stops_reordering(target, start_fuel, stations)` returns the same count. It may reorder the given list, but it must not build a second list that grows with `n`.
2. **Return the plan:** `refuel_plan(target, start_fuel, stations)` returns the positions of the stops in increasing order, or `None` when the target is out of reach.
3. **Limited tank:** `min_refuel_stops_with_capacity(target, start_fuel, stations, capacity)` adds a tank size. Fuel above `capacity` is lost at the pump. For `target = 30`, `start_fuel = 10`, `capacity = 10` and stations (5, 20), (15, 10), (20, 10), the answer is 3. Without the limit it is 1.

## Follow-ups

The first follow-up comes from the source. The others are mine.

1. Can you make the solution optimal in time and in space?
2. How do you prove that your choice of stations gives the fewest stops?
3. What changes when the stations arrive as a stream, or in no particular order?
4. How far can the car get with at most `k` stops?
5. What changes when each station sells fuel at a price and the goal is the lowest cost?

## Assumptions

- **Variant:** The report does not say how the question differed from the standard problem, so the base problem is the standard one.
- **Touching:** Arriving at a station or at the target with exactly 0 units counts as arriving.
- **Tank size:** The tank has no limit in the base problem.
- **All or nothing:** A stop takes all of the station's fuel. A partial fill is not allowed.
- **Zero stops:** The answer is 0 when the starting fuel already reaches the target.
- **Invalid input:** The functions raise `ValueError` for a target below 1, negative starting fuel, a station outside `1 <= position < target`, fuel below 1, or positions that do not strictly increase. They do not enforce the upper limits.
- **Capacity:** The capacity must be at least 1, and the starting fuel must not exceed it. Otherwise the function raises `ValueError`.
- **Ties in the plan:** Several plans can have the fewest stops, and any of them is acceptable. The code prefers more fuel, and then the smaller position.
- **Text input:** Every token must use only the ASCII digits 0 to 9. A wrong number of tokens raises `ValueError`. Any whitespace separates tokens.
