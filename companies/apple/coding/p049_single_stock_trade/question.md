# p049: Best profit from one stock trade (LC 121)

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** SWE | **Level:** senior in the onsite report, untagged in the two phone screens | **Round:** phone screen (two reports), and virtual onsite, round 2 of 5, coding (one report) | **Difficulty:** easy | **Frequency:** single report for each of the two problems | **Reported:** Mar, Apr and Jun 2026 | **Mentions:** 3

**Source:** three reported Apple interviews.

- **Mar 2026, phone screen:** The source gives the full statement of Problem 2, which is LC 122.
- **Apr 2026, phone screen:** The source gives the full statement of Problem 1, which is LC 121.
- **Jun 2026, onsite round 2 of 5:** The report gives only the LeetCode number of Problem 1. The same round also had LC 103 (zigzag level order of a tree, p048), so plan for about half of the round per problem.

Both problems are restated here in my own words. The source gives no function names, so the names below are mine.

## Problem

You receive a list `prices`, where `prices[d]` is the price of one share on day `d`.

**Problem 1, one trade:** You may buy one share on one day and sell it on a different, later day. You may also choose not to trade at all. Write `max_profit(prices)`. It returns the largest profit you can make, and 0 when you make no trade.

**Problem 2, any number of trades:** Every day you choose to buy, to sell, to do both or to do nothing. You never own more than one share at once. A share that you bought today may also be sold today. Write `max_profit_unlimited(prices)`. It returns the largest total profit you can make.

## Examples

**Problem 1:** The first two rows come from the source. The others are mine.

| `prices` | Result | Reason |
|---|---|---|
| [10, 1, 5, 6, 7, 1] | 6 | Buy at 1 on day 1 and sell at 7 on day 4. |
| [10, 8, 7, 5, 2] | 0 | The price falls every day, so you make no trade. |
| [7, 1, 5, 3, 6, 4] | 5 | Buy at 1 on day 1 and sell at 6 on day 4. |
| [3, 8, 1, 4] | 5 | Buy at 3 and sell at 8. The lowest price, 1, comes too late. |
| [9, 2, 5] | 3 | The highest price, 9, comes before the lowest one. |
| [4, 4, 4] | 0 | Equal prices give no gain. |
| [5] | 0 | There is no later day. |
| [] | 0 | There are no days. |

**Problem 2:** The first three rows come from the source. The others are mine.

| `prices` | Result | Reason |
|---|---|---|
| [7, 1, 5, 3, 6, 4] | 7 | Buy at 1 and sell at 5, then buy at 3 and sell at 6. |
| [1, 2, 3, 4, 5] | 4 | Buy at 1 on day 0 and sell at 5 on day 4. |
| [7, 6, 4, 3, 1] | 0 | No trade makes money. |
| [3, 3, 5, 0, 0, 3] | 5 | Buy at 3 and sell at 5, then buy at 0 and sell at 3. |
| [5] | 0 | A buy and a sell on the same day gain nothing. |

Days count from 0 in this file. The source counts days from 1 in its notes on Problem 2.

## Constraints

These limits come from the source.

| | Problem 1 | Problem 2 |
|---|---|---|
| Number of days | 1 to 100 | 1 to 30,000 |
| Each price | 0 to 100 | 0 to 10,000 |

For practice, solve both problems for 100,000 days and for prices of any size. The reference code does not enforce the limits above.

## Variants

The source has no variants. All of these are mine.

- **Variant 1, which days:** `best_trade_days(prices)` returns `(buy_day, sell_day)` for a best single trade, or `None` when no trade makes money.
- **Variant 2, forced trade:** `max_profit_must_trade(prices)` must make exactly one trade, so the result can be negative. For [7, 6, 4, 3, 1] it returns -1.
- **Variant 3, live prices:** `ProfitTracker` receives one price at a time through `add(price)`. Each call returns the best one-trade profit over all prices so far.
- **Variant 4, prices in pieces:** `max_profit_chunked(chunks)` receives the history as consecutive lists and returns the best one-trade profit. The buy day and the sell day may be in different pieces. The work on each piece must not depend on any other piece until a final merge.
- **Variant 5, at most k trades (LC 188):** `max_profit_k_trades(prices, k)` limits the number of buy and sell pairs to `k`. For [3, 2, 6, 5, 0, 3] and `k = 2` it returns 7.

## Follow-ups

The source has no follow-ups. All of these are mine.

1. In Problem 1, why is the highest price minus the lowest price a wrong answer?
2. How do you prove that each answer is correct, and can any method read fewer prices?
3. How do you report the days as well as the profit, and what happens on a tie?
4. Prices now arrive live and never stop. What do you store for each problem?
5. The history is split over many machines. How do you combine the partial results?
6. What changes between Problem 1, Problem 2 and a limit of k trades?
7. What changes in Problem 2 when each trade costs a fixed fee, or when you must wait one day after a sale?
8. How do you represent real prices such as 12.35?

## Assumptions

- **No good trade:** The result is 0, because not trading is allowed (source rule for Problem 1). Variant 2 removes that choice.
- **Short input:** The source promises at least one day. This bank also accepts an empty list, which gives 0, or `None` in Variant 1. Variant 2 raises `ValueError` for fewer than two days, because no trade exists.
- **Same day:** Problem 1 and Variants 1 to 4 need a sell day that is strictly later than the buy day. Problem 2 and Variant 5 allow both on one day.
- **Zero gain:** A trade that gains exactly 0 does not count as making money, so Variant 1 returns `None`.
- **Ties:** Variant 1 returns the trade with the earliest sell day. If several buy days remain, it returns the earliest one.
- **Several trades:** In Problem 2 and Variant 5, you must sell the share before you buy again. You may sell and then buy again on the same day.
- **Trade limit:** `k = 0` gives 0. A negative or non-integer `k` raises `ValueError`, and so does a boolean.
- **Bad prices:** A negative price, a non-integer or a boolean raises `ValueError`. A price of 0 is valid. The source does not ask for these checks.
- **Rejected live price:** When `add` raises `ValueError`, the tracker keeps its earlier state.
- **Empty pieces:** Variant 4 accepts empty pieces and an empty list of pieces.
- **Input list:** The functions do not change their input.
