# h038: Consecutive numbers sum

**Metadata:** kind coding | topic arrays, hashing and prefix sums | role SWE | level untagged | round onsite coding 1 | reported Jul 2026 (interviews from Apr to Jun 2026) | mentions 1 | difficulty untagged

**Source:** This is a reported Airbnb interview (Jul 2026). It was the first coding question of a Beijing onsite. A full statement with two examples was available. The hint and test panels on the page were closed.

## Problem

You receive a positive integer `n`. A run is a group of neighboring integers, such as 4, 5, 6. Every number in the run must be at least 1, and a run may hold a single number.

Return how many different runs add up to `n`. A run is identified by its first number `start` and its size `length`. Two runs are different when either value differs.

## Examples

The first two rows come from the source. The other rows were written for this bank.

| `n` | Result | Runs |
|---|---|---|
| 5 | 2 | 5, and 2+3 |
| 15 | 4 | 15, 7+8, 4+5+6, and 1+2+3+4+5 |
| 1 | 1 | 1 |
| 3 | 2 | 3, and 1+2 |
| 8 | 1 | 8 |
| 9 | 3 | 9, 4+5, and 2+3+4 |

## Constraints

- `1 <= n <= 10^9`

## Variants

The source shows no variants. These two were written for this bank.

1. **List the runs:** Return the `(start, length)` pairs themselves, with the shortest run first.
2. **Any integers:** The run may also contain zero and negative numbers. Count the runs that add up to `n`. For `n = 5` the result is 4, because -1+0+1+2+3 and the run from -4 to 5 now count too.

## Follow-ups

The source shows no follow-ups. These were written for this bank.

1. Your answer for 8 is 1. Which values of `n` have only one run, and why?
2. `n` can now be far above 10^9, for example `2**200 * 3**5`. Can you still answer?
3. You must answer the question for every `n` from 1 to `limit`. Can you do better than one separate call per value?
4. How would you test this function?

## Assumptions

- **Single number:** The run that holds only `n` counts, so the result is at least 1. The source says "one or more".
- **Smallest start:** A start of 1 is allowed and a start of 0 is not. So 3 = 0+1+2 does not count in the base problem.
- **Order:** Runs are ascending, so 2+3 and 3+2 are the same run.
- **Order of the list in variant 1:** Pairs are sorted by `length`, from small to large.
- **Bad input:** A value below 1, a boolean, or a value that is not an integer raises `ValueError`.
- **Upper limit:** The code accepts values above 10^9, although the source stops there.
- **Table in follow-up 3:** The result has `limit + 1` entries, and entry 0 is 0. A `limit` of 0 returns `[0]`, and a negative `limit` raises `ValueError`.
