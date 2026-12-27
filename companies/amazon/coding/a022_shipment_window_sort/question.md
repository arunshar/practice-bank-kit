# a022: Largest order after sorting one window

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Roles:** SWE | **Level:** not stated | **Round:** online assessment, about 40 minutes, paired with the AI-assisted repository bug fix | **Reported:** Oct 2026 | **Mentions:** 2 | **Difficulty:** hard

**Source:** a reported Amazon interview (Oct 2026). The full statement, limits and one example were available. The source's own solution was hidden, so the solution in this folder is the bank's work. Candidates found this task harder than the bug fix that came with it.

## Problem

A dispatch queue holds `n` shipments. Their labels are the numbers 1 to `n`, and each label appears once. You get the queue as the list `shipment_order`, together with an integer `window_size`.

You must perform one operation, exactly once. Choose `window_size` neighboring positions and put the labels in those positions into ascending order. All other positions keep their labels. With 1-based positions, the window may start at any `i` from 1 to `n - window_size + 1`.

Return the lexicographically largest list that you can get. To compare two lists, look at the first position where they differ. The list with the larger label there is the larger list.

You may choose a window that is already in ascending order. The list then stays as it is. If all the other windows give a smaller list, the unchanged list is the answer.

The reported function name is `maximizeShipmentOrder(shipmentOrder, windowSize)`. This bank uses `maximize_shipment_order(shipment_order, window_size)`.

## Examples

**Example 1 (from the source):**

```text
shipment_order = [5, 1, 4, 3, 2]
window_size = 3
start 1 -> [1, 4, 5, 3, 2]
start 2 -> [5, 1, 3, 4, 2]
start 3 -> [5, 1, 2, 3, 4]
answer = [5, 1, 3, 4, 2]
```

The source asks you to work this example by hand and to explain why start 2 beats start 1.

**Example 2 (written for this bank):**

```text
shipment_order = [2, 3, 4, 6, 5, 1]
window_size = 5
start 1 -> [2, 3, 4, 5, 6, 1]
start 2 -> [2, 1, 3, 4, 5, 6]
answer = [2, 3, 4, 5, 6, 1]
```

**Example 3 (written for this bank):**

```text
shipment_order = [3, 1, 2]
window_size = 2
answer = [3, 1, 2]
```

The window that starts at position 2 is already in order, so the list does not change.

**Example 4 (written for this bank):**

```text
shipment_order = [2, 3, 1]
window_size = 3
answer = [1, 2, 3]
```

Only one window exists, and the operation is mandatory.

## Constraints

- `1 <= window_size <= n <= 2 * 10^5`
- `shipment_order` is a permutation of 1 to `n`.
- The source tells you to test window size 1 and window size `n`.

These limits come from the source. The source also says that its tests are large enough to reject a solution that sorts every window and compares full lists.

## Variants

The source lists no variants. These three are written for this bank.

1. **Report the window:** `best_window_start(shipment_order, window_size)` returns the 1-based start of a window that gives the largest list. It returns the smallest such start when several windows give the same list.
2. **Smallest list:** `minimize_shipment_order(shipment_order, window_size)` returns the lexicographically smallest list under the same operation. For Example 1 it returns `[1, 4, 5, 3, 2]`.
3. **Repeated labels:** `maximize_order_with_repeats(values, window_size)` accepts any integers, including equal and negative ones. For `[2, 2, 4, 3, 1, 1]` and window size 4 it returns `[2, 2, 3, 4, 1, 1]`.

## Follow-ups

The source lists no follow-ups. These four are written for this bank.

1. **Every window size:** `best_window_starts_for_all_sizes(shipment_order)` returns a list whose entry at index `k - 1` is the answer to variant 1 for window size `k`. Handle all sizes together for `n` up to `2 * 10^5`.
2. **Optional operation:** What changes if you may skip the operation?
3. **Several operations:** What is the best list if you must perform the operation exactly `m` times, with `m >= 1`, and may choose a new window each time?
4. **Cost of the final sort:** Can you avoid a comparison sort, given that the labels are 1 to `n`?

## Assumptions

- **Order inside the window:** Sorting is ascending. The window cannot wrap around the end of the list.
- **Already sorted windows:** Choosing one counts as the one required operation. With window size 1, every window is already sorted, so the answer is the original list.
- **Ties:** Two windows can give the same list. The list answer is then the same, and the functions that report a start return the smallest one.
- **Equal labels:** In variant 3, a window whose neighbors are equal still counts as sorted, because its labels never go down.
- **Input safety:** The functions return a new list and never change the input.
- **Invalid input:** `ValueError` is raised for an empty list, for a window size that is not an integer from 1 to `n`, and for a list that is not a permutation of 1 to `n`. Variant 3 only needs integers. A bool is not accepted as an integer.
- **Function names:** Only the first function name comes from the source, in a different letter style. The rest are the bank's names.
