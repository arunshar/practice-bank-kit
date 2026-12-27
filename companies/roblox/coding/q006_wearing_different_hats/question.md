# q006: Ways to give people different hats, and the best total score

**Kind:** coding | **Topic:** dynamic programming on sequences, knapsack and intervals | **Difficulty:** hard | **Roles:** SWE, including frontend and full stack | **Level:** early career in the September report, experienced full-time hire in the June report | **Round:** onsite coding, and virtual onsite | **Reported:** Jun and Sep 2026 | **Mentions:** 2

**Source:** two reported Roblox interviews (Jun 2026 and Sep 2026). The candidates described the task briefly. The input format, the limits and the example come from a written-up version on the same pages. The hint and test case panels were closed, so their content is not known.

## Problem

There are `n` people and `m` hats. The hats are numbered from 1 to `m`, and hat `h` is worth `points[h]`. Each person gives a list of the hats that he or she accepts.

A valid assignment gives every person exactly one hat from that person's own list, and no hat goes to two people. Some hats may stay unused. The score of an assignment is the sum of the values of the hats that people wear.

Return two numbers:

1. The number of valid assignments.
2. The largest score over all valid assignments.

Return `0 0` when no valid assignment exists.

**Input format:**

- The first line holds `n m`.
- Each of the next `n` lines holds a number `k`, followed by the `k` hat numbers that this person accepts.
- The last line holds the values of hats 1 to `m`.

**Output format:** Print the count, one space, and the largest score.

**Functions to write:**

- `assignments_and_best(preferences, points)` returns the pair `(count, best)`. Python lists start at 0, so the value of hat `h` is `points[h - 1]`.
- `solve_score_text(text)` reads the input format above and returns the output line.

## Examples

**Example 1 (from the source):**

```text
Input:
2 3
2 1 2
2 2 3
5 7 4

Output:
3 12
```

The valid hat pairs are (1, 2), (1, 3) and (2, 3). Their scores are 12, 9 and 11.

The other examples are ours.

**Example 2:** Only one assignment works, because the second person needs hat 1.

```text
Input:
2 2
2 1 2
1 1
9 1

Output:
1 10
```

**Example 3:** Both people accept only hat 1, so nothing works.

```text
Input:
2 2
1 1
1 1
8 3

Output:
0 0
```

**Example 4:** One assignment exists, and its score is 0.

```text
Input:
1 1
1 1
0

Output:
1 0
```

## Constraints

- `1 <= n <= 10`
- `1 <= m <= 10`
- `1 <= k <= m`
- `0 <= points[h] <= 10^9`

These limits come from the written-up version. The candidates said only that the interview used fewer hats and people than the well-known public problem (LeetCode 1434).

## Variants

**Variant 1, count only (from the source, Jun 2026):** Hats have no values. Person `i` accepts the hats in `hats[i]`, and hat numbers are positive integers. Return the number of valid assignments modulo `10^9 + 7`.

- The input has `n` on the first line, and then `n` lines that hold `k` and `k` hat numbers. The output is one integer.
- The standard limits are `1 <= n <= 10`, at most 40 hats in a list, and hat numbers from 1 to 40. A list has no repeated hat.
- The interview used smaller limits, and the report does not give them. The candidate said that a brute force solution was enough.
- Write `count_assignments(hats)` and `solve_count_text(text)`.
- Our examples: `[[6, 9], [9]]` gives 1, `[[1, 2], [1, 2], [1, 2]]` gives 0, and `[[1, 2, 40], [1, 2, 40], [1, 2, 40]]` gives 6.

## Follow-ups

The reports list no follow-up questions. These are ours, and an interviewer could ask them.

1. Return one assignment that reaches the largest score. Write `one_best_assignment(preferences, points)`. Entry `i` of the result is the hat of person `i`.
2. There are now a few hundred people and hats, and only the largest score matters. Write `best_total(preferences, points)`, which returns `None` when no valid assignment exists.
3. Can the count also be computed quickly at that size?
4. How many assignments reach the largest score?
5. The value now depends on both the person and the hat. What changes?
6. Suppose that a person may go without a hat. What changes?

## Assumptions

1. **Scoring rule:** The score is the plain sum of the values of the worn hats. The September report mentions a separate array of hat values and gives no other rule.
2. **What counts as different:** Two assignments differ when at least one person wears a different hat.
3. **Modulus:** The score form returns the exact count, because the source shows no modulus there. Only Variant 1 uses `10^9 + 7`.
4. **Zero scores:** `0 0` means that no assignment exists, and `1 0` means that one exists with score 0. The count tells them apart.
5. **Repeated hats in one list:** A repeated number means the same hat, so it counts once.
6. **Empty cases:** A person with an empty list makes every assignment invalid, so the answer is `0 0`. With no people there is one empty assignment, so the answer is `1 0`. Both cases are outside the source limits.
7. **Bad input:** The functions raise `ValueError` for a hat number below 1, a hat number above `m` in the score form, a negative value, or a number that is not an integer. The text forms accept ASCII digits only, and they reject missing or extra numbers.
8. **Ties:** Equal scores do not change the two returned numbers. `one_best_assignment` returns the lexicographically smallest list among the best ones.
9. **Larger inputs:** The functions do not reject inputs above the limits. The base functions are meant for about 10 people.
