# j036: Brokerage portfolio valuation

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged | **Round:** untagged | **Reported:** month not shown | **Mentions:** 1

**Source:** a reported Stripe interview (month not shown). Only a short listing summary was available, and it is marked as a single report. It gives the inputs and the three results of Part 1. It says that Part 1 is the known part, and its text about later parts is cut off. A separate title list in the source also names a stock account valuation question, which is probably the same task. The signatures, exact rules, examples, limits, variants and follow-ups below are mine.

## Problem

A brokerage account starts with some cash. It then has a list of buys and sells, already in the order they happened. Each one is a `Transaction(side, symbol, price, quantity, day)`:

- `side` is `"buy"` or `"sell"`.
- `price` is the price of one share in that trade, in whole cents.
- `quantity` is the number of shares, and `day` is a whole day number.

You also get `current_prices`, a dict from symbol to today's price of one share in cents.

Write `value_portfolio(initial_cash, transactions, current_prices) -> Valuation`. The result has three fields:

- `total` is the value of the whole account now, which is the cash plus every open position.
- `cash` is the cash left after all the trades.
- `holdings` maps each symbol that is still held to the current value of its shares.

A buy takes its cost out of the cash, and a sell adds its proceeds. The list describes trades that really happened. A buy that costs more than the cash at that moment, or a sell of more shares than are held at that moment, therefore means that the data is wrong. Raise `ValueError` for it. Also raise `ValueError` when a symbol that is still held has no current price.

## Examples

The source shows no examples. All of these are mine, and they follow the choices in the Assumptions section.

**Example 1:** `initial_cash = 100000` and `current_prices = {"ACME": 5500, "BOLT": 1800}`.

| Side | Symbol | Price | Quantity | Day | Cash after it | Shares after it |
|---|---|---|---|---|---|---|
| buy | ACME | 5000 | 10 | 1 | 50000 | ACME 10 |
| buy | BOLT | 2000 | 5 | 2 | 40000 | ACME 10, BOLT 5 |
| sell | ACME | 6000 | 4 | 3 | 64000 | ACME 6, BOLT 5 |

The result is `total = 106000`, `cash = 64000` and `holdings = {"ACME": 33000, "BOLT": 9000}`.

**Example 2:** `initial_cash = 10000` and `current_prices = {}`. The account buys 10 ACME at 1000 and sells all 10 at 1200. The result is `total = 12000`, `cash = 12000` and `holdings = {}`. The buy uses exactly all the cash, which is allowed. ACME needs no current price because no shares are left.

**Example 3:** `initial_cash = 10000`. The account buys 4 ACME at 3000, which costs 12000. This raises `ValueError`.

**Example 4:** `initial_cash = 700` and no trades. The result is `total = 700`, `cash = 700` and `holdings = {}`.

## Constraints

The source states no limits. I chose these:

- The list has 0 to $10^5$ transactions.
- `initial_cash` is an integer from 0 to $10^{12}$.
- A trade price is an integer from 1 to $10^9$, and a quantity is an integer from 1 to $10^6$.
- A current price is an integer from 0 to $10^9$.
- A day is an integer of 0 or more, and days never decrease along the list.

## Variants

The source shows no variants, because its text about later parts is cut off. These are mine. The second one gives the `day` field a use, since Part 1 does not need it.

1. **Refuse trades that do not fit:** Write `value_with_rejections(initial_cash, transactions, current_prices) -> CheckedValuation`. The list now holds orders. An order that costs too much, or that sells too many shares, is refused in full and changes nothing. The run then continues. The result has `total`, `cash`, `holdings` and `rejected`, the increasing 0-based positions of the refused orders. Take 10000 in cash and prices `{"ACME": 4000, "BOLT": 900}`. The orders are buy 3 ACME at 3000, buy 2 BOLT at 1000, sell 4 ACME at 3500, sell 1 ACME at 3500 and buy 2 BOLT at 1000. The result is `total = 12300`, `cash = 2500`, `holdings = {"ACME": 8000, "BOLT": 1800}` and `rejected = [1, 2]`.
2. **Account value on past days:** Write `total_on_days(initial_cash, transactions, price_history, days) -> list[int]`. `price_history` maps a symbol to `(day, price)` pairs with increasing days, and each price holds until the next pair. Return the total value at the end of each requested day, in the order requested. Take the trades of Example 1 with `{"ACME": [(1, 5000), (3, 6000), (5, 5500)], "BOLT": [(2, 2000), (4, 1800)]}`. Days `[5, 0, 2, 3, 1]` give `[106000, 100000, 100000, 110000, 100000]`.
3. **Profit per symbol:** Write `position_gains(initial_cash, transactions, current_prices) -> dict[str, Gain]`. A sale uses the oldest shares of its symbol first. `realized` is the profit on shares already sold, and `unrealized` is the profit so far on shares still held. Example 1 gives `{"ACME": Gain(4000, 3000), "BOLT": Gain(0, -1000)}`.

## Follow-ups

The source shows no follow-ups. These are likely ones, and I wrote them:

1. How would you check the whole result with one simple rule?
2. Prices arrive as a live stream, and the total must be shown after every tick. What changes?
3. The account may now sell shares that it does not hold (a short sale). What changes?
4. Shares can be split into fractions, and prices have more than two decimals. How do you store them?
5. A company splits its stock 2 for 1 between two trades. What breaks, and how do you fix it?
6. A trade arrives late, with a day earlier than trades already handled. What do you do?
7. How would you serve this for millions of accounts?

## Assumptions

1. **Money:** All prices and cash are whole cents, so no result is rounded.
2. **Trade that does not fit:** The base problem raises `ValueError`, because its list records finished trades. Variant 1 refuses the trade and continues.
3. **Exact limits:** A buy that costs exactly the cash is allowed and leaves 0. A sell of exactly the shares held is allowed and closes the position.
4. **Timing of the check:** Each trade is checked against the cash and shares at that moment. A later sale does not excuse an earlier overdraft.
5. **Closed positions:** A symbol with no shares left does not appear in `holdings` and needs no current price.
6. **Missing price:** A held symbol with no current price raises `ValueError`. A silent 0, or the last trade price, would give a wrong total that looks right.
7. **Price of 0:** A current price of 0 is valid, and the symbol stays in `holdings` with value 0. A trade price must be at least 1.
8. **Extra prices:** Prices for symbols that are not held are checked for a valid form and then have no effect.
9. **Order:** Trades run in list order. Equal days are allowed, and a day that goes backwards raises `ValueError`.
10. **Symbols:** A symbol is any string with a visible character. Case matters, so `"ACME"` and `"acme"` differ.
11. **Malformed input:** A wrong side, a blank symbol, or a number that is out of range or not an integer raises `ValueError`. Booleans do not count as integers. The code enforces the lower limits only, because Python integers do not overflow.
12. **Costs left out:** There are no fees, taxes, dividends, interest or splits.
13. **Output order:** `holdings` is a dict, and the order of its keys has no meaning.
14. **Variant 2 days:** Trades and prices dated on the requested day both count. Requested days may repeat and may come in any order. A day before the first trade gives the starting cash. A symbol held at the end of a requested day must have a price dated on or before that day, or the call raises `ValueError`. Two prices for one symbol on the same day also raise `ValueError`. Every trade is checked, even one after the last requested day.
15. **Variant 3 contents:** Every traded symbol appears, and a closed one has `unrealized = 0`. The other rules match the base problem.
