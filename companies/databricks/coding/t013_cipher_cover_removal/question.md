# t013: Cipher cover interval editing

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding | **Reported month:** Aug 2026 | **Mentions:** 2 | **Difficulty:** medium | **Frequency:** Low

**Source:** a reported Databricks interview (Aug 2026). The full statement of the base task, its examples and three follow-ups were available. The cipher book form and its merging follow-up were available only as a two-sentence summary.

## Problem

You get a sorted list of integer intervals. Each interval is a pair `(start, end)`, and both ends belong to it. No integer lies in two intervals.

Write all the covered integers in one row, from smallest to largest. You also get a 0-based `index` into that row. Remove the integer at that index, and return the list of intervals that covers the remaining integers.

```python
def delete_from_intervals(intervals: list[tuple[int, int]], index: int) -> list[tuple[int, int]]: ...
```

- When the removed integer is the first one of its interval, the start goes up by 1.
- When it is the last one, the end goes down by 1.
- When it lies strictly inside, the interval becomes two intervals.
- When the interval holds only that integer, the interval disappears.

## Examples

These examples come from the source.

| `intervals` | `index` | Result | Removed |
|---|---|---|---|
| `[(4, 7), (10, 11), (13, 15)]` | 2 | `[(4, 5), (7, 7), (10, 11), (13, 15)]` | 6 |
| `[(4, 7), (10, 11), (13, 15)]` | 0 | `[(5, 7), (10, 11), (13, 15)]` | 4 |
| `[(4, 7), (10, 11), (13, 15)]` | 3 | `[(4, 6), (10, 11), (13, 15)]` | 7 |
| `[(4, 7), (10, 10), (13, 15)]` | 4 | `[(4, 7), (13, 15)]` | 10 |
| `[]` | 0 | `[]` | nothing |
| `[(5, 5)]` | 0 | `[]` | 5 |
| `[(1, 5), (10, 12)]` | 0 | `[(2, 5), (10, 12)]` | 1 |
| `[(1, 5), (10, 12)]` | 7 | `[(1, 5), (10, 11)]` | 12 |
| `[(1, 1000000000)]` | 500000001 | `[(1, 500000001), (500000003, 1000000000)]` | 500000002 |
| `[(1, 1), (2, 2), (3, 3)]` | 1 | `[(1, 1), (3, 3)]` | 2 |

For the first list, the row is `4, 5, 6, 7, 10, 11, 13, 14, 15`. Index 2 is the integer 6.

## Constraints

- There are 1 to $10^4$ intervals. One source example also uses an empty list.
- Interval values go up to $10^9$, so one interval can cover a billion integers.
- The intervals are sorted and do not overlap.
- The index is valid.

## Variants

1. **Cipher book:** The source summary describes the intervals as a *cover*, which is a list of pieces that point into a source string called the cipher book. The text is what you get when you read the pieces in list order. The index counts characters of that text, and you delete one of them. The summary does not say whether the pieces are sorted. This bank lets them come in any order and repeat. Write `read_cover(book, cover) -> str` and `delete_from_cover(cover, index) -> list`.
2. **Simplified cover:** This is the follow-up in the source summary. Return the cover with every mergeable pair of intervals merged. Write `simplify_cover(cover) -> list`.

The source gives no examples for these two variants. These are mine.

| Call | Result |
|---|---|
| `read_cover("the quick brown fox", [(16, 18), (4, 6), (0, 0)])` | `"foxquit"` |
| `delete_from_cover([(1, 3), (9, 9), (4, 6)], 3)` | `[(1, 3), (4, 6)]` |
| `simplify_cover([(1, 3), (4, 6)])` | `[(1, 6)]` |
| `simplify_cover([(4, 6), (1, 3)])` | `[(4, 6), (1, 3)]` |

## Follow-ups

The first three come from the source. The last two are mine.

1. **Many deletions:** The list of intervals is huge and deletions arrive all the time. How do you make each one fast?
2. **Insertions too:** Support adding an integer as well as deleting one. A new integer can join two neighbors, so adding 5 between an interval that ends at 4 and one that starts at 6 leaves one interval. This bank uses a class `DynamicIntervalSet(intervals)` with these methods:
   - `delete_at_index(index)` returns the removed integer.
   - `insert_value(value)` returns `True` when the value is new.
   - `get_intervals()`, `value_at(index)`, `contains(value)` and `covered_count()` read the current state.
3. **At most K additions:** After a deletion, you may add up to `k` integers. Choose them so that the number of intervals is as small as possible. Return that number and the added integers from `minimize_intervals_with_k_additions(intervals, k)`.
4. How would you delete a whole range of indices in one call?
5. All the indices to delete are known in advance, and each one refers to the original row. What changes?

The source gives this sequence for follow-up 2.

| Step | Intervals after the step |
|---|---|
| Start | `[(4, 7), (10, 11), (13, 15)]` |
| Delete index 2 | `[(4, 5), (7, 7), (10, 11), (13, 15)]` |
| Insert 6 | `[(4, 7), (10, 11), (13, 15)]` |
| Insert 9 | `[(4, 7), (9, 11), (13, 15)]` |
| Insert 8 | `[(4, 11), (13, 15)]` |

The source gives this example for follow-up 3. For `[(1, 3), (5, 7), (9, 11), (15, 20)]` and `k = 2`, the answer is 2 intervals, and the added integers are `[4, 8]`.

## Assumptions

1. **Touching intervals:** The source says that intervals do not touch, but one of its tests uses `(1, 1), (2, 2), (3, 3)`. Touching input is therefore accepted. Deletion never merges intervals, so touching ones stay separate.
2. **Single values:** An interval with equal ends covers one integer. A piece with `start > end` raises `ValueError`.
3. **Empty list:** Index 0 on an empty list returns an empty list, as in the source test. The class returns `None` in the same case and changes nothing.
4. **Bad index:** A negative index, an index past the last integer, a `bool` or a non-integer raises `ValueError`. An empty list accepts only index 0.
5. **Bad intervals:** Unsorted or overlapping input raises `ValueError` in the base task, the class and the K additions task. An item that is not a pair of integers raises `ValueError` everywhere.
6. **Negative integers:** Interval values may be negative in the base task, because the source states no lower limit. In `read_cover`, a piece must lie inside the book.
7. **New list:** Every function returns a new list and leaves its input alone.
8. **Mergeable rule:** Two pieces merge when they are neighbors in the list and the second starts exactly 1 after the first ends. `(1, 3), (4, 6)` merges. `(4, 6), (1, 3)` does not, because the text would change. `(1, 3), (3, 5)` does not, because position 3 appears twice in the text.
9. **Inserting a covered value:** The call returns `False` and changes nothing, even when the value is the start or the end of an interval.
10. **Joining on insert:** Only the neighbors of the new value join it. Inserting 3 into `(1, 1), (2, 2)` gives `(1, 1), (2, 3)`.
11. **K additions, touching:** Intervals that already touch count as one, because no integer is missing between them.
12. **K additions, ties:** Among gaps of equal size, the leftmost is filled first. The added integers are listed in ascending order, and integers that do not help are not added. A negative `k` raises `ValueError`.
