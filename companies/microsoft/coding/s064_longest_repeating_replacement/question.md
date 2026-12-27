# s064: Longest uniform substring after at most k letter replacements

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** Software Engineer | **Level:** not shown | **Round:** onsite round 1 | **Reported month:** Sep 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Microsoft interview (Sep 2026). The source gives the full standard problem with two examples and limits. It also says that the interviewer asked a variant, and it does not say what changed. The hints and test cases were not available. The answer is reused from the bytedance bank (b069) and extended.

## Problem

You get a string `s` of uppercase English letters and an integer `k`.

One replacement picks a position and changes its letter to any other uppercase letter. You may make at most `k` replacements, and using fewer is allowed.

After the replacements, some block of neighbouring positions should hold a single repeated letter. Return the length of the longest such block that you can reach.

Write `longest_run_after_replacements(s: str, k: int) -> int`.

The candidate wrote two solutions in the round, first a simple one and then the best one. Write the simple one as `longest_run_simple(s: str, k: int) -> int`. It returns the same answers and may be slow.

## Examples

These two examples come from the source. The reasons are mine.

| `s` | `k` | answer | reason |
|---|---|---|---|
| `"ABAB"` | 2 | 4 | Changing both `A` letters gives `BBBB`. |
| `"AABABBA"` | 1 | 4 | Changing the first `B` gives `AAAABBA`. Changing the third `A` gives `AABBBBA`. |

These examples are mine.

| `s` | `k` | answer | reason |
|---|---|---|---|
| `"BAABAC"` | 1 | 4 | Changing the second `B` turns `AABA` into `AAAA`. |
| `"BAABAC"` | 2 | 5 | Changing both `B` letters turns `BAABA` into `AAAAA`. |
| `"AABBB"` | 0 | 3 | No change is allowed, so the longest existing run is `BBB`. |
| `"PQRST"` | 2 | 3 | Any three neighbours need two changes. |
| `"XY"` | 5 | 2 | The answer cannot be longer than the string. |
| `""` | 3 | 0 | The empty string has no block. |

## Constraints

- `1 <= len(s) <= 10^5`
- `s` holds only the letters `A` to `Z`.
- `0 <= k <= len(s)`

All three limits come from the source.

## Variants

The source says that a variant was asked, and it gives no details. These six are my guesses at useful variants, for practice.

1. **Return the block itself:** `longest_run_block(s, k)` returns `(start, length, letter)`. Here `letter` is the letter that the block becomes. For `"BAABAC"` and `k = 1` the answer is `(1, 4, "A")`. An interviewer can ask for the substring in place of its length.
2. **Fixed target letter:** `longest_run_of_letter(s, letter, k)` allows only runs of the given letter. For `"BAABAC"`, letter `B` and `k = 2`, the answer is 4, because `BAAB` becomes `BBBB`.
3. **Reverse question:** `min_replacements(s, length)` returns the fewest replacements that create a run of `length` letters. For `"BAABAC"` and `length = 5` the answer is 2.
4. **Each position has its own cost:** `longest_run_with_costs(s, costs, budget)` charges `costs[i]` for changing position `i`. The total cost must stay within `budget`. For `"ABAAC"`, costs `[1, 5, 1, 1, 2]` and budget 3, the answer is 4, because `ABAA` can become `BBBB` for a cost of 3. Turning the same block into `AAAA` would cost 5.
5. **Delete instead of replace:** `longest_run_after_deletions(s, k)` removes at most `k` characters, and the two sides of each gap close up. For `"BAABAC"` and `k = 1` the answer is 3.
6. **Streaming input:** `RunStream(k)` receives one character at a time through `push(char)`. Each call returns the best length so far. The object must not store the whole string.

## Follow-ups

The first follow-up comes from the report. The others are mine.

1. Explain and implement a brute-force solution, and then improve it to the optimal one.
2. How do you prove that your fast solution is right?
3. What changes if `s` can hold any Unicode character?
4. How would you answer many queries with different values of `k` on one string?
5. The string does not fit in memory. What do you keep?
6. Which part of your fast solution stops working in variant 4, and why?
7. How would you test this function?

## Assumptions

1. **Unknown variant:** The base function solves the standard problem that the source prints. It returns the length, and variant 1 returns the block.
2. **At most k:** Using fewer than `k` replacements is allowed, so a large `k` gives `len(s)`. The code also accepts `k` above `len(s)`, which the source rules out.
3. **Bad k:** A negative `k`, a `bool` or a value that is not an integer raises `ValueError`. The same rule holds for `length` and `budget`.
4. **Characters:** The source promises uppercase letters. The code compares characters for equality only, so it accepts any character and treats `a` and `A` as different.
5. **Empty string:** The source rules it out, and the code still accepts it. The base answer is 0. Variant 1 returns `(0, 0, "")`.
6. **Ties in variant 1:** The leftmost longest block wins. Inside that block, `letter` is the one that needs the fewest changes. If letters still tie, the one that appears first in the block wins.
7. **Zero cost:** In variant 4 a cost may be 0, and spending exactly `budget` is allowed. Costs and `budget` are non-negative integers. A negative cost or a list of the wrong length raises `ValueError`.
8. **Absent letter:** In variant 2 the target letter may be missing from `s`. The answer is then `min(k, len(s))`. The target must be one character, or the function raises `ValueError`.
9. **Zero length:** `min_replacements(s, 0)` is 0. A `length` above `len(s)` raises `ValueError`, because no block of that size exists.
10. **Stream input:** `push` accepts exactly one character. Any other input raises `ValueError` and leaves the object unchanged.
