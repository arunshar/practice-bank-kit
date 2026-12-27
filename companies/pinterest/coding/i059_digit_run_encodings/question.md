# i059: List every run-length encoding of a digit string

**Metadata:** kind coding | topic backtracking and recursion | roles SWE | level not tagged | round phone screen, 60 minutes | reported month Nov 2025 (last asked 2025-11-18) | mentions 1 (single report) | difficulty medium

**Source:** a reported Pinterest interview (Nov 2025). The page gave a short statement, one decoding example and one split example. It gave no expected output lists, no limits and no follow-ups.

## Problem

An encoded string is a sequence of pairs. Each pair is a count followed by a digit, and it stands for that many copies of the digit. The pairs are read from left to right. For example, `"2345"` means two `3`s and then four `5`s, so it decodes to `"335555"`.

Your task goes the other way. You receive a decoded string of digits. Return every encoded string that decodes to it. A stretch of equal digits may be written as one pair or divided among several pairs.

Write:

- `decode(encoded)`, which returns the decoded string and raises `ValueError` for an invalid encoded string.
- `all_encodings(text)`, which returns every encoded string of `text` in ascending string order.

In the base problem a count is one digit from `1` to `9`.

## Examples

From the source:

| Fact | Meaning |
|---|---|
| `"2345"` decodes to `"335555"` | The forward direction. |
| Four `5`s may be written `"45"`, or `"15"` followed by `"35"` | One stretch may be divided. |

Added for this bank (the source suggests working out `"333"` and `"335555"` by hand but gives no lists):

| Call | Result |
|---|---|
| `all_encodings("333")` | `["131313", "1323", "2313", "33"]` |
| `all_encodings("5555")` | `["15151515", "151525", "152515", "1535", "251515", "2525", "3515", "45"]` |
| `all_encodings("335555")` | 16 strings, from `"131315151515"` to `"2345"` |
| `all_encodings("12")` | `["1112"]` |
| `all_encodings("7")` | `["17"]` |
| `all_encodings("")` | `[""]` |
| `decode("1535")` | `"5555"` |
| `decode("05")` | `ValueError` |
| `decode("234")` | `ValueError` |

## Constraints

The source states no size limits. The number of results grows quickly with the length of a stretch of equal digits, so ask for limits. This bank uses these choices:

- `text` and `encoded` contain only the ten ASCII digits.
- Calls that return every result are meant for short inputs, about 20 digits.

## Variants

1. **Encoded input (from the source summary):** The input is already encoded, such as `"2345"`. Return every encoded string with the same decoded content, including the input itself. Write `equivalent_encodings(encoded)`. The summary also mentions shapes like "2 of 345555". That phrase is unclear, and this bank does not model it.
2. **One result at a time (added):** Produce the same strings in the same order without holding them all. Write `iter_encodings(text)`. It must work for inputs thousands of digits long.
3. **Only the count (added):** Return how many encodings exist. Write `count_encodings(text)`.
4. **Result by position (added):** Return the encoding at 0-based position `index` of the ordered list. Write `encoding_at(text, index)`.
5. **Fewest pairs (added):** Return an encoding with as few pairs as possible. Among ties, return the first in string order. Write `shortest_encoding(text)`.
6. **Neighbors must differ (added):** Two neighboring pairs may not use the same digit. Write `encodings_without_splits(text)`, which returns a list.
7. **Counts of any length (added):** A count may be any positive integer. Return each encoding as a list of `(count, digit)` tuples, ordered by these lists. Write `pair_encodings(text)`.

## Follow-ups

The source lists none. All of these are additions for this bank.

1. How many results does a stretch of length k have?
2. The input has thousands of digits. What breaks, and what can you still answer?
3. Do you need a set to remove duplicates?
4. Why are the results of variant 7 returned as tuples and not as strings?

## Assumptions

1. A count is one digit from 1 to 9 in the base problem. The source leaves the width open. With longer counts, a plain string such as `"1115"` can be read in more than one way.
2. Neighboring pairs may use the same digit. The source's split example requires this.
3. A count of 0 is invalid.
4. A stretch longer than 9 must use at least two pairs.
5. Results are ordered as strings, from smallest to largest. The source states no order.
6. The empty string has exactly one encoding, the empty string. `decode("")` returns `""`.
7. A character outside `0` to `9` raises `ValueError`, including digits from other scripts. An odd-length encoded string also raises `ValueError`.
8. Each result appears once.
9. `encoding_at` raises `ValueError` for a negative index or an index past the last result.
