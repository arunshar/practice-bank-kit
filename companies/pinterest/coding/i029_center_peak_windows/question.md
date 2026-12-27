# i029: Windows that are monotonic from the center

**Metadata:** kind coding | topic two pointers and sliding window | roles ML intern | level intern | round online assessment on CodeSignal, 70 to 75 minutes | reported Jun and Oct 2026 (dates of the whole assessment) | mentions 1 | difficulty easy

**Source:** a reported Pinterest interview (Oct 2026). Only a one-line summary and one warning about the wording were available. The source gives no signature, no input limits and no examples. The names, the examples and the exact rules below are mine.

## Problem

You receive a list of numbers `values` and a window size `k`. A window of `k` neighboring values starts at the left end and moves one step at a time to the right end.

For each window, decide whether it is "monotonic from the center". The source reports how candidates read that phrase. The middle value is a local extreme, and the values go down as you walk away from it to the left and to the right.

Write `center_peak_windows(values, k)`. It returns a list with one boolean per window, ordered by the start of the window. A result is `True` when both of these rules hold:

- The values strictly rise from the left edge of the window to its middle.
- The values strictly fall from the middle of the window to its right edge.

The source warns that the phrase is easy to misread, so state your reading before you code.

## Examples

All of these examples are mine, because the source shows none.

| `values` | `k` | Result | Reason |
|---|---|---|---|
| `[1, 3, 5, 4, 2, 6, 1]` | 3 | `[False, True, False, False, True]` | Only `3 5 4` and `2 6 1` have a peak in the middle. |
| `[1, 3, 5, 4, 2, 6, 1]` | 5 | `[True, False, False]` | `1 3 5 4 2` rises to 5 and then falls. |
| `[2, 1, 5, 0, 1]` | 5 | `[False]` | 5 is the largest value, but the left side falls first and the right side rises at the end. |
| `[1, 3, 3]` | 3 | `[False]` | A tie is not a strict fall. |
| `[5, 1, 4]` | 3 | `[False]` | The middle is a valley. |
| `[7, 7]` | 1 | `[True, True]` | A single value has no sides to check. |
| `[1, 2]` | 3 | `[]` | No full window fits. |

## Constraints

- The source gives no limits. I use $0 \le n \le 2 \cdot 10^5$ and $1 \le k$, where $n$ is the length of `values`.
- `k` is odd in the base problem, so the middle is a single position.
- The running time should not grow with `k`.
- Use plain Python. The source says that the NumPy rule differs between sittings and between problems.

## Variants

The source describes one task and leaves its wording open. These variants cover the other readings, and their function names are mine.

1. **Valley, either shape, or ties allowed:** Write `center_shape_windows(values, k, shape, strict)`. The shape is `"peak"`, `"valley"` or `"either"`. When `strict` is `False`, equal neighbors are allowed on both sides.
2. **The middle is only the largest value:** Write `center_max_windows(values, k)`. A window passes when its middle value is strictly larger than every other value in the window. The order of the other values does not matter.
3. **Even window sizes:** Write `offset_peak_windows(values, k, center)`. The caller names the offset of the center inside the window, from `0` to `k - 1`, and `k` may be odd or even.
4. **One answer per position:** The source speaks of the value at the current position, so the prompt may want an answer for every index. Write `center_peak_positions(values, k)`. It returns one boolean per value. A window that passes an end of the list is cut at that end, and only the values that exist are checked.

## Follow-ups

The source lists no follow-ups for this task. These are mine.

1. The values arrive one at a time and you may not store the window. Write a class `CenterPeakStream(k)` with `add(value)`. The method returns `None` until `k` values have arrived, and then the answer for the latest window.
2. You receive many window sizes for the same list. Write `count_center_peaks(values, sizes)`, which returns the number of passing windows for each size.
3. One value in the list changes. Which answers can change, and how much work is needed?
4. NumPy is allowed in your sitting. How would you write the base problem without a Python loop over the windows?

## Assumptions

1. **Meaning of the phrase:** The base problem uses a peak in the middle with values that fall on both sides, which is the reading in the source. A valley does not pass. Variant 1 covers valleys.
2. **Ties:** The order is strict, so two equal neighbors make a window fail. Variant 1 with `strict=False` allows them, and a flat window then passes as a peak and as a valley.
3. **Whole side or only the maximum:** The base problem checks every step on both sides. Variant 2 covers the weaker reading.
4. **Even `k`:** An even window has no single middle, so the base function raises `ValueError`. Variant 3 lets the caller choose the center.
5. **Output:** The result is a list of booleans, one per full window. The source does not give the output format. The number of passing windows is the sum of the list.
6. **Zero-length sides:** With `k = 1` each window passes. In variants 3 and 4, a side with no values passes.
7. **Short or empty list:** The base function returns `[]` when `k` is larger than the list. In variant 4 such a `k` is fine, because every window is cut to the list.
8. **Bad input:** A `k` that is not an integer or is below 1, an unknown shape, a center outside `0` to `k - 1`, and a NaN value raise `ValueError`. A boolean `k` is also refused. Infinite values are allowed.
