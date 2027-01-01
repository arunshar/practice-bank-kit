# p131: Most apples eaten at one per day before they rot

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE, Infra Eng | **Level:** not stated | **Round:** phone screen, 45 minutes | **Difficulty:** medium | **Reported:** Apr 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Apr 2026). The question page gives a full statement and labels the frequency as a single report. It shows no function name, no variant and no follow-up.

## Problem

A tree grows apples on `n` days in a row, which are day 0 to day `n - 1`. On day `i` it grows `apples[i]` new apples, and they rot after `days[i]` days.

You may eat at most one apple on each day, and you never eat a rotten one. You can go on eating after day `n - 1` while good apples are left.

Return the largest number of apples that you can eat in total. The function name in this bank is `max_apples(apples, days)`.

The source does not say whether an apple is still good on day `i + days[i]`. Its first example answers that question, so work out the rule from the example before you write code.

## Examples

Examples 1 and 2 come from the source. The others are mine.

| Example | `apples` | `days` | Result |
|---|---|---|---|
| 1 | [1, 2, 3, 5, 2] | [3, 2, 1, 4, 2] | 7 |
| 2 | [3, 0, 0, 0, 0, 2] | [3, 0, 0, 0, 0, 2] | 5 |
| 3 | [2, 1] | [3, 1] | 3 |
| 4 | [5] | [2] | 2 |
| 5 | [0, 0, 2] | [0, 0, 2] | 2 |
| 6 | [0] | [0] | 0 |

- **Example 2:** You eat on days 0, 1 and 2. Nothing is left on days 3 and 4. You eat the last two apples on days 5 and 6.
- **Example 3:** You eat one apple from day 0, then the apple from day 1, and then the second apple from day 0.
- **Example 4:** You eat on days 0 and 1. The other three apples rot.

## Constraints

- `n` is the length of `apples` and also the length of `days`.
- 1 <= n <= 2 * 10^4.
- 0 <= apples[i] <= 2 * 10^4 and 0 <= days[i] <= 2 * 10^4.
- `days[i]` is 0 exactly when `apples[i]` is 0.

## Variants

The source shows none. These three are my own practice extensions.

- **A, the plan:** Write `eating_plan(apples, days)`. It returns a list of pairs `(day, grown_on)` in order of `day`, one pair for each apple that you eat. `grown_on` is the day on which that apple grew. The list must have the largest possible length. Several plans can be equally long, and any of them is correct.
- **B, a larger appetite:** Write `max_apples_with_limit(apples, days, limit)`. You may eat up to `limit` apples on each day.
- **C, far apart days:** Write `max_apples_sparse(batches)`. Each item is a triple `(grown_on, count, life)`. The triples come in any order, several may share a day, and the three numbers may be as large as 10^9. The running time must not depend on how large these numbers are.

## Follow-ups

The source shows none. These are my own practice questions.

1. Can you prove that your choice on each day is safe?
2. You learn `apples[i]` and `days[i]` only on the morning of day `i`. Does your method still work?
3. `days[i]` can be as large as 10^9. What changes?
4. Each batch has its own taste score, and you want the largest total score. What changes?
5. Where does the same problem appear in a data system?

## Assumptions

- **Rot day:** An apple from day `i` can be eaten on days `i` to `i + days[i] - 1`. It is rotten on day `i + days[i]`.
- **First day:** You may eat an apple on the day it grows.
- **Identical apples:** Only the number of apples counts, except in follow-up 4.
- **Bad input:** All functions raise `ValueError` for a negative number. `max_apples`, `eating_plan` and `max_apples_with_limit` also raise it when the two lists have different lengths.
- **Broken zero rule:** The code accepts an entry where only one of `apples[i]` and `days[i]` is 0. Such a batch adds nothing that you can eat.
- **Empty input:** Two empty lists give 0, an empty plan, or 0 for the sparse version with no batch.
- **Limit of zero:** `limit = 0` gives 0.
- **Input:** The functions leave their arguments unchanged. They do not reject values above the stated limits.
