# g149: Count pairs of touching substrings that use the same set of letters

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE, level L3, round onsite coding (45 minutes), difficulty hard, frequency single report, last asked 8 Nov 2026, mentions 1.

**Source:** a reported Google interview (Nov 2026).

## Problem

Two non-empty strings match when they use exactly the same set of letters. The number of times a letter appears does not matter, so `aab` and `ba` match.

You get a string `s` of lowercase letters. Count the triplets of indexes `(i, j, k)` with `i <= j < k` for which these two substrings match:

- The first substring runs from index `i` to index `j`, both included.
- The second substring runs from index `j + 1` to index `k`, both included.

The two substrings therefore touch, and the first one ends at index `j`.

Write `count_matching_splits(s)`.

## Examples

The strings and counts of examples 1 and 2 come from the source. The triplets and the other examples are mine.

| # | s | output | matching triplets |
|---|---|---|---|
| 1 | `"abab"` | 1 | `(0, 1, 3)`, which is `ab` and `ab` |
| 2 | `"aaa"` | 4 | `(0, 0, 1)`, `(0, 0, 2)`, `(0, 1, 2)`, `(1, 1, 2)` |
| 3 | `"abba"` | 2 | `(0, 1, 3)`, which is `ab` and `ba`, and `(1, 1, 2)`, which is `b` and `b` |
| 4 | `"aabb"` | 2 | `(0, 0, 1)` and `(2, 2, 3)` |
| 5 | `"abc"` | 0 | none |
| 6 | `"a"` | 0 | One letter cannot be split into two substrings. |

## Constraints

- The string holds only the letters `a` to `z`.
- The source gives no limit on the length. Agree on one with the interviewer first. I plan for up to $10^5$ letters.

## Variants

The source shows no variants. These two are mine.

1. **The longest pair:** Return one triplet `(i, j, k)` that covers the most characters, or `None` when nothing matches. Equal lengths go to the smaller `i`, and then to the smaller `j`. Write `longest_matching_split(s)`. For `"abab"` the answer is `(0, 1, 3)`, and for `"aaa"` it is `(0, 0, 2)`.
2. **Equal numbers of each letter:** Now each letter must also appear the same number of times in both substrings. Write `count_matching_splits_with_counts(s)`. For `"aaa"` the answer is 2, and for `"aabab"` it is 2.

## Follow-ups

The first one comes from the source. The others are mine.

1. How does the limit on the string length change the method that you choose?
2. The alphabet is no longer 26 letters. What changes?
3. The two substrings no longer have to touch. They only must not overlap. How would you count the pairs?
4. How large can the answer be, and which integer type do you need in Java or C++?
5. How would you split the work over several machines?

## Assumptions

- **Counting by position:** Triplets are different when any of their three indexes differ, even if the substrings look the same.
- **Short strings:** A string with fewer than two letters gives 0. This includes the empty string.
- **Bad characters:** Any character outside `a` to `z` raises `ValueError`. This includes uppercase letters, accented letters and spaces.
