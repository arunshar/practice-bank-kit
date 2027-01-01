# b069: Longest run of one letter after at most k replacements

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** not shown (the one linked report is about a full-time role) | **Round:** onsite coding, 45 minutes | **Reported month:** Jul 2026 | **Mentions:** 1 | **Frequency:** single report | **Difficulty:** medium

**Source:** a reported ByteDance interview (Jul 2026). This entry uses the full page. The page says that the problem was LeetCode 424 without any change. It lists the stage as onsite coding, while the title of its one linked report calls the round a phone screen.

**Shape of the round:** The 45 minutes opened with a resume drill. The interviewer then asked how a large language model could be applied to the existing system of the team. The coding part followed, and the candidate finished it quickly.

## Problem

You get a string `s` of uppercase English letters and an integer `k`.

Choose one block of neighboring positions. Inside that block, you may replace at most `k` letters, and each replacement can be any uppercase letter. Using fewer than `k` replacements is allowed.

After the replacements, every position in the block must hold the same letter. Return the length of the longest block for which this is possible.

Write `longest_run_after_replacements(s: str, k: int) -> int`. The page gives no function name, so this name is mine.

## Examples

The source gives the first two examples without a reason, so the reasons are mine. The other examples are mine.

| `s` | `k` | answer | from | reason |
|---|---|---|---|---|
| `"ABAB"` | 2 | 4 | source | Changing both `B` letters turns the whole string into `AAAA`. |
| `"AABABBA"` | 1 | 4 | source | Changing the first `B` turns `AABA` into `AAAA`. Every block of five letters needs at least two changes. |
| `"BAABAC"` | 1 | 4 | mine | Changing the second `B` turns `AABA` into `AAAA`. |
| `"BAABAC"` | 2 | 5 | mine | Changing both `B` letters turns `BAABA` into `AAAAA`. |
| `"AABBB"` | 0 | 3 | mine | No change is allowed, so the longest existing run is `BBB`. |
| `"PQRST"` | 2 | 3 | mine | Any three neighbors need two changes. |
| `"XY"` | 5 | 2 | mine | The answer cannot be longer than the string. |
| `""` | 3 | 0 | mine | The empty string has no block. |

## Constraints

- The source says that the letters are uppercase English letters.
- The source says that `k` is an integer. It does not say that `k` is never negative.
- The source gives no limit on the length of `s` or on `k`.
- Aim for time that is linear in the length of `s`. This goal is mine.
- The source asks you to test four inputs: `k = 0`, a string of identical letters, a string of alternating letters, and a `k` larger than the string.

## Variants

The source shows no variant. These six are mine, for practice.

1. **Return the block itself:** `longest_run_window(s, k)` returns `(start, length, letter)`. Here `letter` is the letter that the block becomes. For `"BAABAC"` and `k = 1` the answer is `(1, 4, "A")`. The source asks only for the length.
2. **Fixed target letter:** `longest_run_of_letter(s, letter, k)` allows only runs of the given letter. For `"BAABAC"`, letter `B` and `k = 2`, the answer is 4, because `BAAB` becomes `BBBB`.
3. **Reverse question:** `min_replacements(s, length)` returns the fewest replacements that create a run of `length` letters. For `"BAABAC"` and `length = 5` the answer is 2.
4. **Each position has its own cost:** `longest_run_with_costs(s, costs, budget)` charges `costs[i]` for changing position `i`. The total cost must stay within `budget`. For `"ABAAC"`, costs `[1, 5, 1, 1, 2]` and budget 3, the answer is 4, because `ABAA` can become `BBBB` for a cost of 3. Turning the same block into `AAAA` would cost 5.
5. **Delete instead of replace:** `longest_run_after_deletions(s, k)` removes at most `k` characters, and the two sides of each gap close up. For `"BAABAC"` and `k = 1` the answer is 3.
6. **Streaming input:** `RunStream(k)` receives one character at a time through `push(char)`. Each call returns the best length so far. The object must not store the whole string.

## Follow-ups

The source reports no follow-up to the coding task. Its preparation notes ask you to explain numbers 1 and 7. Number 8 is the spoken question that was reported from the start of the round. The others are mine.

1. The common solution never lowers its stored highest count when the window moves. Why is the answer still right?
2. What changes if `s` can hold any Unicode character?
3. How would you answer many queries with different values of `k` on one string?
4. The string does not fit in memory. What do you keep?
5. Why does the shortcut from follow-up 1 not carry over to variant 4?
6. How would you test this function?
7. State the exact condition under which one block can become a single letter with at most `k` replacements, and say why it is exact.
8. The interviewer opened the round with this spoken question: how could a large language model be applied to the existing system of the team?

## Assumptions

1. **Return value:** The source asks for the largest possible length, so the base function returns a number. Variant 1 returns the block as well, for practice.
2. **At most k:** Using fewer than `k` replacements is allowed, so a large `k` gives `len(s)`.
3. **Bad k:** A negative `k`, a `bool` or a value that is not an integer raises `ValueError`. The same rule holds for `length` and `budget`.
4. **Characters:** The source promises uppercase letters. The code compares characters for equality only, so it accepts any character and treats `a` and `A` as different.
5. **Empty string:** The base answer is 0. Variant 1 returns `(0, 0, "")`.
6. **Ties in variant 1:** The leftmost longest block wins. Inside that block, `letter` is the one that needs the fewest changes. If letters still tie, the one that appears first in the block wins.
7. **Zero cost:** In variant 4 a cost may be 0, and spending exactly `budget` is allowed. Costs and `budget` are non-negative integers. A negative cost or a list of the wrong length raises `ValueError`.
8. **Absent letter:** In variant 2 the target letter may be missing from `s`. The answer is then `min(k, len(s))`. The target must be one character, or the function raises `ValueError`.
9. **Zero length:** `min_replacements(s, 0)` is 0. A `length` above `len(s)` raises `ValueError`, because no block of that size exists.
10. **Stream input:** `push` accepts exactly one character. Any other input raises `ValueError` and leaves the object unchanged.
