# g050: Maximum endpoint contribution in an array (total minus middle)

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE AI/ML | level PhD new grad | round onsite coding round 1 | reported Apr to Jun 2026 (the trends report dates the report Sep 2026, which is probably the month it was written) | mentions 1

**Source:** a reported Google interview (Apr 2026 to Jun 2026). Round 2 of the same onsite is g033.

## Problem

You get an integer array `arr` of length `n`. Pick two indices `i` and `j` with `i < j`.

Define `total` as the sum of the slice `arr[i..j]`, with both ends included. Define `middle` as the sum of the elements strictly between `i` and `j`. The middle sum is zero when the two indices are next to each other.

Your score for the pair is `total - middle`. Find a pair with the largest score and print one line in the form `i j bestValue`, using zero-based indices.

When several pairs reach the same best score, print the pair that is smallest in lexicographic order. That means the smallest `i` wins, and among equal `i` the smallest `j` wins.

The input gives `n` on the first token and then the `n` array values.

## Example

| Input | Output | Why |
|---|---|---|
| `n = 5`, `arr = [3, -2, 7, 1, 5]` | `2 4 12` | The slice from index 2 to index 4 sums to 13, the middle element is 1, and 13 - 1 = 12 = 7 + 5. |

## Constraints

- `2 <= n <= 2 * 10^5`
- `-10^9 <= arr[k] <= 10^9`

## Variants

The report gave only the base problem. These variants are extensions written for this bank.

1. **Value only:** Return just the best score without the indices.
2. **Minimum gap:** The two endpoints must satisfy `j - i >= d` for a given `d >= 1`.
3. **Distance penalty:** The score is `arr[i] + arr[j] - (j - i)`, so far-apart endpoints cost more. This is the classic "best sightseeing pair" shape.
4. **Streaming input:** The values arrive one at a time and the array cannot be stored.

## Follow-ups

1. Walk from brute force to prefix sums to the algebraic simplification, and give the complexity at each step.
2. What changes if the tie rule asks for the lexicographically largest pair?
3. What happens with all-negative input, or with many equal maximum values?
4. Could the sum overflow in a fixed-width language such as C++ or Java?
5. The practice version tagged this problem as "Kth largest element". How would you return the best `k` pairs?

## Assumptions:

- Indices are zero-based, because the reported example output `2 4 12` only works with zero-based indices.
- `n >= 2` always holds, so a valid pair exists. The code raises `ValueError` when fewer than two values are given.
- Values are plain integers. Python integers do not overflow, so no special handling is needed in the reference code.
- The tie rule compares `(i, j)` lexicographically, so `i` decides first and `j` breaks a remaining tie.
- The output separates the three numbers with single spaces and has no trailing space.
- For the minimum-gap variant, the code returns `None` when no pair satisfies the gap, which happens when `d > n - 1`.
- For the top-`k` follow-up, pairs are ranked by score descending and then by `(i, j)` ascending.
