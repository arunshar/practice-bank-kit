# b069: Longest run of one letter after at most k replacements

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** not shown | **Round:** one 45-minute slot | **Reported month:** not shown | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported ByteDance interview (month not shown). Only a short summary was available. It gives the task in one line and says that the problem matches LeetCode 424 unchanged. The details below follow the standard form of that problem.

## Problem

You get a string `s` of uppercase English letters and an integer `k`.

One replacement picks a position and changes its letter to any other uppercase letter. You may make at most `k` replacements, and using fewer is allowed.

After the replacements, some block of neighbouring positions should hold a single repeated letter. Return the length of the longest such block that you can reach.

Write `longest_run_after_replacements(s: str, k: int) -> int`.

## Examples

The source shows no example. All of these are mine.

| `s` | `k` | answer | reason |
|---|---|---|---|
| `"BAABAC"` | 1 | 4 | Changing the second `B` turns `AABA` into `AAAA`. |
| `"BAABAC"` | 2 | 5 | Changing both `B` letters turns `BAABA` into `AAAAA`. |
| `"AABBB"` | 0 | 3 | No change is allowed, so the longest existing run is `BBB`. |
| `"PQRST"` | 2 | 3 | Any three neighbours need two changes. |
| `"XY"` | 5 | 2 | The answer cannot be longer than the string. |
| `""` | 3 | 0 | The empty string has no block. |

## Constraints

- The source says that the letters are uppercase English letters.
- The source gives no limit on the length of `s` or on `k`.
- Aim for time that is linear in the length of `s`. This goal is mine.

## Variants

The source shows no variant. These six are mine, for practice.

1. **Return the block itself:** `longest_run_window(s, k)` returns `(start, length, letter)`. Here `letter` is the letter that the block becomes. For `"BAABAC"` and `k = 1` the answer is `(1, 4, "A")`. The source line speaks of returning the substring, so be ready for this form.
2. **Fixed target letter:** `longest_run_of_letter(s, letter, k)` allows only runs of the given letter. For `"BAABAC"`, letter `B` and `k = 2`, the answer is 4, because `BAAB` becomes `BBBB`.
3. **Reverse question:** `min_replacements(s, length)` returns the fewest replacements that create a run of `length` letters. For `"BAABAC"` and `length = 5` the answer is 2.
4. **Each position has its own cost:** `longest_run_with_costs(s, costs, budget)` charges `costs[i]` for changing position `i`. The total cost must stay within `budget`. For `"ABAAC"`, costs `[1, 5, 1, 1, 2]` and budget 3, the answer is 4, because `ABAA` can become `BBBB` for a cost of 3. Turning the same block into `AAAA` would cost 5.
5. **Delete instead of replace:** `longest_run_after_deletions(s, k)` removes at most `k` characters, and the two sides of each gap close up. For `"BAABAC"` and `k = 1` the answer is 3.
6. **Streaming input:** `RunStream(k)` receives one character at a time through `push(char)`. Each call returns the best length so far. The object must not store the whole string.

## Follow-ups

The source shows no follow-up. All of these are mine.

1. The common solution never lowers its stored highest count when the window moves. Why is the answer still right?
2. What changes if `s` can hold any Unicode character?
3. How would you answer many queries with different values of `k` on one string?
4. The string does not fit in memory. What do you keep?
5. Why does the shortcut from follow-up 1 not carry over to variant 4?
6. How would you test this function?

## Assumptions

1. **Return value:** The source line says to return the substring, and the standard form returns its length. The base function returns the length, and variant 1 returns the block.
2. **At most k:** Using fewer than `k` replacements is allowed, so a large `k` gives `len(s)`.
3. **Bad k:** A negative `k`, a `bool` or a value that is not an integer raises `ValueError`. The same rule holds for `length` and `budget`.
4. **Characters:** The task promises uppercase letters. The code compares characters for equality only, so it accepts any character and treats `a` and `A` as different.
5. **Empty string:** The base answer is 0. Variant 1 returns `(0, 0, "")`.
6. **Ties in variant 1:** The leftmost longest block wins. Inside that block, `letter` is the one that needs the fewest changes. If letters still tie, the one that appears first in the block wins.
7. **Zero cost:** In variant 4 a cost may be 0, and spending exactly `budget` is allowed. Costs and `budget` are non-negative integers. A negative cost or a list of the wrong length raises `ValueError`.
8. **Absent letter:** In variant 2 the target letter may be missing from `s`. The answer is then `min(k, len(s))`. The target must be one character, or the function raises `ValueError`.
9. **Zero length:** `min_replacements(s, 0)` is 0. A `length` above `len(s)` raises `ValueError`, because no block of that size exists.
10. **Stream input:** `push` accepts exactly one character. Any other input raises `ValueError` and leaves the object unchanged.
