# j036: Brokerage portfolio valuation

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged | **Round:** phone screen | **Reported:** Nov 2026 (last asked 13 Nov 2026) | **Mentions:** 1

**Source:** a reported Stripe interview (Nov 2026). It is marked as a single report. It gives the two input dictionaries, the three results and some sample data, but it shows no expected output. Part 1 is the only part that it describes. It says that the round has further parts, that they build on the same account data, and that their content is unknown. The function names, the exact error rules, the limits, the variants and most examples below are mine.

## Problem

You value one brokerage account. The input is two dictionaries.

`account` has two keys:

- `initial_balance` is the cash at the start.
- `transactions` is a list of trades in the order in which they ran. Each trade is a dictionary with `symbol`, `type` (`"buy"` or `"sell"`), `price` (the price of one share in that trade), `quantity` (the number of shares) and `day`.

`current_price` maps a symbol to the price of one share today.

Write `value_portfolio(account, current_price) -> Valuation`. The result has three fields:

- `total_value` is the value of the whole account now, which is the cash plus every stock that is still held.
- `cash_balance` is the cash left after all the trades.
- `holdings` maps each symbol that is still held to the current value of its shares.

A buy takes its cost out of the cash, and a sell adds its proceeds.

The source leaves the error cases open, so ask about them. This bank uses strict rules. A buy that costs more than the cash at that moment raises `ValueError`, and so does a sell of more shares than are held at that moment. A symbol that is still held but has no current price also raises `ValueError`.

Aim to finish this part in under 15 minutes, because more parts follow.

## Examples

**Example 1 (data from the source):**

```python
account = {
    "initial_balance": 200000,
    "transactions": [
        {"symbol": "AAPL", "type": "buy",  "price": 120, "quantity": 20, "day": 1},
        {"symbol": "AAPL", "type": "sell", "price": 130, "quantity": 10, "day": 2},
        # the source has more trades here and does not show them
    ],
}
current_price = {"AAPL": 200, "GOOG": 150}
```

The source shows no result. With only the two visible trades, the rules above give `total_value = 200900`, `cash_balance = 198900` and `holdings = {"AAPL": 2000}`. The buy costs 2400 and the sell brings 1300. GOOG has a price but no visible trade, so it has no effect.

The other examples are mine, and they follow the choices in the Assumptions section.

**Example 2:** `initial_balance = 100000` and `current_price = {"ACME": 5500, "BOLT": 1800}`.

| Type | Symbol | Price | Quantity | Day | Cash after it | Shares after it |
|---|---|---|---|---|---|---|
| buy | ACME | 5000 | 10 | 1 | 50000 | ACME 10 |
| buy | BOLT | 2000 | 5 | 2 | 40000 | ACME 10, BOLT 5 |
| sell | ACME | 6000 | 4 | 3 | 64000 | ACME 6, BOLT 5 |

The result is `total_value = 106000`, `cash_balance = 64000` and `holdings = {"ACME": 33000, "BOLT": 9000}`.

**Example 3:** `initial_balance = 10000` and `current_price = {}`. The account buys 10 ACME at 1000 and sells all 10 at 1200. The result is `total_value = 12000`, `cash_balance = 12000` and `holdings = {}`. The buy uses exactly all the cash, which is allowed. ACME needs no current price because no shares are left.

**Example 4:** `initial_balance = 10000`. The account buys 4 ACME at 3000, which costs 12000. This raises `ValueError`.

**Example 5:** `initial_balance = 700` and no trades. The result is `total_value = 700`, `cash_balance = 700` and `holdings = {}`.

## Constraints

The source states no limits. I chose these:

- The list has 0 to $10^5$ transactions.
- `initial_balance` is an integer from 0 to $10^{12}$.
- A trade price is an integer from 1 to $10^9$, and a quantity is an integer from 1 to $10^6$.
- A current price is an integer from 0 to $10^9$.
- A day is an integer of 0 or more, and days never decrease along the list.

## Variants

The later parts of the real round are unknown. The source suggests three extensions to prepare and to raise as questions: a sale of more shares than are held, a symbol with no current price, and realized against unrealized profit. Variants 1 and 3 and Follow-up 1 cover them. All names, rules and examples here are mine.

