# g018: Count Perfect Wake Numbers up to N (digit DP)

**Metadata:** kind coding, topic dynamic programming on sequences, roles SWE, level not fully stated (one report was an SDE III round, which used the minority rule), round phone screen, tech screen or onsite coding (45 minutes), reported Oct 2026, mentions 1. Source: a reported Google interview (Oct 2026). Difficulty was reported as hard.

## Problem

Call a positive integer a Perfect Wake Number when its decimal digits meet three rules.

1. All of its digits are different from one another.
2. None of its digits is 0.
3. No interior digit is strictly smaller than both of the digits beside it. In other words, the digit string has no strict valley.

The first and last digits have only one neighbor each, so they can never be a valley themselves. They can still create a valley at the digit next to them.

**Part 1 (warm-up):** Write `is_perfect_wake(n)`, which returns whether `n` is a Perfect Wake Number.

**Part 2 (main question):** Given a positive integer `n`, return how many Perfect Wake Numbers lie in the range `[1, n]`.

## Examples

| Input | Perfect? | Reason |
|---|---|---|
| 196 | yes | The digits 1, 9 and 6 differ, none is 0, and 9 is above its neighbors. |
| 23 | yes | It has two different nonzero digits and no interior digit. |
| 12463 | yes | The digits differ, and every interior digit has a smaller neighbor on its left. |
| 1546 | no | The digit 4 sits between 5 and 6, which are both larger. |
| 320 | no | It contains a 0. |
| 34321 | no | The digit 3 appears twice. |
| 123 | yes | It is perfect under the main rule and fails only under the minority rule below. |

One round fixed the range to `[1, 9999]`. Under the main rule the count is 1425.

## Variants

**Minority rule (one SDE III round):** The interviewer phrased the third rule as "no digit may have a neighbor higher than itself." Under that wording 123 fails, because 2 has the higher neighbor 3. The two rules give different answers, so the candidate must ask which one applies before coding.

**Fixed range:** Count only in `[1, 9999]`.

**Exactly K digits:** Count the Perfect Wake Numbers that have exactly `K` digits.

## Follow-ups

1. What is the complexity of the Part 1 checker, and of a brute-force count?
2. The interviewer may first restrict the count to the first two digits only. Generalize from there to the full digit DP.
3. How does the solution change for the exactly-K-digit count?
4. **Extra practice (not in the report):** What happens when `n` is huge, such as $10^{18}$?
5. **Extra practice (not in the report):** How would you count in a range `[L, R]`?
6. Can you verify the DP with a generator or a closed form? The preparation notes suggested comparing a backtracking generator with brute force up to 9999.

## Assumptions

- The default third rule is the no-valley rule. The minority wording is read as "every interior digit must be strictly greater than both neighbors," since a literal reading that applies to the end digits too would allow only one-digit numbers.
- Input `n` is an integer. Any `n <= 0` gives a count of 0, and the checker returns false for it.
- Single-digit numbers 1 to 9 are perfect, because they have no repeats, no zero and no interior digit.
- `n` may be much larger than any perfect number. The largest perfect number is 987654321, so every `n` at or above it gives the full total of 9841.
- For the exactly-K-digit variant, any `K <= 0` or `K > 9` gives 0.
