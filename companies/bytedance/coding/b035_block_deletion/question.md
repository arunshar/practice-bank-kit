# b035: Delete a block of k elements so that even and odd sums match

**Metadata:** kind: coding | topic: arrays, hashing and prefix sums | roles: untagged | level: untagged | round: phone screen | reported month: Sep 2026 | difficulty: untagged | mentions: 2

**Source:** a reported ByteDance interview (Sep 2026)

## Problem

You receive an integer array `nums` and an integer `k`. You must remove exactly one run of `k` neighboring elements. The elements to the right of the gap then slide left, so the remaining array has fresh indices 0, 1, 2 and so on.

A removal is **balanced** when the elements at even indices of the remaining array add up to the same total as the elements at odd indices.

Return the smallest index in `nums` where a balanced block starts. The report does not say what to return when no such block exists.

The source gives no function signature. The tests of this bank use these names:

- `smallest_balanced_block(nums, k, allow_full_deletion=True)` answers the base problem.
- `smallest_balanced_block_constant_space(nums, k)` answers follow-up 1.
- `balanced_block_starts(nums, k)` returns every valid start, and `count_balanced_blocks(nums, k=1)` returns their number.
- `shortest_balanced_block(nums)` returns `(start, length)` for follow-up 3.
- `BalancedBlockStream(k)` has the methods `append(value)` and `answer()` for follow-up 4.

## Examples

The source gives no examples. All six examples below are mine, and each one was checked by deleting every block directly. They use zero-based indices and return -1 when no block works.

| nums | k | Result | Reason |
|---|---|---|---|
| `[3, 9, 8, 3]` | 2 | 1 | The rest is `[3, 3]`, and both sums are 3. |
| `[2, 7, 1, 3, 6, 4]` | 3 | 1 | The rest is `[2, 6, 4]`. The even sum is 2 + 4 = 6 and the odd sum is 6. |
| `[1, 1, 1, 1, 1]` | 3 | 0 | Starts 0, 1 and 2 are all valid, and 0 is the smallest. |
| `[1, 2, 3, 4]` | 2 | -1 | The three possible rests are `[3, 4]`, `[1, 4]` and `[1, 2]`, and none of them is balanced. |
| `[4, 4, 1]` | 1 | 2 | The valid block touches the right end, and the rest is `[4, 4]`. |
| `[5, 8]` | 2 | 0 | The rest is empty, so both sums are 0. |

## Constraints

- The report confirms no bounds. The source suggests `1 <= k <= n` with zero-based indices for practice, where `n` is the length of `nums`.
- The report gives no limits on `n` or on the values. This entry aims for linear time and accepts negative integers.

## Variants

1. **Single deletion (from the source):** Set `k = 1`. The well-known form of this problem counts the valid positions, while the reported task returns the smallest valid start.

## Follow-ups

The source reports no follow-up. These five are my own practice questions.

1. Can you solve it with O(1) extra space?
2. Can you return every valid start, or only the number of them?
3. Suppose `k` is free. Can you find the shortest balanced block?
4. Suppose the values arrive as a stream and `k` is fixed. Can you report the current answer after each value?
5. Suppose the array is fixed and many values of `k` are queried. What can you reuse?

## Assumptions

- **Indexing:** Indices are zero-based, both in `nums` and in the remaining array.
- **Range of k:** `k` must be an integer with `1 <= k <= n`. Any other value raises `ValueError`. This rule covers zero, negative values, values above `n`, and every `k` for an empty array.
- **Zero-length block:** A block of length 0 is not legal, so `k = 0` raises `ValueError` even when `nums` is already balanced.
- **Full deletion:** `k = n` is allowed. The empty remainder has sums 0 and 0, so the answer is 0. The base function has a flag, and `allow_full_deletion=False` makes it return -1 for `k = n`. The other functions always allow full deletion.
- **No valid block:** The function returns -1.
- **Ties:** The smallest start wins when several blocks work.
- **Touching the ends:** A block may touch either end of the array. The last legal start is `n - k`.
- **Values:** Values are integers and may be negative or zero. Equality is exact.
- **Shortest-block follow-up:** The length is at least 1, full deletion is allowed, and the smallest start wins among equal lengths. An empty array returns `None`.
- **Stream follow-up:** Asking for an answer before `k` values have arrived raises `ValueError`.
