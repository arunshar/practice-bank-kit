# m041: Best profit from buying and selling a stock

**Metadata:** kind coding | topic dynamic programming on 1-D arrays and grids | difficulty easy | roles SWE | level E5 | round onsite coding (virtual onsite) | reported May 2026 | mentions 1

**Source:** a reported Meta interview (May 2026). The source gives a short statement and two extensions. It has no examples, function signature or size limits. A second report names only LeetCode 121 and says its questions were slight variations of the originals. The version that returns the days is known only from a title.

## Problem

You receive a list of integers `prices`, where `prices[i]` is the price of one stock on day `i`. You may buy one share on one day and sell it on a later day. You may also choose not to trade. Return the largest profit you can make. Return 0 when no trade makes money.

Write `max_profit(prices)`.

## Examples

The source shows no examples, so all of these are mine.

| `prices` | Result | Reason |
|---|---|---|
| `[9, 4, 6, 3, 8, 5]` | 5 | Buy at 3 on day 3 and sell at 8 on day 4. |
| `[2, 9, 1, 7]` | 7 | Buy at 2 and sell at 9. The lowest price comes too late to help. |
| `[1, 5, 2, 8, 3, 6]` | 7 | Buy at 1 and sell at 8. |
| `[4, 1, 1, 6, 6]` | 5 | Buy at 1 and sell at 6. |
| `[3, 5, 3, 5]` | 2 | Two different trades earn 2. |
| `[8, 6, 6, 2]` | 0 | The price never rises. |
| `[5]` | 0 | One day is not enough for a trade. |
| `[]` | 0 | There are no days. |

## Constraints

- The source gives no size limits. I use up to $10^5$ days as a working size.
- Prices are integers, and the list may be empty.
- The source lists a 20-minute slot and advises finishing the base problem in under 5 minutes.

## Variants

The source names all three variants. The function names, exact contracts and examples are mine.

1. **Return the days:** Write `best_trade_days(prices)`, which returns the pair `(buy_day, sell_day)` for the best single trade. It returns `None` when no trade makes money. For `[9, 4, 6, 3, 8, 5]` the result is `(3, 4)`, and for `[3, 5, 3, 5]` it is `(0, 1)`.
2. **Unlimited trades:** Write `max_profit_unlimited(prices)`, which allows any number of trades but only one share at a time (LeetCode 122). For `[1, 5, 2, 8, 3, 6]` the result is 13.
3. **At most k trades:** Write `max_profit_at_most_k(prices, k)`, which allows at most `k` trades and one share at a time (LeetCode 188). For `[1, 5, 2, 8, 3, 6]` the results are 7 for `k = 1`, 10 for `k = 2` and 13 for `k = 3`.

## Follow-ups

The first two come from the source. The others are mine.

1. How do you extend the solution to unlimited trades, and why is your method correct?
2. How do you extend it to at most `k` trades, and how much memory do you need?
3. What happens when `k` is very large?
4. How would you handle prices that arrive one at a time?
5. What changes if each trade costs a fixed fee?

## Assumptions

- **No profit:** The profit functions return 0, and `best_trade_days` returns `None`. The source gives the 0 rule but no rule for the days.
- **Zero-profit trade:** A trade that earns exactly 0 counts as no trade, so equal prices give `None`.
- **Tied days:** The pair with the earliest sell day wins, and then the earliest buy day. The source gives no rule.
- **Day numbers:** Days are 0-based indices, and the sell day is strictly after the buy day.
- **Selling and buying on one day:** You may sell and then buy again on the same day. The best total is the same if this is banned.
- **Trade count:** One buy with its later sell counts as one trade.
- **Values of k:** `k = 0` gives 0, and a negative `k` raises `ValueError`. Any larger `k` is valid.
- **Negative prices:** Real stock prices are not negative, but the functions accept them because only price differences matter.
