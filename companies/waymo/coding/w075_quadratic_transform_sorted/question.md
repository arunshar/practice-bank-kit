# w075: Sort a sorted array after a quadratic transform

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, 45 minutes | **Reported:** Mar 2026 (last asked 23 Mar 2026) | **Mentions:** 1 (the source labels it a single report) | **Difficulty:** medium

**Source:** a reported Waymo interview (Mar 2026). The source gives the inputs, the output rule and some notes. It shows no examples and no size limits. It says that the task is the same as LeetCode 360 (Sort Transformed Array).

## Problem

You receive a list of integers `nums` that is already in ascending order, and three integers `a`, `b` and `c`. They define the function

$$f(x) = a x^2 + b x + c.$$

Compute $f(x)$ for every element of `nums`, and return all of the results in ascending order. The whole job must take $O(n)$ time, where $n$ is the length of `nums`.

Write this function:

- `sort_transformed(nums, a, b, c)` returns a new ascending list with $n$ values.

## Examples

The source shows no examples. These examples were written for this bank:

| nums | a | b | c | result |
|---|---|---|---|---|
| `[-4, -2, 2, 4]` | 1 | 3 | 5 | `[3, 9, 15, 33]` |
| `[-4, -2, 2, 4]` | -1 | 3 | 5 | `[-23, -5, 1, 7]` |
| `[-4, -2, 2, 4]` | 0 | -2 | 1 | `[-7, -3, 5, 9]` |
| `[-3, 0, 0, 3]` | 1 | 0 | 0 | `[0, 0, 9, 9]` |
| `[-5, -2, 1, 6]` | 1 | 0 | 0 | `[1, 4, 25, 36]` |
| `[1, 2]` | 1 | -3 | 0 | `[-2, -2]` |
| `[1, 5, 8]` | 0 | 0 | 7 | `[7, 7, 7]` |
| `[]` | 1 | 1 | 1 | `[]` |

## Constraints

- The source requires $O(n)$ time. It states that `a`, `b`, `c` and the array values are integers, and that the array is in ascending order. It gives no size limits.
- The source allows `a` to have either sign and to be 0. This bank allows the same for `b` and `c`.
- This bank also lets `nums` be empty and contain repeated values.
- This bank uses Python integers of any size, and the answers must be exact.

## Variants

1. **First k results (added in this bank):** Return only the `k` smallest results, in ascending order. The input may be far too long to read in full, so read as few elements as you can. Write `smallest_transformed(nums, a, b, c, k)`, where `nums` is any ascending sequence with a length and indexing, such as a list or a `range`.

Examples written for this bank:

- `smallest_transformed([-4, -2, 2, 4], -1, 3, 5, 2)` gives `[-23, -5]`.
- `smallest_transformed(range(-10**12, 10**12 + 1), 1, -1, 0, 5)` gives `[0, 0, 2, 2, 6]`.

## Follow-ups

The first one comes from the preparation notes in the source. The others were added in this bank.

1. **Baseline first:** What is the short solution, what does it cost, and which part of the input does it ignore?
2. **Proof:** Why is your method correct for every sign of `a`?
3. **Overflow:** What changes in a language with fixed-width integers?
4. **Real numbers:** What can go wrong when the inputs or the coefficients are floating-point numbers?
5. **Higher degree:** How would you handle a cubic, or a polynomial of degree $d$?
6. **Data on disk:** What would you do when `nums` is a sorted file that does not fit in memory?

## Assumptions

- **Meaning of ascending:** The input is non-decreasing, so equal neighbors are allowed. The output is non-decreasing too.
- **Repeated results:** Every input element produces one output value. Two different elements with the same result therefore give that value twice.
- **Ties:** Equal results are equal integers, so their relative order cannot be seen and any order is accepted.
- **Zero coefficients:** `a = 0` is valid and makes $f$ a straight line. `a = b = 0` is valid and gives `c` repeated $n$ times.
- **Empty and single inputs:** An empty input gives an empty list, and a single element gives a list with one value.
- **Invalid input:** A value or a coefficient that is not an integer raises `ValueError`, and a Boolean counts as invalid. In `sort_transformed`, a list that is not ascending also raises `ValueError`.
- **Range of k:** `k = 0` gives an empty list. A `k` larger than $n$ gives all $n$ results. A negative or non-integer `k` raises `ValueError`.
- **Checks in the variant:** `smallest_transformed` trusts that `nums` is ascending, because a full check would read every element. It checks the type of each element that it reads.
- **Side effects:** Neither function changes its input.
