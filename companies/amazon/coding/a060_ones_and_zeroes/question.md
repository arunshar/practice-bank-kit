# a060: Ones and Zeroes

**Kind:** coding | **Topic:** dynamic programming on sequences, knapsack and intervals | **Roles:** SWE | **Level:** not stated | **Round:** phone screen of one hour, where this was the second of two medium problems | **Reported:** Sep 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Amazon interview (Sep 2026). The page gave a short requirement list and preparation notes. It had no examples, limits, variants or follow-up questions. The candidate recognized the problem as LC 474. The first problem of the round was the lowest common ancestor in a binary search tree (a024). The candidate finished both in about 40 minutes, and the interviewer offered hints.

## Problem

You receive a list `strs`. Every string in it is made only of the characters `0` and `1`. You also receive two budgets, `m` and `n`.

Pick any strings from the list. Across everything you pick, you may use at most `m` zeros and at most `n` ones. Return the largest number of strings that you can pick.

The interviewer wants two solutions. Describe a brute force first and then improve it. Give the time and space complexity of both.

```python
def largest_subset_size(strs: list[str], m: int, n: int) -> int: ...
```

## Examples

The source shows no examples. All of these were added for this bank.

| `strs` | `m` | `n` | Result | Reason |
|---|---|---|---|---|
| `["0", "1", "01", "0011", "110"]` | 3 | 3 | 3 | `"0"`, `"1"` and `"01"` use 2 zeros and 2 ones. No four strings fit. |
| `["01", "000", "111"]` | 3 | 3 | 2 | `"000"` and `"111"` use both budgets exactly. |
| `["10", "10", "10"]` | 2 | 2 | 2 | Each copy in the list is a separate string. |
| `["0"]` | 2 | 0 | 1 | One entry can be picked only once. |
| `["111"]` | 5 | 2 | 0 | The only string needs three ones. |
| `[]` | 4 | 4 | 0 | There is nothing to pick. |

## Constraints

- The source gives no limits, so ask for them.
- This bank assumes up to 600 strings of up to 100 characters each, with `m` and `n` up to 100.
- Both budgets are integers of at least 0.

## Variants

The source describes no variants. The two staged versions below come from its request for a brute force and an improvement, and from its preparation notes.

1. **First version:** Write `largest_subset_size_v1(strs, m, n)`, the direct solution for at most 20 strings.
2. **Second version:** Write `largest_subset_size_v2(strs, m, n)`, which avoids the repeated work of the first one. It accepts at most 500 strings.

## Follow-ups

The source lists no follow-up questions. The first one comes from its preparation notes, and the others were added for this bank.

1. Explain why your final version cannot count one string twice.
2. Return the strings themselves and not only their number. Write `largest_subset(strs, m, n)`, which returns their indices.
3. Each string may now be picked any number of times. Write `largest_count_with_reuse(strs, m, n)`.
4. The budgets are in the billions, but the strings are short. What changes?
5. The list has millions of strings, but the budgets stay near 100. What changes?
6. Would it work to pick the shortest strings first?

## Assumptions

- **Limits:** The two budgets are inclusive. Using exactly `m` zeros and exactly `n` ones is allowed.
- **Subset:** Equal strings at different positions are separate items. Each position is used at most once, except in follow-up 3.
- **Order:** The order of the characters inside a string does not matter, and neither does the order of the list.
- **Empty string:** It is a valid string that uses no budget, so every function except `largest_count_with_reuse` can pick it even when both budgets are 0.
- **Empty string with reuse:** The count would have no limit, so `largest_count_with_reuse` raises `ValueError`.
- **Ties:** Several selections can have the largest size. `largest_subset` may return any one of them, with its indices in increasing order.
- **Invalid strings:** Any character other than the ASCII digits `0` and `1` raises `ValueError`. So does an entry that is not a string, or a bare string in place of the list.
- **Invalid budgets:** A negative budget, a boolean or a value that is not an integer raises `ValueError`.
- **Staged versions:** A list longer than the stated limit raises `ValueError`.
- **Input:** No function changes the input list.
