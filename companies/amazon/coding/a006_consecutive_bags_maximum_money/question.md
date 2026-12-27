# a006: Maximum money from k consecutive bag positions

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE, MLE | **Level:** not stated | **Round:** online assessment, 40 minutes | **Reported:** Sep 2026, Oct 2026 | **Mentions:** 5 | **Difficulty:** medium (one listing says hard)

**Source:** a reported Amazon interview (Sep 2026, Oct 2026). The full question page was read for the main problem. Only a short, cut-off summary was available for the compressed array variant.

## Problem

There is one bag at every integer position of a number line that has no end. Most bags are empty.

You are given an integer `k` and a list `segments`. Each entry `[start, end, money]` says that every bag from position `start` to position `end`, with both ends included, holds `money`. A bag that no segment covers holds 0. No two segments share a position.

You pick `k` bags that sit next to each other and keep all of their money. Find the largest total you can get, and return that total modulo `10^9 + 7`.

The reported function name is `calculateMaximumConsecutiveSum(k, segment)`. This bank uses `calculate_maximum_consecutive_sum(k, segments)`.

Also write `max_window_total(k, segments)`, which returns the same largest total without the modulus.

## Examples

**Example 1 (from the source):**

```text
k = 5
segments = [[1, 4, 2], [6, 6, 5], [7, 7, 7], [9, 10, 1]]
position: 1 2 3 4 5 6 7 8 9 10
money:    2 2 2 2 0 5 7 0 1 1
answer = 16
```

Positions 3 to 7 hold 2 + 2 + 0 + 5 + 7 = 16.

**Example 2 (written for this bank):**

```text
k = 3
segments = [[1, 2, 10], [3, 5, 1]]
answer = 21
```

Positions 1 to 3 hold 10 + 10 + 1 = 21.

**Example 3 (written for this bank):**

```text
k = 1001
segments = [[1, 1001, 1000000], [5000, 6000, 999000]]
answer = 999993
```

The largest total is 1001000000, and its remainder modulo `10^9 + 7` is 999993.

## Constraints

- `1 <= n <= 2 * 10^5`, where `n` is the number of segments.
- `1 <= k <= 10^9`
- `1 <= start <= end <= 10^9`
- `1 <= money <= 10^6`

These limits come from the source.

## Variants

1. **Compressed array (from the source, short summary only):** An array is stored as runs. The run `[1, 3, 4]` means that indices 1 to 3 hold the value 4, and an index outside every run holds 0. Return the largest sum over any window of length `k`. The hidden tests enforce a memory limit, so storing one value per index fails, and so does storing one running sum per index. The summary states no modulus, so use `max_window_total`.
2. **Overlapping segments (the source only advises you to ask about it):** The prompt may not promise that segments are disjoint. Suppose that a bag covered by several segments holds the sum of their amounts. Write `max_window_total_with_overlaps(k, segments)`, which returns the exact largest total.

## Follow-ups

1. **From the source:** The coordinates are very large and most positions are empty. How do you keep time and memory under control?
2. **Added for this bank:** How would you also return the leftmost best window?
3. **Added for this bank:** Many queries arrive with different values of `k` over the same segments. What can you reuse?
4. **Added for this bank:** What changes if an amount can be negative?

## Assumptions

- **Row of bags:** The row has no end in either direction, as in the Sep 2026 wording. A window may therefore cover empty positions before the first segment or after the last one.
- **Array length:** The compressed array summary does not give a length `L`. This bank treats indices outside the runs as 0. A bounded array gives the same answer when `k <= L`, because values are not negative.
- **First index:** The compressed example starts at index 1, and so does this bank. If the real prompt counts from 0, shift every run by 1 first.
- **Overlap:** The base problem promises disjoint segments. If two segments share even one position, the base functions raise `ValueError`.
- **Touching segments:** `[1, 4, x]` and `[5, 6, y]` touch and are valid. `[1, 4, x]` and `[4, 6, y]` share position 4, so they overlap.
- **Single positions:** A segment with `start == end` covers exactly one bag. A segment with `start > end` raises `ValueError`.
- **Order:** Segments may arrive in any order, and the input list is not changed.
- **Ties:** Only the total is returned, so equal windows need no tie rule. Follow-up 2 picks the smallest starting position.
- **Modulus:** The modulus applies to the largest true total. The answer is not the largest remainder.
- **No segments:** The source promises at least one segment. This bank returns 0 for an empty list.
- **Zero money:** The source promises `money >= 1`. This bank accepts 0 as an empty run and raises `ValueError` for a negative amount.
- **Other invalid input:** `k < 1`, `start < 1`, a segment without exactly three values, or a value that is not an integer raises `ValueError`. The upper limits are not enforced.
