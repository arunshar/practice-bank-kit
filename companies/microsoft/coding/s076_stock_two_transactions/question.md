# s076: Best stock profit with one transaction, then with at most two

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** Software Engineer | **Level:** 62 | **Round:** virtual onsite, technical round with 30 minutes of coding | **Reported:** Aug 2026 | **Mentions:** 1 | **Difficulty:** not stated | **Frequency:** 1 report in the trend count for May to Nov 2026

**Source:** a reported Microsoft interview (Aug 2026). The full problem comes from a question card attached to that report. The candidate's own list of questions does not mention this problem, so the card is not confirmed. A trend guide lists the progression from LC 121 to LC 123 for the same month, but it shows only a title and two keywords.

## Problem

You are given a list `prices`. The value `prices[i]` is the price of one share of a stock on day `i`.

One transaction means that you buy one share and then sell it. The purchase must come before the sale. Two shares can never be in your hands together. The first transaction must therefore be finished before the second purchase.

Return the largest total profit that you can earn with **at most two** transactions.

The interview builds up in steps, so write two functions:

1. `max_profit_one(prices)` returns the largest profit with at most one transaction.
2. `max_profit_two(prices)` returns the largest total profit with at most two transactions.

**Text input and output (from the source):** Line 1 holds the integer `n`. Line 2 holds the `n` prices. Print one integer, which is the answer for at most two transactions. In this bank, `solve_text(text)` takes the whole input as a string and returns the answer as a string.

## Examples

**Example 1 (from the source):**

```text
Input
8
3 3 5 0 0 3 1 4

Output
6
```

You buy at 0, sell at 3, buy at 1 and sell at 4. With only one transaction the answer is 4. The source gives only the 6, and the 4 was worked out for this bank.

The next three examples were written for this bank.

**Example 2:**

```text
prices = [2, 9, 4, 7, 1, 6]
max_profit_one = 7
max_profit_two = 12
```

You buy at 2 and sell at 9. With a second transaction, you also buy at 1 and sell at 6.

**Example 3:**

```text
prices = [1, 3, 6, 8]
max_profit_one = 7
max_profit_two = 7
```

The price only rises, so a second transaction adds nothing.

**Example 4:**

```text
prices = [8, 5, 5, 2]
max_profit_one = 0
max_profit_two = 0
```

The price never rises, so you make no transaction.

## Constraints

- `1 <= n <= 2 * 10^5`
- `0 <= prices[i] <= 10^9`

## Variants

**At most one transaction (from the source):** This is `max_profit_one`. The trend guide places it before the version with two transactions, and the question card asks about it as a follow-up.

**At most `limit` transactions (added by this bank):** Write `max_profit_at_most(prices, limit)`, where `limit` is any integer that is at least 0.

```text
prices = [2, 9, 4, 7, 1, 6]
limit = 0  gives 0
limit = 1  gives 7
limit = 2  gives 12
limit = 3  gives 15
limit = 50 gives 15
```

**Report the days (added by this bank):** Write `best_two_transactions(prices)`. It returns the largest profit and one plan that earns it, as a list of `(buy_day, sell_day)` pairs.

```text
prices = [2, 9, 4, 7, 1, 6]
result = (12, [(0, 1), (4, 5)])
```

## Follow-ups

1. How does your algorithm become simpler when only one transaction is allowed? (From the source.)
2. What changes when at most `k` transactions are allowed? (Added by this bank.)
3. How would you return the days as well as the profit? (Added by this bank.)
4. Can you solve the version with two transactions by splitting the days into two parts? How does that compare? (Added by this bank.)
5. What if the prices arrive one at a time as a stream? (Added by this bank.)

## Assumptions

- **No profitable trade:** The answer is 0, because making no transaction is allowed. The answer is never negative.
- **Same-day rule:** A sale happens on a later day than its purchase. The first sale and the second purchase may share a day. That choice never changes the profit, because selling and buying at one price is the same as holding.
- **Equal prices:** Buying and selling at the same price is legal and earns 0.
- **Final share:** A share that is still held after the last day earns nothing, so its purchase only costs money.
- **Short inputs:** The source promises at least one price. In this bank, the functions that take a list also accept an empty list and return 0. A list with one price gives 0.
- **Valid values:** A price is an integer that is at least 0. Any other price raises `ValueError`, and a boolean does not count as an integer. Prices above `10^9` are accepted.
- **Valid limit:** `limit` is an integer that is at least 0, and it may be larger than `n`. Any other limit raises `ValueError`.
- **Text input:** `solve_text` splits on any whitespace. Each token may use only the digits 0 to 9. It raises `ValueError` when `n` is 0 or when the number of prices is not `n`.
- **Plan rule:** Several plans can earn the same profit, and any of them is accepted. Every listed transaction must earn more than 0, and the second purchase must come on a later day than the first sale. A profit of 0 comes with an empty plan.
- **Input list:** The functions do not change `prices`.
