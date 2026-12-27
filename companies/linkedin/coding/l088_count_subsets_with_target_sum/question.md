# l088: Count subsets with a given sum

**Kind:** coding | **Topic:** dynamic programming on sequences, knapsack and intervals | **Roles:** not stated | **Level:** not stated | **Round:** not stated | **Reported:** month not stated | **Mentions:** 1

**Source:** a reported LinkedIn interview (month not stated). Only a short title was available. The statement, the examples, the variants and the follow-ups below are mine, and they follow the standard form of the problem.

## Problem

You receive a list `arr` of non-negative integers and an integer `target`.

Write `count_subsets_with_sum(arr, target)`. It returns how many subsets of the list add up to exactly `target`.

A subset is a choice of positions, and each position is used at most once. Equal values at different positions therefore give different subsets.

## Examples

All of these examples are mine.

| `arr` | `target` | Output | Why |
|---|---|---|---|
| [1, 1, 2, 3] | 4 | 3 | {1, 3} twice, once for each 1, and {1, 1, 2} |
| [5, 1, 8, 3, 2] | 10 | 2 | {5, 3, 2} and {8, 2} |
| [2, 2, 2] | 4 | 3 | any two of the three positions |
| [0, 0, 1] | 1 | 4 | each zero may be in or out |
| [3] | 0 | 1 | the empty subset |
| [] | 0 | 1 | the empty subset |
| [1, 2] | 7 | 0 | the whole list sums to 3 |

## Constraints

The source gives no limits. These limits are mine, for practice.

- The list has at most 1,000 elements.
- The target is at most 10,000.
- Every element is a non-negative integer.
- The exact count is wanted, however large it is.

## Variants

The source shows no variants. All of these are mine.

- **Variant 1, modulus:** `count_subsets_with_sum_modulo(arr, target, modulus)` returns the count modulo a positive integer. For ten zeros, target 0 and modulus 1000, it returns 24.
- **Variant 2, distinct by value:** `count_distinct_subsets_with_sum(arr, target)` counts different collections of values. For [1, 1, 2, 3] and target 4, it returns 2.
- **Variant 3, signs:** `count_sign_assignments(arr, target)` puts a plus or a minus sign on every element and counts the ways to reach `target`. For [1, 1, 1, 1, 1] and target 3, it returns 5.
- **Variant 4, any integers:** `count_subsets_any_integers(arr, target)` allows negative and very large values. The list has at most 36 elements. For [-1, 1, 2] and target 1, it returns 2.

## Follow-ups

The source shows no follow-ups. All of these are mine.

1. What are the time and the space of your solution? Is it polynomial in the size of the input?
2. How large can the answer be, and what does that mean in Java or C++?
3. The target is close to the sum of the whole list. Can you do less work?
4. The target is near $10^{15}$, but the list has about 36 elements. What do you do?
5. What changes if values can be negative?
6. What changes if each element can be used any number of times?
7. How would you list the subsets as well as count them?

## Assumptions

- **Equal values:** Equal values at different positions count separately. Variant 2 covers the other reading.
- **Empty subset:** The empty subset is valid and has sum 0. So target 0 has a count of at least 1.
- **Zeros:** A zero may be in or out of any subset, so each zero doubles the count.
- **Negative target:** The count is 0 in the base problem and in Variants 1 and 2, because the values are non-negative. Variants 3 and 4 treat a negative target as an ordinary target.
- **Signs on zero:** In Variant 3, +0 and -0 are two different ways, because the signs belong to positions.
- **Bad input:** An element or a target that is not an integer raises `ValueError`. A boolean is not accepted as an integer. A negative element raises `ValueError` everywhere except in Variant 4. A modulus below 1 also raises `ValueError`.
- **Input list:** The functions do not change `arr`.
