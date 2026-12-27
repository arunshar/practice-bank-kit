# a114: Smallest box id string with a remove and increment operation

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not given | **Round:** online assessment, 40 minutes | **Reported month:** Mar 2026 | **Mentions:** 1 | **Difficulty:** hard

**Source:** a reported Amazon interview (Mar 2026). It is a single report, last asked on 22 Mar 2026. The same assessment has a second part that uses an AI assistant, so the report advises a tight time budget for this first part. A full page was available. Each section below says which content comes from it and which is mine.

## Problem

A warehouse label is a string of decimal digits called `boxIds`. You may change it with one kind of operation, as many times as you like, including zero times:

1. Pick any digit `d` in the string and remove it.
2. Insert the digit `min(d + 1, 9)` at any position of the remaining string, including either end.

So a moved digit grows by one, and a moved 9 stays a 9. The length of the string never changes.

Return the lexicographically smallest string that you can reach.

Write `smallest_box_ids(box_ids: str) -> str`.

## Examples

Example 1 comes from the source. The other inputs marked "source" are practice inputs that the source lists without answers, so those answers are mine. The source says "all 9s", and `"99999"` is my instance of it. The tests check every answer in this table against an exhaustive search.

| # | boxIds | Answer | Fewest operations | Input from |
|---|---|---|---|---|
| 1 | `"26547"` | `"24677"` | 2 | source, with its answer |
| 2 | `"99999"` | `"99999"` | 0 | source |
| 3 | `"98765"` | `"57899"` | 4 | source |
| 4 | `"00000"` | `"00000"` | 0 | source |
| 5 | `"333"` | `"333"` | 0 | source |
| 6 | `"909"` | `"099"` | 1 | source |
| 7 | `"34892"` | `"24599"` | 4 | mine |
| 8 | `"0482"` | `"0259"` | 2 | mine |
| 9 | `"10"` | `"02"` | 1 | mine |
| 10 | `"98"` | `"89"` | 1 | mine |
| 11 | `"1129"` | `"1129"` | 0 | mine |

For example 1, one way is to remove the 5 and insert a 6 after the 4, which gives `"26467"`. Then remove the first 6 and insert a 7 at the end, which gives `"24677"`.

## Constraints

From the source:

- The string has 1 to 200,000 characters.
- Every character is a digit from `0` to `9`, and leading zeros are allowed.
- An operation can be applied zero or more times.

My additions:

- The code also accepts the empty string.
- Only the ten ASCII digits count as digits.

## Variants

The source states no variant of the problem. This one is mine, and it grows out of the source's advice to check small cases with up to 3 operations.

1. **Limited operations:** You may use at most `max_moves` operations. Write `smallest_within(box_ids: str, max_moves: int) -> str`. This variant is for short ids of at most 16 digits.

## Follow-ups

From the source, as things to do in the round:

1. Restate the operation exactly, and explain what stays true after any sequence of operations, before you code.
2. For `"26547"`, list everything reachable with up to 3 operations, and check your method against the best of them.
3. Say when your method gives the best answer, and name the trade-off that each operation makes.

Mine. The first two have code:

4. Return the smallest number of operations that reaches the answer. Write `fewest_operations(box_ids: str) -> int`.
5. The digits arrive one at a time at the right end, and a caller can ask for the answer at any moment. Write a class `BoxIdStream` with `append(digit)` and `smallest()`.
6. Would it ever help to move the same digit twice?
7. What changes if the symbols come from a larger ordered alphabet?

## Assumptions

1. **Number of operations:** It has no limit in the main problem, and zero operations are allowed.
2. **Insert position:** The new digit may go anywhere, including the place that the old digit left.
3. **Moved 9:** Moving a 9 is legal and produces a 9. It counts as one operation.
4. **Equal digits:** Two equal digits are interchangeable in the output, because only the final string matters.
5. **Leading zeros:** The ids are strings, so leading zeros stay in the output.
6. **Empty string:** The source starts at length 1. My code returns `""` for `""`, with zero operations.
7. **Bad input:** A value that is not a string, or a string with any character outside the ten ASCII digits, raises `ValueError`. This includes digits from other scripts.
8. **Length limit:** The main functions do not reject a string longer than 200,000 digits.
9. **Stream input:** `append` takes a string of exactly one ASCII digit and raises `ValueError` otherwise. A rejected call leaves the stream unchanged.
10. **Limited operations:** `max_moves` is a whole number of at least 0, and it may exceed the length. A negative value, a non-integer, a boolean or an id longer than 16 digits raises `ValueError`.
