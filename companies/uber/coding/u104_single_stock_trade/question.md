# u104: Best profit from one stock purchase and sale

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, used as a warm-up | **Reported:** Mar 2026 (last asked 2026-03-06) | **Mentions:** 2 (the page links two related reports, and its frequency label is low) | **Difficulty:** easy

**Source:** a reported Uber interview (Mar 2026). The answer is reused from the apple bank (p049) and extended with what this page asks.

## Problem

You receive a list `prices`, where `prices[d]` is the price of one share on day `d`. You may buy one share on one day and sell it on a later day. You may also choose not to trade at all.

Write `max_profit(prices)`. It returns the largest profit you can make. It returns 0 when no trade makes money.

The source expects a long discussion after the first answer. Be ready to solve the task in more than one way and to compare the ways.

## Examples

The first two rows come from the source. The other rows are mine.

| `prices` | Result | Reason |
|---|---|---|
| [10, 1, 5, 6, 7, 1] | 6 | Buy at 1 on day 1 and sell at 7 on day 4. |
| [10, 8, 7, 5, 2] | 0 | The price falls every day. |
| [3, 8, 1, 4] | 5 | Buy at 3 and sell at 8. The lowest price, 1, comes too late. |
| [9, 2, 5] | 3 | The highest price, 9, comes before the lowest one. |
| [4, 4, 4] | 0 | Equal prices give no gain. |
| [5] | 0 | There is no later day. |

## Constraints

- `1 <= len(prices) <= 100`
- `0 <= prices[d] <= 100`, and every price is an integer.
- You must sell on a strictly later day than you buy.

These limits come from the source. The code does not enforce the upper limits. For practice, also aim for 100,000 days.

## Variants

The first variant turns a hint of the source into a task. The others are mine.

- **Variant 1, only the changes:** You do not see the prices. You receive `changes`, where `changes[d]` is the price on day `d + 1` minus the price on day `d`. Write `max_profit_from_changes(changes)`, which returns the same profit. For `[-9, 4, 1, 1, -6]` it returns 6.
- **Variant 2, which days:** `best_trade_days(prices)` returns `(buy_day, sell_day)` for a best trade, or `None` when no trade makes money.
- **Variant 3, forced trade:** `max_profit_must_trade(prices)` must make exactly one trade, so the result can be negative. For `[10, 8, 7, 5, 2]` it returns -1.
- **Variant 4, live prices:** `ProfitTracker` receives one price at a time through `add(price)`. Each call returns the best one-trade profit over all prices so far.
- **Variant 5, prices in pieces:** `max_profit_chunked(chunks)` receives the history as consecutive lists. The buy day and the sell day may be in different pieces. The work on each piece must not depend on any other piece until a final merge.
- **Variant 6, any number of trades:** `max_profit_unlimited(prices)` may trade as often as it likes, but it holds at most one share at a time. For `[7, 1, 5, 3, 6, 4]` it returns 7.
- **Variant 7, at most k trades:** `max_profit_k_trades(prices, k)` limits the number of buy and sell pairs to `k`. For `[3, 2, 6, 5, 0, 3]` and `k = 2` it returns 7.

## Follow-ups

The first one comes from the source. The others are mine.

1. Give several ways to solve the base task, and compare their time and memory.
2. Why is the highest price minus the lowest price a wrong answer?
3. How do you prove that your answer is correct, and can any method read fewer prices?
4. How do you report the days as well as the profit, and what happens on a tie?
5. Prices now arrive live and never stop. What do you store?
6. The history is split over many machines. How do you combine the partial results?
7. What changes with any number of trades, or with at most k trades?
8. What changes when each trade costs a fixed fee?
9. How do you represent real prices such as 12.35?

## Assumptions

- **No good trade:** The result is 0, because not trading is allowed. Variant 3 removes that choice.
- **Short input:** A single day gives 0, or `None` in variant 2. The source's limits rule out an empty list, and the code treats it like a single day. Variant 3 raises `ValueError` for fewer than two days, because no trade exists.
- **Same day:** Buying and selling on the same day is not a trade in the base problem or in variants 1 to 5.
- **Zero gain:** A trade that gains exactly 0 does not count as making money, so variant 2 returns `None`.
- **Changes:** In variant 1, `n` days give `n - 1` changes. An empty list means a single day, and the result is 0. A change may be negative. A change that is not an integer raises `ValueError`. The function cannot tell whether a hidden price was below 0, so it does not check that.
- **Ties:** Variant 2 returns the trade with the earliest sell day. If several buy days remain, it returns the earliest one. Days count from 0.
- **Several trades:** In variants 6 and 7, a trade must end before the next one starts. Selling and buying again on the same day is allowed, and this never changes the best profit.
- **Trade limit:** `k = 0` gives 0. A negative or non-integer `k` raises `ValueError`.
- **Bad prices:** A negative price, a non-integer or a boolean raises `ValueError`. A price of 0 is valid.
- **Rejected live price:** When `add` raises `ValueError`, the tracker keeps its earlier state.
- **Empty pieces:** Variant 5 accepts empty pieces and an empty list of pieces.
- **Input list:** The functions do not change their input.
