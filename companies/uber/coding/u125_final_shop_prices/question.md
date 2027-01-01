# u125: Final prices with a discount from the next lower or equal price

**Metadata:** kind: coding | topic: stacks, queues and monotonic structures | roles: SWE | level: untagged | round: online assessment, 90 minutes | reported month: Apr 2026 (last asked 1 Apr 2026), with related reports from Jan and Feb 2026 | mentions: 2 | difficulty: medium | listed frequency: low

**Source:** a reported Uber interview (Apr 2026). The source calls it an extension of the public problem LC 1475.

## Problem

A shop has a row of items, and `prices[i]` is the price of item `i`. Each item can get one discount.

- Look at the items after item `i`, from left to right. Find the first one whose price is lower than or equal to `prices[i]`. Call its index `j`.
- If such an item exists, item `i` sells for `prices[i] - prices[j]`.
- If no such item exists, item `i` sells at full price, which is `prices[i]`.

The discount uses the original price of item `j`, not its final price.

Return two things: the total of all final prices, and the indices of the items that sell at full price. The indices start at 0, appear in ascending order and are separated by single spaces.

```python
def sale_report(prices: list[int]) -> tuple[int, str]: ...
```

## Examples

The first two examples come from the source. The source lists the final prices and the indices of the second one, and I added them up to get the total. The other examples are mine.

| `prices` | Final prices | Total | Full-price indices |
|---|---|---|---|
| `[8,4,6,2,3]` | `[4,2,4,2,3]` | 15 | `"3 4"` |
| `[10,1,1,6]` | `[9,0,1,6]` | 16 | `"2 3"` |
| `[5]` | `[5]` | 5 | `"0"` |
| `[1,2,3]` | `[1,2,3]` | 6 | `"0 1 2"` |
| `[7,7,7]` | `[0,0,7]` | 7 | `"2"` |
| `[9,10,4,8]` | `[5,6,4,8]` | 23 | `"2 3"` |

In the second example, item 1 gets its discount from item 2, which has the same price.

## Constraints

These limits come from the source.

- `1 <= len(prices) <= 500`
- `1 <= prices[i] <= 1000`

## Variants

1. **Per-item answer (from the source):** The public problem returns the list of final prices. Write `final_prices(prices)`. For `[8,4,6,2,3]` it returns `[4,2,4,2,3]`.

## Follow-ups

The source shows no follow-up from an interviewer. These are mine.

1. The items arrive one at a time. Give the total after each new item, as if the row ended there. Write `totals_after_each_item(prices)`. For `[8,4,6,2,3]` it returns `[8, 8, 14, 12, 15]`.
2. The row is a circle, so the search goes on from item 0 after the last item. It stops before it comes back to item `i`. Write `final_prices_in_a_circle(prices)`. For `[8,4,6,2,3]` it returns `[4,2,4,2,1]`.
3. What changes if only a strictly lower price gives a discount?
4. The row has `10^6` items. Is your method still fast enough?

## Assumptions

- **Equal prices:** A later item with the same price gives a discount. The source states this rule.
- **First match:** The discount comes from the first match, even when a later item is cheaper still.
- **Last item:** Nothing comes after the last item, so it sells at full price. The list of indices is therefore never empty.
- **Return type:** The source describes two outputs and does not give a function header. I return the total as an integer and the indices as one string.
- **Bad input:** An empty list, a price below 1, a boolean or a non-integer price raises `ValueError`.
- **Upper limits:** The code does not enforce the upper limits.
