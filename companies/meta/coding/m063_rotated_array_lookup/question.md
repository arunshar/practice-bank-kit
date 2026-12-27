# m063: Find a value in a rotated sorted array

**Metadata:** kind coding | topic binary search on index and on answer | difficulty medium (bank rating, and the candidate called it simple) | roles SWE | level E6 | round phone screen | reported Sep 2026 | mentions 1

**Source:** a reported Meta interview (Sep 2026). Only a one-line summary and a title in a trend table were available. The candidate had to write a search by hand and compared it with LeetCode 33. No source shows the exact statement, examples, constraints, variants or follow-ups. The statement below is my wording of that well-known problem.

**Round context:** The report describes about 25 minutes of behavioral and project talk, then two short coding tasks, then about 10 minutes of talk at the end. The other task was a string calculator (see m009). The candidate wrote in Python. According to the candidate, the interviewer said that finishing both tasks was not strictly required.

## Problem

A list of distinct integers was sorted in increasing order. Someone then moved a block of values from the front of the list to the back and kept the order inside each part. The block may be empty, so the list may still be fully sorted. You do not know how many values moved.

Write `search_rotated(nums, target)`. It returns the index of `target` in the list as you received it, or `-1` when the value is absent. Write the search yourself, without a library search helper.

## Examples

The source gives no examples. All of these are mine.

| `nums` | `target` | Result | Reason |
|---|---|---|---|
| `[15, 18, 2, 3, 6, 12]` | 3 | 3 | The value sits after the drop from 18 to 2. |
| `[15, 18, 2, 3, 6, 12]` | 18 | 1 | The value sits before the drop. |
| `[15, 18, 2, 3, 6, 12]` | 7 | -1 | The value is absent. |
| `[1, 4, 9]` | 9 | 2 | No values moved. |
| `[3, 1]` | 1 | 1 | This is the smallest list with a drop. |
| `[5]` | 5 | 0 | The list has one value. |
| `[]` | 5 | -1 | An empty list holds nothing. |

## Constraints

- The source states no limits. I use $0 \le n \le 10^5$, and values may be negative.
- The target running time is $O(\log n)$ with $O(1)$ extra memory. LeetCode 33 also asks for logarithmic time.
- The base problem has no repeated values.

## Variants

The source shows no variants. These are mine, and the first one matters most, because the report does not confirm that the list was rotated.

1. **No rotation:** Write `search_sorted(nums, target)` for a list in nondecreasing order that may repeat values. It returns the smallest index that holds `target`, or `-1`.
2. **Where the order restarts:** Write `find_rotation(nums)`, which returns the index of the smallest value in a rotated list of distinct values.
3. **Repeated values:** Write `contains_rotated(nums, target)`, which returns whether `target` occurs in a rotated list that may repeat values.

| Call | Result |
|---|---|
| `search_sorted([2, 4, 4, 4, 7], 4)` | 1 |
| `search_sorted([2, 4, 4, 4, 7], 5)` | -1 |
| `find_rotation([15, 18, 2, 3, 6, 12])` | 2 |
| `find_rotation([1, 4, 9])` | 0 |
| `contains_rotated([1, 1, 1, 0, 1], 0)` | `True` |
| `contains_rotated([1, 1, 1, 0, 1], 2)` | `False` |

## Follow-ups

The source shows no follow-ups. These are mine.

1. Many lookups arrive for the same list. What can you compute once? As a coding form, write `search_from_start(nums, start, target)`, where `start` is the index of the smallest value. It has the same result as `search_rotated`.
2. How do you know that your loop ends and never skips the target?
3. What changes in C++ or Java?
4. What is the worst case when values repeat, and can it be better?

## Assumptions

- **Task:** The report says only that the search was written by hand and was like LeetCode 33. I take the rotated version as the base problem and keep the plain version as variant 1.
- **Rotation:** The number of moved values can be zero. The function does not receive it.
- **Distinct values:** The caller promises them for `search_rotated`, `find_rotation` and `search_from_start`. The functions do not check the promise, because the check alone would read the whole list. The result is not specified when the promise is broken.
- **Ties:** `search_sorted` returns the smallest matching index. `contains_rotated` returns only a Boolean, so it needs no tie rule.
- **Absent value:** The result is `-1`. A caller must test for it, because `-1` is also a valid Python index.
- **Empty list:** The searches return `-1` or `False`. `find_rotation` raises `ValueError`, because there is no smallest value.
- **`start` argument:** It must satisfy `0 <= start < len(nums)`, and it must be `0` for an empty list. Anything else raises `ValueError`. A value in range that is not the true start is a broken promise, and the result is not specified.
- **Input:** No function changes or copies its input.
