# m082: Position of the first value above k in sorted data

**Metadata:** kind coding | topic binary search on index and on answer | difficulty easy | roles not stated | level not stated | round not stated | reported month not stated | mentions 1

**Source:** a reported Meta interview (month not stated). Only a title was available. The title says that the array is sorted and that the value must be strictly greater than k. The statement, examples, limits, variants and follow-ups below are mine, and they follow the standard form of this problem.

## Problem

You receive a list of numbers `values` in ascending order, and it may contain repeated values. You also receive a number `k`, which may or may not appear in the list. Return the smallest index `i` where `values[i] > k`. A value equal to `k` does not count. Return `None` when no value is greater than `k`.

Write `first_index_above(values, k)`.

## Examples

All of these examples are mine.

| `values` | `k` | Result | Reason |
|---|---|---|---|
| `[1, 3, 5, 7]` | 4 | 2 | The value 5 is the first one above 4. |
| `[1, 3, 5, 7]` | 3 | 2 | The value 3 is equal to `k`, so it does not count. |
| `[2, 4, 4, 4, 9]` | 4 | 4 | Every copy of 4 is skipped. |
| `[2, 4, 4, 4, 9]` | 3 | 1 | The first copy of 4 has the smallest index. |
| `[2, 4, 6]` | 1 | 0 | The first value is already above `k`. |
| `[2, 4, 6]` | 6 | `None` | The largest value only equals `k`. |
| `[5, 5, 5]` | 5 | `None` | No value is above 5. |
| `[]` | 0 | `None` | There are no values. |

## Constraints

- The title gives no limits. I use up to $10^6$ values as a working size.
- The list is sorted in ascending order, and values may be negative.
- Aim for $O(\log n)$ reads of the list and $O(1)$ extra memory. This target comes from the standard form of the problem.

## Variants

The title names no variants. All five are mine.

1. **At or above k:** Write `first_index_at_least(values, k)`, which returns the smallest index where `values[i] >= k`, or `None`. For `[2, 4, 4, 4, 9]` and `k = 4` the result is 1.
2. **Last value not above k:** Write `last_index_at_most(values, k)`, which returns the largest index where `values[i] <= k`, or `None`. For `[2, 4, 4, 4, 9]` and `k = 4` the result is 3.
3. **Count the copies of k:** Write `count_equal(values, k)`, which returns how many times `k` appears. For `[2, 4, 4, 4, 9]` and `k = 4` the result is 3.
4. **Descending order:** Write `first_index_below_descending(values, k)`. The list is sorted from largest to smallest, and the result is the smallest index where `values[i] < k`, or `None`. For `[9, 4, 4, 2]` and `k = 4` the result is 3.
5. **Unknown length:** Write `first_index_above_reader(read, k)`. You cannot ask for the length. `read(i)` returns the value at index `i`, or `None` when `i` is past the end. Return the same result as the base problem.

## Follow-ups

The title names no follow-ups. All of these are mine.

1. Why not find any copy of `k` and then step right until the value changes?
2. Can the midpoint calculation fail in C++ or Java?
3. What would you do if the list were not sorted?
4. How would you answer many queries on the same list?
5. Which library function does this in Python and in C++?
6. What changes when the sorted data sits on disk and does not fit in memory?

## Assumptions

- **Tie rule:** A value equal to `k` never counts in the base problem. The title says this.
- **Repeated values:** The smallest valid index is the answer.
- **No match:** The function returns `None`, because the title gives no rule. A result of -1 would be a valid Python index and could hide a bug in the caller.
- **Empty list:** The index functions return `None`, and `count_equal` returns 0.
- **Indices:** All indices are 0-based.
- **Sorted input:** The caller guarantees the order. The function does not check it, because a full check reads every value.
- **Not a number:** A `k` that is a floating-point NaN raises `ValueError`, because NaN has no place in an order. The list must not contain NaN, and the function does not check for it.
- **Infinite k:** Positive and negative infinity are valid values of `k`.
- **Reader contract:** `read` accepts any index from 0 up. The data either ends or has a value above `k` at some index. Otherwise there is no answer to find, and the function does not stop.
