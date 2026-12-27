# c033: Find all elements equal to K in a sorted array

**Metadata:** kind: coding | topic: binary search on index and on answer | roles: SWE | level: not stated | round: GQS phone screen with a quant developer, 60 min, spoken only | reported: Jun 2026 | mentions: 1

**Source:** a reported Citadel interview (Jun 2026). The source describes the discussion in prose. It gives no example data and no exact search signature. This was the first of two problems in the round, and the second one is c034.

## Problem

You have an array sorted in ascending order and a value K. The array may hold K many times, once or never. Report where all the elements equal to K are.

Return the answer as a pair `(left, right)`. The matching elements are exactly those at positions `left, left + 1, ..., right - 1`. When K does not occur, return an empty range.

The reported round is a spoken whiteboard discussion, so no code was written there. The interviewer starts with this plain version. Then he or she restricts the search tool that you may call and asks whether your answer still works. For practice, explain each step aloud first and then write the code.

## Examples

The source shows no examples. All of these are mine.

| Array | K | Result | Matching elements |
|---|---|---|---|
| `[1, 2, 2, 2, 5]` | 2 | `(1, 4)` | `[2, 2, 2]` |
| `[1, 2, 2, 2, 5]` | 5 | `(4, 5)` | `[5]` |
| `[1, 2, 2, 2, 5]` | 3 | `(4, 4)` | `[]` |
| `[1, 2, 2, 2, 5]` | 0 | `(0, 0)` | `[]` |
| `[1, 2, 2, 2, 5]` | 9 | `(5, 5)` | `[]` |
| `[7, 7, 7]` | 7 | `(0, 3)` | `[7, 7, 7]` |
| `[]` | 4 | `(0, 0)` | `[]` |

## Constraints

- The source gives no size limits. Assume an array too large to read in full for each query.
- The source sets $O(\log n)$ as the target time for finding the right end, where $n$ is the array length. Use the same target for the whole answer.
- K may have a huge number of copies, up to the whole array.
- Use $O(1)$ extra space.

## Variants

The first three variants come from the source. The last three are mine, and they make the open part of the discussion concrete.

1. **Baseline:** No tool is restricted. Implement `equal_range(values, key)`.
2. **One search tool, integers:** You may call only `search(v)`. It returns the first position whose element is at least `v`, or the array length when there is none. You cannot read elements. Implement `equal_range_integers(length, search, key, max_value=None)`. The optional `max_value` is the largest integer that the element type can hold.
3. **One search tool, other types:** The elements may be floats, strings or custom comparable objects. Say whether the variant 2 answer still works, and what you would ask the interviewer for. Implement `next_float`, `next_string` and `equal_range_with_next` for the types where some form of it survives. Implement `equal_range_by_order(values, key, comes_before)` for a type that has only an ordering function.
4. **One search call:** You may call `search` a single time, but you may also read elements by position. Implement `equal_range_one_search(values, search, key)`. Its extra work should stay small when K has few copies.
5. **A more general tool:** Suppose that you may design the single search tool yourself. Define its contract so that it can find both ends for any ordered type. Implement it as `count_leading(length, holds)`.
6. **Settle the limit:** The elements are fractions, `search(v)` accepts only values, and you cannot read elements. Decide whether any finite number of calls is enough, and justify the decision. Decide first, and then code `same_answers_pair(key, probes)`. Its contract is at the end of the assumptions.

## Follow-ups

The first three come from the source. The others are mine.

1. Does the element type have a well-defined next value, or must the tool offer both kinds of boundary search?
2. What exactly does each search return with duplicates, with a missing value and with an empty array?
3. Is the interviewer asking for an implementation, or for an argument about what the tool can express?
4. What goes wrong when K is the largest value of a fixed-width integer type?
5. What if the interviewer lets you pass a sub-range of positions to `search`, but still no element reads?
6. How would you find the range in a file on disk, or in an array that keeps receiving inserts?

The source also asks which ordered structure supports insert, erase and traversal for a moving window. That follow-up belongs to the second problem of the round, so it is in c034.

## Assumptions

- **Return value:** The range is half-open, so `right - left` is the number of copies. The source says only "the interval".
- **Missing K:** Both ends equal the position where K could be inserted while keeping the order. The result is never `(-1, -1)`.
- **Equality:** Two elements are equal when neither comes before the other. This matters for custom objects that compare on one field.
- **Sorted input:** The caller guarantees ascending order. The code does not check it, because a check reads every element.
- **What "one primitive" means:** The source allows one kind of search, and its integer answer calls it twice. A stricter reading allows one call in total, and variant 4 covers that reading.
- **Search signature:** The source does not show one, so `search(v)` as defined in variant 2 is my choice.
- **Bad search results:** A returned position below 0 or above the length raises `ValueError`. So does a right end below the left end.
- **Integer variant:** A key that is not an `int`, or is a `bool`, raises `ValueError`. So does a key above `max_value`. When the key equals `max_value`, the right end is the array length.
- **Floats:** NaN has no place in the order, so a NaN key raises `ValueError`. `-0.0` and `0.0` are equal. Positive infinity has no next float, so `next_float` returns `None` for it.
- **Strings:** The order is Python's order, which compares code points one at a time. Strings have no length limit.
- **Negative length:** Any function that receives a negative `length` raises `ValueError`.
- **Contracts for variant 3:** In `equal_range_with_next(length, search, key, next_value)`, the call `next_value(v)` returns the smallest value above `v`, or `None` when there is none. In `equal_range_by_order`, `comes_before(a, b)` is true only when `a` is strictly earlier than `b`.
- **Contract for variant 5:** `holds(i)` is a yes/no question about position `i`. It is true for some leading positions and false for all later ones. The function returns how many positions are true.
- **Contract for variant 6:** `same_answers_pair(key, probes)` returns two sorted arrays of equal length. Every `search(v)` with `v` in `probes` gives the same result on both, but the range of `key` differs. This contract reveals the answer to variant 6.
