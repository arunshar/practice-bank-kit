# u128: Most items a budget can buy from a starting stall

**Metadata:** kind: coding | topic: binary search on index and on answer | roles: SWE | level: not given | round: online assessment, 90 minutes | reported month: Feb 2026 (last asked 2026-02-11) | mentions: 2 | difficulty: easy | listed frequency: low

**Source:** a reported Uber interview (Feb 2026). The full question page was available, with rules and two worked examples. It gave no function name, so the names below are mine.

## Problem

A street has `n` stalls in a row, numbered from 1 to `n`. Stall `i` sells one item at the price `prices[i - 1]`. The prices never go down as you walk from stall 1 to stall `n`, but neighbors may charge the same.

You receive `q` queries in two lists of equal length, `pos` and `amount`. For query `i`, you start at stall `pos[i]` with a budget of `amount[i]`, and you can visit every stall from there to stall `n`. For each of these stalls, you either buy its single item or walk past. The total that you spend must not exceed the budget.

Return a list with `q` numbers. Number `i` is the largest count of items that query `i` can buy. Each query starts fresh, so the purchases of one query do not affect another.

Implement `max_items(prices, pos, amount)`.

## Examples

The first two examples come from the source, which writes each query as a pair of start and budget. The last two are mine.

**Example 1 (source):** `prices = [3, 4, 5, 5, 7]`, `pos = [2, 1, 5]`, `amount = [10, 24, 5]`. The answer is `[2, 5, 0]`.

- Starting at stall 2, the items at 4 and 5 cost 9.
- Starting at stall 1, all five items cost exactly 24, and the budget is 24.
- Starting at stall 5, the only item costs 7, which is more than 5.

**Example 2 (source):** `prices = [1, 2, 2, 3, 6]`, `pos = [3, 2, 4]`, `amount = [4, 7, 10]`. The answer is `[1, 3, 2]`.

- Starting at stall 3, one item costs 2, and two items cost at least 5.
- Starting at stall 2, the items at 2, 2 and 3 cost exactly 7.
- Starting at stall 4, both items cost 9.

**Example 3 (mine):** `prices = [5]`, `pos = [1, 1, 1]`, `amount = [0, 4, 5]`. The answer is `[0, 0, 1]`.

**Example 4 (mine):** `prices = [0, 0, 2, 2]`, `pos = [1, 2, 4]`, `amount = [0, 2, 1]`. The answer is `[2, 2, 0]`, because free items count even when the budget is 0.

## Constraints

These limits come from the source. It gives no upper limits.

- `n >= 1`, and `prices` is non-decreasing.
- `pos` and `amount` have the same length.
- `1 <= pos[i] <= n`, so positions count from 1.
- `amount[i] >= 0`.
- The sum of the prices can pass the 32-bit range.

For practice, take `n` and `q` up to 200,000. That choice is mine.

## Variants

The source lists no variant. I added these two for practice.

1. **No walking past:** The prices may come in any order. You must buy at every stall in turn, and you stop at the first stall whose item you cannot afford. Return how many items each query buys. Write `items_without_skipping(prices, pos, amount)`. For example, `prices = [6, 1, 1]` with a start at stall 1 and a budget of 3 gives 0.
2. **Prices in any order:** You may walk past stalls again, but the prices no longer rise along the street. Return the largest count for each query. Write `max_items_any_order(prices, pos, amount)`. For example, `prices = [6, 1, 1]` with a start at stall 1 and a budget of 3 gives 2.

## Follow-ups

The source's notes raise the first two questions. I added the other four.

1. The budget can match the cost of a set of items exactly. Which part of your code decides that case?
2. Which integer types do you need in C++ or Java?
3. A customer asks for the smallest budget that buys `m` items from stall `p`. How do you answer?
4. Every stall now has unlimited stock. What changes?
5. Prices change between queries, but they stay in non-decreasing order. How do you keep the queries fast?
6. Some items carry a discount that is larger than their price, so a price can be negative. Does your method still work?

## Assumptions

- **Exact budget:** Spending exactly the whole budget is allowed. The source states this rule.
- **Free items:** The source does not say whether a price can be 0. This bank allows 0 and counts free items.
- **Negative prices:** A negative price raises `ValueError`. Follow-up 6 discusses them without code.
- **Order of the prices:** `max_items` raises `ValueError` when a price is lower than the one before it. Both variants accept any order.
- **Empty inputs:** An empty `prices` raises `ValueError`, because the source promises at least one stall. With no queries, the answer is `[]`.
- **Bad queries:** Lists of different lengths, a position outside 1 to `n` and a negative budget raise `ValueError`.
- **Value types:** Every price, position and budget is an integer. Any other type raises `ValueError`, and so does a boolean.
- **Input safety:** No function changes its inputs.
