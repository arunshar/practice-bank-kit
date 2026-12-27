# r030: Longest stretch of logs limited by the rarest value's count

**Metadata:** kind coding | topic two pointers and sliding window | roles SWE | level intern | difficulty medium | round online assessment | reported Nov 2025 | mentions 1 (single report)

**Source:** a reported Rippling interview (Nov 2025).

Only a short summary of this problem was available. It gives the task in two sentences and a space and time target. The signature, the examples and the edge rules below are practice assumptions.

## Problem

You receive an array of log values. First, count how often each distinct value occurs in the whole array. Let `g` be the smallest of these counts.

A contiguous subarray qualifies when its most frequent value occurs exactly `g` times inside that subarray. Return the length of the longest qualifying subarray.

The number `g` comes from the whole array. It is not recomputed for each subarray.

Write `longest_consistent_logs(logs) -> int`.

## Examples

The source shows no examples. All of the examples below were written for this bank.

| `logs` | `g` | Answer | One longest subarray |
|---|---|---|---|
| `[1, 2, 1, 3, 1, 2]` | 1 | 3 | `[2, 1, 3]` |
| `[1, 2, 2, 1, 3, 3]` | 2 | 6 | the whole array |
| `[5, 5, 5, 5]` | 4 | 4 | the whole array |
| `[4, 4, 4, 7, 7, 4]` | 2 | 4 | `[4, 4, 7, 7]` |
| `[]` | none | 0 | the empty array |

## Constraints

- The source gives no limits on the length or the values.
- The source asks for $O(n)$ time and $O(d)$ extra space, where $d$ is the number of distinct values.

## Variants

Read the variants and follow-ups after your first attempt, because they hint at the approach.

Variant 1 comes from the source's remark that the problem belongs to a known family, which `solution.md` names. Variants 2 and 3 were written for this bank.

1. **Given limit:** `longest_with_cap(logs, cap) -> int` returns the length of the longest contiguous subarray in which no value occurs more than `cap` times.
2. **Return the stretch:** `consistent_span(logs) -> tuple[int, int]` returns `(start, end)` with `end` exclusive for a longest qualifying subarray.
3. **Count the stretches:** `count_consistent_stretches(logs) -> int` returns the number of non-empty qualifying subarrays. Subarrays at different positions count separately.

## Follow-ups

The source shows no follow-ups for this problem. These were written for this bank.

1. Does the answer change if "exactly `g` times" becomes "at most `g` times"? Prove your answer.
2. How would you return the subarray itself, and which one do you pick on a tie?
3. How would you count all qualifying subarrays?
4. What changes if the logs arrive as a stream that you can read only once?
5. What if the log file is too large to hold in memory?

## Assumptions

- **Return value:** The summary does not state it. The function returns a length.
- **Input type:** `logs` is a list of hashable values, such as integers or strings. Two values are the same when Python's `==` says so.
- **Empty input:** The answer is 0, the span is `(0, 0)` and the count is 0.
- **Meaning of `g`:** It is the smallest count among the values that occur in the array, so it is at least 1 for a non-empty array.
- **Tie between longest subarrays:** `consistent_span` returns the one with the smallest `start`.
- **Limit of the given-limit variant:** `cap` is an integer of at least 0. A `cap` of 0 gives 0. A negative `cap` raises `ValueError`.
