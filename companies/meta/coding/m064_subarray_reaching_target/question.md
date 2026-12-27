# m064: Subarray that sums to a target: existence and longest length

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated (one reply guesses E5) | **Round:** phone screen, first of two problems | **Reported month:** Aug 2026 | **Mentions:** 1 | **Difficulty:** medium (my rating)

**Source:** a reported Meta interview (Aug 2026). The original report is one line. It asks for the longest contiguous subarray with a given sum, and then says that only a found or not found answer is needed. A cleaned-up version of the yes or no form supplies the input format, the limits and one example. A trend table also lists the longest form, but it gives only a title and keywords. The report is from August 2026, and its period tag reads January to March 2026. It is tagged as a pass.

## Problem

You get a list of integers `nums` and an integer `target`. A subarray is a block of one or more neighboring elements. Values can be negative, zero or positive.

**Part 1, existence:** `has_subarray_with_sum(nums, target)` returns `True` when at least one subarray adds up to exactly `target`. It returns `False` otherwise.

**Part 2, longest length:** `longest_subarray_length(nums, target)` returns the number of elements in the longest subarray that adds up to exactly `target`. It returns 0 when there is none.

**Text form of part 1:** `answer_from_text(text)` reads the input as text and returns the string `True` or `False`. The first line holds `n` and `target`. The second line holds the `n` integers.

The function names are mine. The source prints the answer for the text form.

## Examples

This example comes from the source:

| Input text | Output | Reason |
|---|---|---|
| `5 3` then `1 2 -1 4 0` | `True` | The block `1, 2` adds up to 3 |

The examples below are mine:

| `nums` | `target` | Exists | Longest length | Reason |
|---|---|---|---|---|
| `[1, 2, -1, 4, 0]` | 3 | `True` | 3 | `-1, 4, 0` is longer than `1, 2` |
| `[1, -1, 5, -2, 3]` | 3 | `True` | 4 | `1, -1, 5, -2` adds up to 3 |
| `[1, 2, 3]` | 7 | `False` | 0 | No block adds up to 7 |
| `[1, 2, 3]` | 0 | `False` | 0 | An empty block does not count |
| `[2, -2, 5]` | 0 | `True` | 2 | `2, -2` adds up to 0 |

## Constraints

The source gives these limits:

- $1 \le n \le 2 \cdot 10^5$
- $-10^9 \le nums[i] \le 10^9$
- $-10^{14} \le target \le 10^{14}$

## Variants

1. **Longest length:** This is part 2 above. The original wording mentions it, and one reading is that the interviewer wanted the length without the subarray itself.
2. **Return the block (mine):** `longest_subarray_bounds(nums, target)` returns `(start, end)` for the longest block `nums[start:end]`, or `None` when there is none. A tie goes to the smallest `start`.
3. **No negative values (mine):** `longest_length_nonnegative(nums, target)` solves part 2 when every value is zero or more. Use only a constant amount of extra memory.

## Follow-ups

The source shows no follow-up questions. These are mine:

1. The numbers arrive one at a time and the stream does not end. What can you report after each number, and what does it cost?
2. How does the code change if the interviewer wants the shortest block?
3. How does the code change if the interviewer wants the number of blocks?
4. What can go wrong with integer sizes in C++ or Java?
5. What is the worst case of your solution, and can you guarantee a better one?

## Assumptions

- **Output:** The report mixes a yes or no answer with the word "longest". Part 1 returns a Boolean and part 2 returns a length. In the interview, ask which one is wanted.
- **Empty block:** It never counts, even when `target` is 0.
- **Empty list:** The limits exclude it. The list functions still accept it and return `False`, 0 or `None`.
- **No match:** The length is 0 and the bounds are `None`.
- **Ties:** Equal lengths do not affect the length. The bounds use the smallest `start`.
- **Bounds:** `start` is included and `end` is excluded, so the length is `end - start`.
- **Value type:** All values are integers. Decimal values are out of scope because their sums are not exact.
- **Input list:** The functions do not change it.
- **Negative value in variant 3:** The function raises `ValueError`. A negative `target` is legal there and gives 0.
- **Text form:** Any whitespace may separate the numbers. A number is an optional sign followed by the ASCII digits 0 to 9. A bad token, `n` below 1, or a count that differs from `n` raises `ValueError`. The function does not enforce the upper limits.
