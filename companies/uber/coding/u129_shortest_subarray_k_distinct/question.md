# u129: Shortest subarray with at least k different values

**Metadata:** kind: coding | topic: two pointers and sliding window | roles: SWE | level: not given | round: online assessment, 90 minutes | reported month: Apr 2026 (last asked 2026-04-01) | mentions: 2 | difficulty: medium | listed frequency: low

**Source:** a reported Uber interview (Apr 2026). The full question page was available, with the function signature, limits and three worked examples. Parts of the answer start from the ByteDance bank (b022), which asks for the longest substring with at most `K` different characters.

## Problem

You receive an array `arr` of positive integers and an integer `k`. A subarray is a block of neighboring elements, and it holds at least one element.

Call a subarray good when it holds `k` or more different values. Repeats of a value count once.

Find a good subarray with as few elements as possible and return its length. Return `-1` when nothing in the array is good.

```python
def shortest_good_subarray(arr: list[int], k: int) -> int: ...
```

## Examples

The first three examples come from the source. The last three are mine.

| # | `arr` | `k` | Result | Reason | Origin |
|---|---|---|---|---|---|
| 1 | `[1, 2, 2, 3, 1, 4]` | 3 | 3 | `[2, 3, 1]` is good. `[1, 4]` is shorter, but it has only two different values. | source |
| 2 | `[2, 2, 1, 1, 3]` | 3 | 4 | `[2, 1, 1, 3]` is good, and no block of three elements has three different values. | source |
| 3 | `[1, 1, 1]` | 2 | -1 | The whole array holds one value. | source |
| 4 | `[7, 7]` | 1 | 1 | Any single element is good. | bank |
| 5 | `[1, 2, 3]` | 3 | 3 | Only the whole array is good. | bank |
| 6 | `[1, 2, 1, 1, 3, 2]` | 3 | 3 | `[1, 3, 2]` at the end beats the longer block `[2, 1, 1, 3]`. | bank |

## Constraints

These limits come from the source.

- `1 <= len(arr) <= 100000`
- `1 <= arr[i] <= 1000000`
- `1 <= k <= len(arr)`

## Variants

The source's preparation notes name the counting problem with exactly `k` values as a drill. I added the other variants for practice.

1. **Report the block (bank):** Return the first and last index of a shortest good subarray, both 0-based and inclusive. Return the leftmost one when several tie, and `None` when there is none. Write `shortest_good_bounds(arr, k)`. Example 1 gives `(2, 4)`.
2. **Count the good subarrays (bank):** Return how many subarrays hold at least `k` different values. Subarrays at different positions count separately. Write `count_good_subarrays(arr, k)`. Example 1 gives 8.
3. **Count with exactly k (source drill):** Return how many subarrays hold exactly `k` different values. Write `count_exactly_k(arr, k)`. Example 1 gives 5.
4. **Streaming input (bank):** Values arrive one at a time, and the whole stream does not fit in memory. The memory that you use may depend on `k`, but it may not grow with the stream. Write a class `ShortestGoodStream(k)` whose method `push(value)` returns the smallest good length seen so far, or `-1`.

## Follow-ups

The source lists no follow-up. I added these for practice.

1. Can a shortest good subarray hold more than `k` different values?
2. Suppose a good subarray of length `L` exists and `L < n`. Must a good subarray of length `L + 1` exist? Which slower method does this allow?
3. The values are at most 1,000,000. How can you use that limit?
4. Why is it harder to count the subarrays with exactly `k` different values than those with at least `k`?
5. How would you split a very long array across machines?

## Assumptions

- **No good subarray:** The source sets the result to `-1`. Variant 1 returns `None`, and the two counts return 0.
- **Large `k`:** The source promises `k <= len(arr)`. A larger `k` is accepted, and it gives the "no good subarray" result.
- **Small `k`:** A `k` below 1 raises `ValueError`, and so does a `k` that is not an integer. A boolean does not count as an integer.
- **Empty array:** The source rules it out. This bank returns the "no good subarray" result.
- **Ties:** The length does not depend on ties. Only variant 1 names a block, and it returns the leftmost one.
- **Values:** The code compares values for equality only, so it does not check that they are positive or at most 1,000,000.
- **Input safety:** No function changes `arr`.
