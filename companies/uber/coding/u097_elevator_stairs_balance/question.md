# u097: Balance elevator time and stair time under an energy limit

**Kind:** coding. **Topic:** binary search on index and on answer. **Roles:** SWE. **Level:** not given. **Round:** online assessment, 90 minutes. **Reported month:** Feb 2026. **Mentions:** 3.

This is a reported Uber interview (Feb 2026).

## Problem

You must go up `n` floors. You first ride an elevator for `m` floors, and you choose the integer `m` with `0 <= m <= n`. You then walk the remaining `n - m` floors by the stairs.

- **Input:** The integers are `n` (floors), `e1` (energy gained per elevator floor), `t1` (time per elevator floor), `e2` (energy used per stair floor) and `c` (the constant in the stair time formula).
- **Elevator:** After the ride you hold `m * e1` energy, and the ride takes `m * t1` time.
- **Stairs:** Each stair floor takes `ceil(c / E)` time, where `E` is the energy you hold just before that floor. Your energy then drops by `e2`.
- **Valid split:** The energy at the start of the stairs must be at least `(n - m) * e2`. A stair floor climbed with zero energy is not allowed, so such a split is not valid.
- **Output:** Return the smallest value of `|elevator time - stair time|` over all valid splits.

## Examples

The source shows no examples. All of the examples below are mine.

| n | e1 | t1 | e2 | c | Output | Why |
|---|---|---|---|---|---|---|
| 6 | 4 | 2 | 2 | 40 | 2 | With `m = 4` the elevator takes 8 and the two stair floors take 3 + 3 = 6. |
| 4 | 10 | 3 | 5 | 20 | 3 | `m = 0` and `m = 1` are not valid. With `m = 2` the times are 6 and 3. |
| 3 | 0 | 5 | 1 | 10 | 15 | The elevator gives no energy, so only `m = 3` is valid. |
| 3 | 2 | 1 | 0 | 12 | 1 | With `m = 2` the times are 2 and 3. `m = 0` would climb with zero energy. |
| 0 | 7 | 7 | 7 | 7 | 0 | There are no floors, so both times are 0. |

## Constraints

The source gives no numeric limits. The limits below are my practice assumptions.

- All five inputs are integers and none is negative.
- For the base problem, take `n <= 10^5`.
- For the large-input follow-up, take `n <= 10^12` and `c <= 10^8`.

## Variants

- **Rounding down:** The source says that the wording can differ between assessments, and it names `floor` as the other rounding rule to check. Here each stair floor takes `floor(c / E)` time. With the inputs of the first example the output is 4.

## Follow-ups

The source shows no follow-up questions. Both follow-ups below are mine, for practice.

1. **Which split:** Return the chosen `m` together with the smallest difference. When several splits tie, return the smallest `m`.
2. **Very tall building:** Answer the base problem when `n` is as large as `10^12` and `c` is at most `10^8`.

## Assumptions

- **Elevator time:** It is `m * t1`, read from the time per elevator floor.
- **Zero stair floors:** With `m = n` the stair time is 0, and the split is valid even with zero energy.
- **Enough energy:** Holding exactly `(n - m) * e2` energy is valid.
- **Zero energy:** A stair floor entered with zero energy makes the split invalid, even when `c = 0`. This can only happen under the first rule when `e2 = 0`.
- **No valid split:** This cannot occur for valid inputs, because `m = n` has no stair floors.
- **Zero constants:** `c = 0` and `t1 = 0` are allowed.
- **One split:** `stair_time(n, m, e1, e2, c)` returns the stair time for one given `m`, with each floor rounded up. It returns `None` when that split is not valid.
- **Bad input:** A negative value, a non-integer, or an `m` outside `0..n` raises `ValueError`.
- **Rounding:** The base problem rounds up, as the source states.