1. **Refuse trades that do not fit:** Write `value_with_rejections(account, current_price) -> CheckedValuation`. The list now holds orders. An order that costs too much, or that sells too many shares, is refused in full and changes nothing. The run then continues. The result has `total_value`, `cash_balance`, `holdings` and `rejected`, the increasing 0-based positions of the refused orders. Take 10000 in cash and prices `{"ACME": 4000, "BOLT": 900}`. The orders are buy 3 ACME at 3000, buy 2 BOLT at 1000, sell 4 ACME at 3500, sell 1 ACME at 3500 and buy 2 BOLT at 1000. The result is `total_value = 12300`, `cash_balance = 2500`, `holdings = {"ACME": 8000, "BOLT": 1800}` and `rejected = [1, 2]`.
2. **Account value on past days:** Write `total_on_days(account, price_history, days) -> list[int]`. This gives the `day` field a use, since Part 1 does not need it. `price_history` maps a symbol to `(day, price)` pairs with increasing days, and each price holds until the next pair. Return the total value at the end of each requested day, in the order requested. Take the trades of Example 2 with `{"ACME": [(1, 5000), (3, 6000), (5, 5500)], "BOLT": [(2, 2000), (4, 1800)]}`. Days `[5, 0, 2, 3, 1]` give `[106000, 100000, 100000, 110000, 100000]`.
3. **Profit per symbol:** Write `position_gains(account, current_price) -> dict[str, Gain]`. A sale uses the oldest shares of its symbol first. `realized` is the profit on shares already sold, and `unrealized` is the profit so far on shares still held. Example 2 gives `{"ACME": Gain(4000, 3000), "BOLT": Gain(0, -1000)}`. The visible data of Example 1 gives `{"AAPL": Gain(100, 800)}`.

## Follow-ups

The source names the topic of the first question as a likely extension. I wrote the rest:

1. A held symbol has no entry in `current_price`. Which results could you return, and which one do you choose?
2. How would you check the whole result with one simple rule?
3. Prices arrive as a live stream, and the total must be shown after every tick. What changes?
4. The account may now sell shares that it does not hold (a short sale). What changes?
5. Shares can be split into fractions, and prices have more than two decimals. How do you store them?
6. A company splits its stock 2 for 1 between two trades. What breaks, and how do you fix it?
7. A trade arrives late, with a day earlier than trades already handled. What do you do?
8. How would you serve this for millions of accounts?

## Assumptions

1. **Money:** The sample holds whole numbers and names no unit. Every price and balance here is a whole number of the same unit, such as cents, so no result is rounded.
2. **Result type:** The source names only `total_value`. The names `cash_balance` and `holdings`, and the named tuple that holds them, are mine.
3. **Trade that does not fit:** The base problem raises `ValueError`, because its list records finished trades. Variant 1 refuses the trade and continues.
4. **Exact limits:** A buy that costs exactly the cash is allowed and leaves 0. A sell of exactly the shares held is allowed and closes the position.
5. **Timing of the check:** Each trade is checked against the cash and shares at that moment. A later sale does not excuse an earlier overdraft.
6. **Closed positions:** A symbol with no shares left does not appear in `holdings` and needs no current price.
7. **Missing price:** A held symbol with no current price raises `ValueError`. A silent 0, or the last trade price, would give a wrong total that looks right.
8. **Price of 0:** A current price of 0 is valid, and the symbol stays in `holdings` with value 0. A trade price must be at least 1.
9. **Extra prices:** Prices for symbols that are not held are checked for a valid form and then have no effect.
10. **Order:** The source says that trades run in list order. Equal days are allowed, and a day that goes backwards raises `ValueError`.
11. **Symbols:** A symbol is any string with a visible character. Case matters, so `"ACME"` and `"acme"` differ.
12. **Malformed input:** In `account` and `current_price`, a missing key, a wrong type, a blank symbol, or a number that is out of range or not an integer raises `ValueError`. `transactions` must be a list or a tuple. Booleans do not count as integers. Extra keys are ignored. In Variant 2, a bad number inside `price_history` or `days` also raises `ValueError`. The code enforces the lower limits only, because Python integers do not overflow.
13. **Costs left out:** There are no fees, taxes, dividends, interest or splits.
14. **Output order:** `holdings` is a dict, and the order of its keys has no meaning.
15. **Variant 2 days:** Trades and prices dated on the requested day both count. Requested days may repeat and may come in any order. A day before the first trade gives the starting cash. A symbol held at the end of a requested day must have a price dated on or before that day, or the call raises `ValueError`. Two prices for one symbol on the same day also raise `ValueError`. Every trade is checked, even one after the last requested day.
16. **Variant 3 contents:** Every traded symbol appears, and a closed one has `unrealized = 0`. The other rules match the base problem.
