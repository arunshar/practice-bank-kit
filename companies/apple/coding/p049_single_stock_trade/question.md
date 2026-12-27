# p049: Best profit from one stock trade (LC 121)

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** SWE | **Level:** senior | **Round:** virtual onsite, round 2 of 5, coding | **Difficulty:** untagged | **Reported:** Jun 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Jun 2026). The report gives only the LeetCode problem number. The statement below is the standard form of that problem in my own words. The same round also had LC 103 (zigzag level order of a tree), so plan for about half of the round per problem.

## Problem

You receive a list `prices`, where `prices[d]` is the price of one share on day `d`. You may buy one share on one day and sell it on a later day. You may also choose not to trade at all.

Write `max_profit(prices)`. It returns the largest profit you can make. It returns 0 when no trade makes money.

## Examples

The report shows no examples. The first two rows are the well-known examples of the standard problem. The others are mine.

| `prices` | Result | Reason |
|---|---|---|
| [7, 1, 5, 3, 6, 4] | 5 | Buy at 1 on day 1 and sell at 6 on day 4. |
| [7, 6, 4, 3, 1] | 0 | The price falls every day. |
| [3, 8, 1, 4] | 5 | Buy at 3 and sell at 8. The lowest price, 1, comes too late. |
| [9, 2, 5] | 3 | The highest price, 9, comes before the lowest one. |
| [4, 4, 4] | 0 | Equal prices give no gain. |
| [5] | 0 | There is no later day. |
| [] | 0 | There are no days. |

## Constraints

- Every price is a non-negative integer.
- The report gives no size limit. For practice, assume up to 100,000 days.
- You must sell on a strictly later day than you buy.

## Variants

The report has no variants. All of these are mine, and each one is a natural next question.

- **Variant 1, which days:** `best_trade_days(prices)` returns `(buy_day, sell_day)` for a best trade, or `None` when no trade makes money.
- **Variant 2, forced trade:** `max_profit_must_trade(prices)` must make exactly one trade, so the result can be negative. For [7, 6, 4, 3, 1] it returns -1.
- **Variant 3, live prices:** `ProfitTracker` receives one price at a time through `add(price)`. Each call returns the best one-trade profit over all prices so far.
- **Variant 4, prices in pieces:** `max_profit_chunked(chunks)` receives the history as consecutive lists. The buy day and the sell day may be in different pieces. The work on each piece must not depend on any other piece until a final merge.
- **Variant 5, any number of trades (LC 122):** `max_profit_unlimited(prices)` may trade as often as it likes, but it holds at most one share at a time. For [7, 1, 5, 3, 6, 4] it returns 7.
- **Variant 6, at most k trades (LC 188):** `max_profit_k_trades(prices, k)` limits the number of buy and sell pairs to `k`. For [3, 2, 6, 5, 0, 3] and `k = 2` it returns 7.

## Follow-ups

The report has no follow-ups. All of these are mine.

1. Why is the highest price minus the lowest price a wrong answer?
2. How do you prove that your answer is correct, and can any method read fewer prices?
3. How do you report the days as well as the profit, and what happens on a tie?
4. Prices now arrive live and never stop. What do you store?
5. The history is split over many machines. How do you combine the partial results?
6. What changes with any number of trades, or with at most k trades?
7. What changes when each trade costs a fixed fee?
8. How do you represent real prices such as 12.35?

## Assumptions

- **No good trade:** The result is 0, because not trading is allowed. Variant 2 removes that choice.
- **Short input:** An empty list or a single day gives 0, or `None` in Variant 1. Variant 2 raises `ValueError` for fewer than two days, because no trade exists.
- **Same day:** Buying and selling on the same day is not a trade in the base problem or in Variants 1 to 4.
- **Zero gain:** A trade that gains exactly 0 does not count as making money, so Variant 1 returns `None`.
- **Ties:** Variant 1 returns the trade with the earliest sell day. If several buy days remain, it returns the earliest one. Days count from 0.
- **Several trades:** In Variants 5 and 6, a trade must end before the next one starts. Selling and buying again on the same day is allowed, and this never changes the best profit.
- **Trade limit:** `k = 0` gives 0. A negative or non-integer `k` raises `ValueError`.
- **Bad prices:** A negative price, a non-integer or a boolean raises `ValueError`. A price of 0 is valid.
- **Rejected live price:** When `add` raises `ValueError`, the tracker keeps its earlier state.
- **Empty pieces:** Variant 4 accepts empty pieces and an empty list of pieces.
- **Input list:** The functions do not change their input.
