# c005: Stock buy and sell profit in rising levels

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** SWE, All | **Level:** not stated | **Round:** phone screen and onsite coding, 60 min | **Reported month:** May 2026 | **Mentions:** 3

**Source:** a reported Citadel interview (May 2026). The question page was readable in full. It gives the three levels and the interviewer's probes, but it shows no numeric example.

## Problem

You receive a list of integers called `prices`. The entry `prices[i]` is the price of one stock on day `i`. A trade means that you buy one share and sell that share on a later day. You may choose to make no trade at all.

The interviewer gives the levels in order and moves on only when the current level is clean. Plan for three to five levels, variants included, in about 30 minutes.

1. **Level 1:** You may make at most one trade. Return the best profit. You can hold the share for as long as you like.
2. **Level 2:** You may make any number of trades, but you may never hold more than one share at a time. Return the best total profit.
3. **Level 3:** You also receive an integer `k`. You may complete at most `k` trades, still holding at most one share at a time. Return the best total profit.

The interviewer grades your explanation of how one level grows into the next as heavily as the code. Say what your program remembers, what it costs, and how it treats the edge cases.

Write these functions:

| Function | Level |
|---|---|
| `max_profit_one_trade(prices)` | 1 |
| `max_profit_any_trades(prices)` | 2 |
| `max_profit_at_most_k(prices, k)` | 3 |
| `max_profit_at_most_k_large(prices, k)` | 3, for inputs where both the list and `k` are large |
| `max_profit_with_rules(prices, max_trades, fee, cooldown)` | the variants below |

## Examples

The source has no numeric examples. All of the examples here are mine, and the tests check each one.

Every row uses `prices = [5, 3, 8, 6, 11, 4, 9]`.

| Rule | Answer | One best plan |
|---|---|---|
| Level 1 | 8 | Buy at 3 and sell at 11. |
| Level 2 | 15 | Buy at 3, sell at 8, buy at 6, sell at 11, buy at 4, sell at 9. |
| Level 3 with `k = 2` | 13 | Buy at 3, sell at 11, buy at 4, sell at 9. |
| Level 3 with `k = 0` | 0 | No trade is allowed. |
| Any number of trades, fee 3 | 7 | Buy at 3, sell at 11, buy at 4, sell at 9, and pay 6 in fees. |
| Any number of trades, one-day cooldown | 10 | Buy at 3, sell at 8, buy at 4, sell at 9. |
| Any number of trades, fee 3 and cooldown | 5 | Buy at 3, sell at 11, and pay 3. |

Two smaller cases:

- `prices = [9, 7, 4, 2]` gives 0 at every level, because the price never rises.
- `prices = []` and `prices = [6]` give 0 at every level.

## Constraints

The source states no limits. These limits are my choice for practice.

- The list holds 0 to 200,000 integers.
- `k` is any integer that is at least 0, and it may be far larger than the list.
- For `max_profit_at_most_k`, the list length times `k` stays below about 10 million unless `k` is at least half the list length.
- `max_profit_at_most_k_large` must finish quickly for 100,000 days and `k = 20,000`.

## Variants

- **Transaction fee (reported in one onsite):** Each completed trade costs a fixed `fee`.
- **One-day cooldown (reported in the same onsite):** After you sell on day `i`, you cannot buy on day `i + 1`. The next possible purchase is on day `i + 2`.
- **Everything together:** `max_profit_with_rules` combines an optional trade limit, a fee and an optional cooldown. The interviewer asked how the solution changes when these rules arrive after level 3.
- **Language switch:** The source warns that the interviewer may ask for C++ after reading your resume.

## Follow-ups

1. **Level 1:** Why is one pass that remembers a single earlier value enough? Why do you not need to move two pointers over all the pairs?
2. **Level 2:** Can you bring the extra memory down to a constant?
3. **Level 3, memory:** Which part of your stored state can you drop? The interviewer asks in particular about the part that tracks the trade limit.
4. **Level 3, large `k`:** What do time and memory cost when `k` is large?
5. **Level 3, the limit stops mattering:** What happens when `k >= n / 2`, and why?
6. **Fee and cooldown:** What changes in your solution for each rule?
7. **Generalization:** Can you explain the whole family in less than 90 seconds?

## Assumptions

1. Prices are integers, for example in cents. Any other type raises `ValueError`, and so does a boolean.
2. Negative prices are accepted, because some futures have traded below zero and no rule here depends on the sign.
3. An empty list or a single price returns 0. The answer is never negative, because making no trade is allowed.
4. The purchase must be on an earlier day than the sale. A flat price gives a profit of 0, so it does not matter whether you trade on it.
5. Without a cooldown, you may sell and buy again on the same day.
6. One trade is a purchase plus its sale, and only completed trades count toward `k`. Every plan must end without a share. An open position at the end earns nothing, even when prices are negative.
7. `k` must be an integer that is at least 0. A negative `k`, a boolean or a non-integer raises `ValueError`. `k = 0` returns 0.
8. The fee is a nonnegative integer, and it is charged once per completed trade. A trade whose gain equals the fee adds exactly 0. A negative fee raises `ValueError`.
9. With the cooldown, a sale on day `i` blocks a purchase on day `i` and on day `i + 1`, and it allows one on day `i + 2`. There is no cooldown before the first purchase.
10. In `max_profit_with_rules`, `max_trades = None` means that there is no limit. Any other value of `max_trades` follows the rules for `k` in assumption 7. A `fee` that is a boolean or not an integer raises `ValueError`.
11. The functions return only the profit. They do not return the days, and they do not change the input list.
