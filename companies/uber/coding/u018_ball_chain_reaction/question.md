# u018: Minimum triggers to absorb all balls by chain reaction

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: SWE | level: not reported | round: online assessment, 90 minutes | reported month: Jun 2026 | difficulty: hard (source label) | mentions: 1 (medium frequency)

**Source:** a reported Uber interview (Jun 2026). The full question page was available. It is also listed under the names "Splash Zone" and "Balls Connection", and it was paired with u006 in the same assessment.

## Problem

Several balls lie on a flat plane at whole-number positions. You receive `points`, where `points[i] = [x, y]` is the position of ball `i`, and a whole number `d`.

Two balls attract each other directly when the straight-line (Euclidean) distance between them is strictly less than `d`. A distance of exactly `d` is too far.

Attraction spreads as a chain reaction. If ball A attracts B, and B attracts C, then starting at any one of the three absorbs all three, even when A and C are far apart. The whole chain finishes within the same second.

In each second you choose one ball that is still on the plane and start its chain reaction. Write `min_seconds_to_absorb(points, d)`, which returns the smallest number of seconds needed to absorb every ball.

## Examples

The first three examples come from the source. The last three are mine.

| From | points | d | answer | Reason |
|---|---|---|---|---|
| source | `[[0,0],[1,0],[2,0],[10,0]]` | 2 | 2 | Balls 0, 1 and 2 form one chain with gaps of 1. Ball 3 is alone. |
| source | `[[0,0],[3,0],[0,4]]` | 6 | 1 | The three distances are 3, 4 and 5, and all are below 6. |
| source | `[[0,0],[2,0],[4,0]]` | 2 | 3 | Neighbors are exactly 2 apart, so no ball attracts another. |
| mine | `[[7,-7]]` | 1 | 1 | One ball needs one second. |
| mine | `[[0,0],[3,4]]` | 5 | 2 | The distance is exactly 5. With `d = 6` the answer is 1. |
| mine | `[[2,2],[2,2]]` | 1 | 1 | Two balls at one position are 0 apart. |

## Constraints

These limits come from the source.

- `1 <= len(points) <= 1000`
- `-10^6 <= x, y <= 10^6`
- `1 <= d <= 10^6`
- All values are integers.

## Variants

1. **Same row or column (source, a minority report):** Two balls attract directly only when they share a row (equal `y`) or a column (equal `x`), and the gap along the other axis is at most `d`. A gap of exactly `d` counts here. The chain rule and the task stay the same. Write `min_seconds_same_line(points, d)`, and make it faster than checking every pair. The source page describes this rule in its introduction and the Euclidean rule in its requirements, so ask which one applies.
   - Example (mine): `[[0,0],[2,0],[4,0]]` with `d = 2` gives 1.
   - Example (mine): `[[0,0],[1,1]]` with `d = 5` gives 2, because the balls share no row or column.
2. **A second method (source note):** Solve the base problem again in a different way, as `min_seconds_to_absorb_second_way(points, d)`.
3. **Many balls (mine):** The Euclidean rule stays, but there are about 50,000 balls spread over the plane. Write `min_seconds_many_balls(points, d)`.

## Follow-ups

The first follow-up comes from the source, which says that interviewers sometimes ask it. The others are mine.

1. Defend the time bound of your solution. What does one operation on your grouping structure cost, averaged over the whole run, and why?
2. Which integer width do you need in C++ or Java, and is it safe to take a square root?
3. Balls arrive one at a time, and you must report the current answer after each arrival. What do you do?
4. You receive many values of `d` for the same balls. How do you answer all of them?
5. Each ball has its own reach, so ball A can attract B while B does not attract A. What is the answer now?
6. Return which balls to start, in addition to the number of seconds.

## Assumptions

- **Which rule:** The base problem uses the Euclidean rule with a strict comparison. The row and column rule is a separate function.
- **Exact ties:** A distance of exactly `d` does not attract under the Euclidean rule. A gap of exactly `d` does attract under the row and column rule.
- **Shared position:** Two balls may share a position. Their distance is 0, so they attract each other under both rules for every valid `d`.
- **Chain speed:** A chain reaction finishes within its second, however long the chain is.
- **Other balls in between:** Balls do not block each other. Under the row and column rule, a ball that lies between two others does not stop them from attracting directly.
- **Empty input:** The source promises at least one ball. An empty list returns 0.
- **Invalid input:** A point that is not a list or tuple of exactly two plain integers raises `ValueError`. A value of `d` that is not a plain integer, or that is below 1, also raises it. Booleans and floats are rejected.
- **Size limits:** Values beyond the stated limits are accepted, and the answers stay exact.
- **Input safety:** The functions do not change `points`.
