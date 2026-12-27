# a094: Stock buy and sell family with merged variants

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** SWE | **Level:** L4 | **Round:** onsite coding, in person, 60 minutes | **Reported:** Jul 2026 | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** single report

**Source:** a reported Amazon interview (Jul 2026). The full page was available. It names the standard problems LC 121, LC 122 and the LC 714 family. It gives the order of the parts, but it gives no examples, limits or function names. Those were written for this bank.

## Problem

You write your code on a physical whiteboard. You have no editor, and you cannot run anything. The round mixes about 30 minutes of technical work with about 30 minutes of Leadership Principle questions, so your coding time is short.

You are given a list `prices`. The value `prices[i]` is the price of one share of a stock on day `i`.

One transaction means that you buy one share on some day and sell it on a later day. You can hold at most one share at a time, so you must sell the share before you buy again. You may also choose to make no transaction, and then your profit is 0.

Write two separate functions on the whiteboard:

1. `max_profit_single(prices)` returns the largest profit when you may make at most one transaction.
2. `max_profit_unlimited(prices)` returns the largest total profit when you may make as many transactions as you like. You may sell a share and buy a new one on the same day.

The interviewer then extends the problem in steps. The later steps are in the Variants and Follow-ups sections.

## Examples

The source showed no examples. All of these were written for this bank.

**Example 1:**

```text
prices = [5, 2, 6, 3, 8, 1]
max_profit_single    = 6
max_profit_unlimited = 9
```

One transaction buys at 2 and sells at 8. With no limit, you buy at 2, sell at 6, buy at 3 and sell at 8, which gives 4 + 5.

**Example 2:**

```text
prices = [9, 7, 4, 4]
max_profit_single    = 0
max_profit_unlimited = 0
```

The price never rises, so you make no transaction.

**Example 3:**

```text
prices = [1, 4, 6]
max_profit_single    = 5
max_profit_unlimited = 5
```

Here one transaction is as good as many.

## Constraints

The source gave no limits. This bank uses the following ones.

- `0 <= len(prices) <= 2 * 10^5`
- Each price is an integer from 0 to `10^9`.
- An invalid price (negative, or not an integer) raises `ValueError`.

## Variants

**Merged function (from the source):** Combine both problems into one function with a parameter, `max_profit(prices, unlimited)`. Pasting your two solutions into one body does not count. The function returns the answer for many transactions when `unlimited` is true, and the answer for at most one transaction when it is false.

```text
prices = [5, 2, 6, 3, 8, 1]
max_profit(prices, False) = 6
max_profit(prices, True)  = 9
```

**Fee for each transaction (from the source):** Transactions are unlimited again, but each complete transaction costs a fixed `fee`. Write `max_profit_with_fee(prices, fee)`, which returns the largest total profit after fees.

```text
prices = [5, 2, 6, 3, 8, 1]
fee = 0  gives 9
fee = 2  gives 5   (two transactions: 4 - 2 plus 5 - 2)
fee = 3  gives 3   (one or two transactions give the same profit)
fee = 4  gives 2   (one transaction: 8 - 2 - 4)
fee = 6  gives 0
```

**A limit and a fee together (added by this bank, not reported):** Write `max_profit_general(prices, max_transactions, fee)`. The value `max_transactions` is the largest number of transactions allowed, and `None` means that there is no limit.

```text
prices = [1, 5, 2, 8, 3, 9]
max_transactions = 1, fee = 0     gives 8
max_transactions = 2, fee = 0     gives 13
max_transactions = 3, fee = 0     gives 16
max_transactions = None, fee = 1  gives 13
```

## Follow-ups

1. Merge the two whiteboard solutions into one function with a parameter. Two pasted solutions behind a switch do not count. (From the source. The page says that this step separates candidates.)
2. Allow unlimited transactions and charge a fee for each one. (From the source.)
3. Keep improving your solution to follow-up 2. (From the source. The page does not say what to improve.)
4. What changes when at most `k` transactions are allowed? (Added by this bank.)
5. How would you also report the days to buy and sell? (Added by this bank.)
6. What if the prices arrive one at a time as a stream? (Added by this bank.)

## Assumptions

- **No profitable trade:** The answer is 0, because making no transaction is allowed. The answer is never negative.
- **Short inputs:** An empty list and a list with one price both give 0. They are valid inputs.
- **Same-day rule:** A sale must happen on a later day than its purchase. A sale and the next purchase may share a day.
- **Ties:** Only the profit is returned, so it does not matter which of two equally good plans is chosen. A trade whose gain equals the fee adds 0.
- **Equal prices:** A purchase and a sale at the same price are legal and earn 0 before the fee.
- **Fee rule:** The fee is charged once for each complete transaction. It is not charged once to buy and once more to sell.
- **Final share:** A share that is still held after the last day is worth nothing, so an unfinished purchase only costs money.
- **Valid values:** Prices and the fee are integers that are at least 0, for example in cents. A zero price and a zero fee are valid.
- **Valid limit:** `max_transactions` is `None` or an integer that is at least 0. A limit of 0 gives 0.
- **Errors:** Any other price, fee or limit raises `ValueError`. A boolean does not count as an integer. The input list is not changed.
- **Meaning of "improve" in follow-up 3:** Lower the running time and the extra memory as far as you can, and say both out loud.
- **Parameter of the merged function:** The page asks for one parameter but does not name it. This bank uses the boolean `unlimited`.
- **Whiteboard:** Nothing runs, so check your code by tracing a short input by hand.
