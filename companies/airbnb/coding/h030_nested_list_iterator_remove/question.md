# h030: Nested list iterator with remove

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** phone screen, length not shown | **Reported:** Jul 2026 | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** single report

**Source:** a reported Airbnb interview (Jul 2026). The full question page was available. It names no exception types, no size limits, no variants and no follow-ups.

## Problem

You receive `data`, a list whose elements are lists of integers. Some inner lists, called rows here, may be empty. Write a Python class `NestedListIterator(data)` that visits the rows from first to last, and the integers inside each row from left to right. It passes over empty rows.

The class has three methods:

- `hasNext()` returns `True` when at least one more integer is waiting, and `False` otherwise. Calling it many times in a row does not use up any integer.
- `next()` returns the next integer. It raises an exception when no integer is left.
- `remove()` deletes the integer that `next()` returned most recently. The deletion must change the caller's own `data`, and a private copy does not count. Each successful `next()` allows at most one `remove()`.

`remove()` raises an exception in two cases. The first case is a call before any `next()`. The second case is a second call for the same returned integer.

A removal must not disturb the visit. If an integer follows the removed one in the same row, the next call to `next()` returns it.

## Examples

Examples 1 and 2 use data from the source. The source gives only the starting data for Example 1, so I worked out its visiting order. Examples 3 to 5 are mine.

```text
1. A full visit
   data = [[], [1, 2, 3], [4, 5], [], [], [6], [7, 8], [], [9], [10], []]
   next() returns 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, and then hasNext() -> False

2. A removal in the middle of a row
   data = [[], [1, 2, 3], [4, 5]]
   next() -> 1
   next() -> 2
   remove()      data is now [[], [1, 3], [4, 5]]
   next() -> 3

3. hasNext() between next() and remove()
   data = [[1], [], [2]]
   next() -> 1
   hasNext() -> True
   remove()      data is now [[], [], [2]]
   next() -> 2

4. Equal values
   data = [[5, 5, 7]]
   next() -> 5
   next() -> 5
   remove()      data is now [[5, 7]], and the second 5 is the one that is gone
   next() -> 7

5. Errors
   data = [[1]]
   remove()      raises, because next() has not been called
   next() -> 1
   remove()      data is now [[]]
   remove()      raises, because this 1 is already removed
   next()        raises, because nothing is left
```

## Constraints

The source states no limits. I chose these:

- `data` has up to $10^5$ rows and up to $10^6$ integers in total.
- There can be a very long run of empty rows.
- In the base problem, the extra memory must not grow with the size of `data`.

## Variants

The source shows none. This one is mine.

1. **Any depth:** Write `DeepNestedIterator(data)` with the same three methods and the same rules. Now an element of a list is either an integer or another list, to any depth. For example, `[1, [2, [], [3]], 4]` gives 1, 2, 3, 4. The nesting may be tens of thousands of levels deep.

## Follow-ups

The source lists none. These are mine. The last one covers the test cases that the source tells candidates to prepare.

1. What does one `remove()` cost, and what is the total cost when the caller removes every integer? How would you make that total linear?
2. Two iterators walk over the same `data`, and one of them removes an integer. What can go wrong, and how would you detect it?
3. How do you make the class work in a normal Python `for` loop, and is it safe to call `remove()` inside that loop?
4. How would the design change if the rows came from a file or a service and did not fit in memory?
5. No test harness is given. Which tests do you write first?

## Assumptions

- **Exception types:** The source names none. `next()` raises `StopIteration` when nothing is left, and an invalid `remove()` raises `RuntimeError`.
- **After a failed `next()`:** A failed `next()` changes nothing. If the last returned integer is still in place, one `remove()` is still allowed.
- **`hasNext()` before `remove()`:** Calls to `hasNext()` never cancel the right to remove, and they never change which integer is removed.
- **Emptied rows:** A row that loses its last integer stays in `data` as an empty list.
- **Equal values:** `remove()` deletes the exact position that `next()` returned, even when equal values stand elsewhere in the row.
- **Empty input:** `[]` and `[[], []]` are valid. `hasNext()` returns `False` at once.
- **Input check:** `data` and every row must be lists, and every element must be an integer. A tuple, a boolean, a float or any other type raises `ValueError` in the constructor. The variant applies the same check at every depth.
- **Other changes to `data`:** While an iterator is in use, only that iterator changes `data`. The behavior after any other change is not defined.
- **One row object used twice:** The same list object may appear at two places in `data`. It is visited at both places. A removal at the first place also shows at the second place, because there is only one list.
- **Lists that contain themselves:** The variant raises `ValueError` when a list contains itself, directly or through other lists.
- **Threads:** Only one thread uses the iterator.
