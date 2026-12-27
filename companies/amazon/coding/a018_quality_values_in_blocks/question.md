# a018: Minimum replacement cost so each quality value is one block

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** Software Engineer | **Level:** not given | **Round:** online assessment | **Reported month:** Aug 2026 | **Difficulty:** medium | **Frequency:** low | **Mentions:** 3

**Source:** a reported Amazon interview (Aug 2026). The full question page was available.

## Problem

A row of products has been checked, and `quality[i]` is the integer quality of product `i`. You may edit the row with one kind of operation, as many times as you like. You name two quality values `x` and `y`, and every product that currently has quality `x` gets quality `y`. The operation costs one unit for each product that it changes.

The row is acceptable when each quality value that is still present sits in one unbroken run. The runs do not have to be in sorted order.

Return the smallest total cost that makes the row acceptable. The source calls the function `getMinAmount(int[] quality)`. The bank's name is `get_min_amount(quality)`.

Plan about 20 minutes, which is the practice target that the source suggests.

## Examples

This example comes from the source.

| `quality` | Output | Reason |
|---|---|---|
| `[7, 7, 5, 7, 3, 5, 3]` | 4 | Turning every 5 into 7 costs 2, and turning every 3 into 7 costs 2. |

These examples are mine.

| `quality` | Output | Reason |
|---|---|---|
| `[4, 4, 4]` | 0 | The row is already one run. |
| `[3, 1, 2]` | 0 | Each value is its own run, and the order does not matter. |
| `[1, 2, 2, 2, 1]` | 2 | Turning every 1 into 2 costs 2. Turning every 2 into 1 would cost 3. |
| `[1, 2, 1, 3, 2, 3]` | 4 | Any acceptable row reachable from here costs at least 4. |
| `[-1, 0, -1, 9, 9]` | 1 | Turning 0 into -1 costs 1, and the 9s stay as they are. |

## Constraints

- The length `n` satisfies $1 \le n \le 2 \cdot 10^5$.
- Each value satisfies $-10^9 \le quality[i] \le 10^9$, so negative values are valid.

## Variants

The source shows no variants. A related bank question, a033, charges one unit per operation and ignores how many products change. The two variants below are mine.

1. **Return the edits:** Return a cheapest list of operations as pairs `(x, y)`, in the order in which they are applied. The bank's name is `replacement_plan(quality)`.
2. **Products with different costs:** Changing product `i` costs `weights[i]` each time that it changes. Return the smallest total cost. The bank's name is `get_min_weighted_amount(quality, weights)`.

## Follow-ups

1. **Explain the choice:** In the source example, why does it cost more to keep 5 or 3 than to keep 7? This follow-up comes from the source.
2. **Products arrive one at a time:** After each new product, report the answer for the row so far. This follow-up is mine. The bank's name is `running_min_amounts(quality)`, which returns one answer per prefix.
3. **Values from outside the row:** May `y` be a value that is not in the row, and would that ever lower the cost? This follow-up is mine.

## Assumptions

- **Meaning of `x` and `y`:** They are values and not positions. One operation changes every matching product in the whole row.
- **Choice of `y`:** `y` may be any integer, even one that is not in the row. An operation with `x` equal to `y` changes nothing and costs 0.
- **Repeated changes:** A product that changes twice is paid for twice.
- **Touching runs:** Two different values that sit next to each other are two separate runs, and this is acceptable. `[1, 1, 2, 2]` costs 0.
- **Single products:** A value that occurs once is already one run.
- **Empty row:** The constraints exclude it. The bank returns 0, or an empty list for the functions that return lists.
- **Range checks:** The code does not reject values outside the stated range, because the method works for any integer.
- **Ties in the edits:** `replacement_plan` keeps the value that appears first in the row when several choices cost the same. It lists the edits by the first position of `x`, and it changes each value at most once.
- **Weights:** They are integers of 0 or more, with one weight per product. A negative weight or a length mismatch raises `ValueError`.
- **Input:** The functions do not modify the input list.
