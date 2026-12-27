# u028: Seat assignment that maximizes distance (no leaving)

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE (Software Engineer) | **Level:** untagged | **Round:** onsite coding, second coding round, 60 minutes | **Reported:** May 2026 (last asked 15 May 2026) | **Mentions:** 1, from the trend guide for May to Oct 2026 | **Difficulty:** medium

**Source:** a reported Uber interview (May 2026). One question page and one experience report were available, and both describe the same single report. The report gave no hint and no test cases.

## Problem

A row has `n` seats, numbered `0` to `n - 1`. Employees arrive one at a time, and each one needs a seat right away. A seated person never moves and never leaves.

Implement the class `AssignSeat(n)` with one method:

- `assign() -> int` seats the next person and returns the seat index.

The first person takes seat 0. Every later person takes an empty seat whose distance to the nearest occupied seat is as large as possible. The distance between seats `a` and `b` is `|a - b|`. When several seats are equally good, take the one with the smallest index.

## Examples

This example comes from the source. The interviewer accepted 4 or 5 on the third call, because both are at distance 4 from the nearest person. The smallest-index rule gives 4.

```text
AssignSeat(10)
assign() -> 0
assign() -> 9
assign() -> 4
```

These examples are mine.

```text
AssignSeat(10), all calls:  0, 9, 4, 2, 6, 1, 3, 5, 7, 8, then -1
AssignSeat(5), all calls:   0, 4, 2, 1, 3, then -1
AssignSeat(1):              0, then -1
```

## Constraints

The source's rewrite of the problem gives these typical limits. The original report gives none.

- $1 \le n \le 10^9$, or smaller for a simple approach
- $1 \le m \le \min(n, 2 \cdot 10^5)$ calls to `assign()`
- The target time is $O(\log m)$ per call.

## Variants

1. **Simple version:** `AssignSeatSimple(n)` returns the same seats and is meant for a small number of people. The source says that such a version is usually enough.
2. **Largest index on a tie:** `AssignSeat(n, tie="largest")` takes the largest index among equally good seats. For `n = 10` the third call returns 5. The source accepts this answer, and the parameter is mine.
3. **Any tied seat:** `AssignSeatAnyTie(n)` may return any of the equally good seats. This is the rule in the original report.
4. **People can leave:** `ExamRoom(n)` has `seat() -> int` and `leave(seat)`, as in LeetCode 855. The source advises you to practice this full problem and then to remove the leave operation.

Example for variant 4, which is mine:

```text
ExamRoom(10)
seat() -> 0, 9, 4, 2     four calls
leave(4)
seat() -> 5              seats 5 and 6 are both at distance 3
```

## Follow-ups

The report lists no follow-up questions. These are likely ones, and all of them are mine.

1. Confirm the tie rule and the first-seat rule. How does your code change if they change?
2. The row has $10^9$ seats. Does your memory use depend on `n`?
3. Can you do better than $O(\log m)$ per call when any tied seat is allowed?
4. People can now leave. What breaks in your design, and how do you repair it?
5. Some seats are already occupied before the first call. What changes?
6. Several threads call `assign()` at the same time. How do you keep it correct?

## Assumptions

- **Tie rule:** The smallest index wins. The original report accepts either seat, and the source's rewrite requires the smallest index.
- **First person:** The first person takes seat 0 under every tie rule, because the source states this.
- **Full row:** `assign()` and `seat()` return `-1` when no seat is empty. The problem text does not cover this case, but the source's own code returns `-1`.
- **Neighbors:** A person may sit directly next to another one, at distance 1, when nothing better is left.
- **Distance to the wall:** A wall does not count as a person, so only occupied seats matter.
- **Leaving:** `leave(seat)` on an empty or invalid seat raises `ValueError` and changes nothing. After everyone leaves, the next person takes seat 0 again.
- **Invalid input:** An `n` that is not an integer (booleans included) or is below 1 raises `ValueError`. So does an unknown `tie` value.
- **Upper size limits:** The code does not enforce them.
- **Threads:** Each object serves one thread.
