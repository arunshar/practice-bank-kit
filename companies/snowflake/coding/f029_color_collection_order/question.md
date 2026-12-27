# f029: Sort colors through a RecordCollection API

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** Software Engineer | **Level:** not stated | **Round:** onsite coding, 60 minutes | **Reported:** Jun 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Snowflake interview (Jun 2026). The full question page was available. It calls the question a variant of LeetCode 75 (Sort Colors). It showed no example inputs and no function signature.

## Problem

You receive a `RecordCollection` object. It holds n records, and each record has one color. Red is 0, green is 1 and blue is 2.

The class hides its storage. You may use only these two methods, which already work:

- `getColor(i)` returns the color of the record that is now at index i.
- `swap(i, j)` exchanges the records at indices i and j.

Rearrange the collection itself so that all red records come first, then all green records, then all blue records. You cannot index the object like a list, and you cannot assign a color to a position.

```python
def sort_colors(collection, count: int) -> None: ...
```

You must also write your own test cases and run them by hand in front of the interviewer.

## Examples

The source gives no examples. All of these were written for this bank. Each list shows the colors by index.

| Before | After | What it covers |
|---|---|---|
| `[2, 1, 0, 2, 0]` | `[0, 0, 1, 2, 2]` | mixed colors |
| `[]` | `[]` | empty collection |
| `[1, 1, 1]` | `[1, 1, 1]` | one color only |
| `[0, 0, 1, 2]` | `[0, 0, 1, 2]` | already in order |
| `[2, 2, 1, 1, 0]` | `[0, 1, 1, 2, 2]` | reverse order |
| `[1, 2, 1, 1, 0, 1]` | `[0, 1, 1, 1, 1, 2]` | repeated middle color |

## Constraints

- The running time must be $O(n)$, where one `getColor` call or one `swap` call costs $O(1)$.
- The work must happen in place through `swap`. Do not copy the colors into another list.
- The source gives no limit on n. The tests here use up to 20,000 records, and they allow at most $4n + 8$ calls to each method.

## Variants

1. **Letter codes (the source mentions RGB as well as 0, 1, 2):** `getColor` returns `"R"`, `"G"` or `"B"`, and the order is R, G, B.
2. **Any order and any number of colors (added for this bank):** the caller passes a list of distinct colors in the wanted order. Write `sort_in_order(collection, count, order)`. This function also covers variant 1.

## Follow-ups

1. **From the source:** After some swaps you look at the same index again. Explain why the total time is still $O(n)$.
2. **From the source, as a point to clarify:** What do you do when the class has no `len()` or `size()` method?
3. **Added for this bank:** What changes when there are k colors?
4. **Added for this bank:** Does your method keep records of the same color in their original order? What would it cost to do so?
5. **Added for this bank:** Suppose that one swap is far more expensive than one read. How few swaps are enough?

## Assumptions

- **Record count:** The source says to ask how the count is given. Here the caller passes it as `count`, and the function does not call `len()` or `size()`.
- **Count checks:** A count that is negative or is not an integer raises `ValueError`. A count of 0 does nothing. A count below the real size sorts only the first `count` records.
- **Count too large:** The collection raises its own error for a bad index. The function lets that error through.
- **Unknown colors:** `sort_colors` raises `ValueError` when it reads a color other than 0, 1 or 2. Some swaps may already have happened by then, but no record is lost.
- **Equal values:** Colors are compared with `==`, so `True` counts as 1. A text digit such as `"1"` is not a valid color.
- **Unknown colors in `sort_in_order`:** The function raises `ValueError` before it makes any swap.
- **The order list:** It must have no repeated color, or the function raises `ValueError`. It may name colors that do not appear. An empty list is valid only for an empty collection.
- **Ties:** Records of the same color may end in any relative order, because the source asks only for grouping by color.
- **Same index:** `swap(i, i)` is legal and changes nothing.
- **Return value:** Both functions return `None`, because the result is the changed collection.
- **Indices in the sample class:** The `RecordCollection` in this folder raises `IndexError` for a negative index, so a wrong index cannot silently wrap to the end.
