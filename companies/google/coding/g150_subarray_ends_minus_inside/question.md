# g150: Best subarray score when the two ends count for you and the inside counts against you

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE, level PhD new grad AI/ML in one report, round onsite coding, 45 minutes, frequency low, last asked 15 Nov 2026 (that report is dated Sep 2026), mentions 1, difficulty medium.

**Source:** a reported Google interview (Sep 2026). The source links one related discussion, so the mention count is 1. Question g050 comes from a report with the same candidate profile and posting month. It looks almost the same, but its score is defined in another way, so the two questions have different answers. Read the definition of the score twice before you start.

## Problem

You get an integer array `nums`. Pick two positions `L < R` and look at the part of the array from `L` to `R`, with both ends included.

Its score is `nums[L] + nums[R]` minus everything that lies between the two ends. When `R = L + 1`, nothing lies between them and nothing is subtracted.

- **Part 1:** `max_end_score(nums) -> int` returns the largest score.
- **Part 2:** `best_end_indices(nums) -> list[int]` returns `[L, R]` for a subarray with the largest score.
- **Short input:** When `nums` has fewer than two elements, Part 1 returns `0` and Part 2 returns `[]`.

## Examples

This example comes from the source.

| `nums` | Part 1 | Part 2 | Why |
|---|---|---|---|
| `[3, 1, 2, 5, 4]` | `9` | `[3, 4]` | The subarray `[5, 4]` has no inside elements, and 5 + 4 = 9. |

These examples are mine.

| `nums` | Part 1 | Part 2 | Why |
|---|---|---|---|
| `[4, -3, -2, 1]` | `10` | `[0, 3]` | 4 + 1 - (-3 - 2) = 10, so negative inside elements help. |
| `[-3, -1, -2]` | `-3` | `[1, 2]` | Every score is negative, so 0 would be wrong. |
| `[-1, -5, -1]` | `3` | `[0, 2]` | All values are negative, but -1 - 1 + 5 = 3. |
| `[2, 1, 5]` | `6` | `[0, 2]` | `[0, 2]` and `[1, 2]` both score 6, and the tie goes to the smaller `L`. |
| `[1, 1, 1]` | `2` | `[0, 1]` | `[0, 1]` and `[1, 2]` both score 2, and the tie goes to the first one. |
| `[7]` | `0` | `[]` | No subarray with two elements exists. |

## Constraints

The source gives no limits. This entry assumes that `nums` has up to $2 \cdot 10^5$ elements and that each one is between $-10^9$ and $10^9$.

## Variants

These variants are mine.

1. **Length limit:** The subarray may hold at most `k` elements, with `k >= 2`. The function is `best_end_indices_max_length(nums, k)`.
2. **Values that arrive one at a time:** After each value, report the best score and indices so far without storing the array. The class is `EndScoreStream`, with `add(value)`, `best_score()` and `best_indices()`.

## Follow-ups

The source names the first one, and the others are mine.

1. Report where the best subarray starts and ends, and not only its score. This is Part 2.
2. Which pair do you return when several pairs reach the same score?
3. The array changes one value at a time, and the caller asks for the best score inside a given range `a..b`. The class is `RangeEndScore`, with `update(index, value)` and `query(a, b)`.
4. How large can the score get, and which integer type would you use in C++ or Java?
5. What changes if the inside elements are multiplied by a penalty other than 1?

## Assumptions

- **Indices:** They start at 0, because the example answer `[3, 4]` needs that.
- **Ties:** The source accepts any best subarray and asks you to state your rule. This entry returns the smallest `L`, and then the smallest `R` for that `L`.
- **Short input:** The value 0 for short input is a convention from the source. It does not mean that a subarray with score 0 exists.
- **Length limit:** A value of `k` below 2 raises `ValueError`, because no subarray could be legal.
- **Stream:** `best_score()` returns 0 and `best_indices()` returns `[]` before two values have arrived. This matches the rule for short input.
- **Range queries:** Both ends of `a..b` are included. A range with one element returns 0. An index outside the array, or `a > b`, raises `IndexError`.
