# c021: Top ten buy trades and top ten sell trades

- **Kind:** coding
- **Topic:** heaps, top-k, intervals and sweep line
- **Roles:** SWE at Citadel Securities
- **Level:** experienced hire, with a Bachelor's tag
- **Round:** second technical round, planned for 45 to 60 minutes, which lasted 80 minutes and included a resume deep dive of 30 minutes
- **Difficulty:** not stated
- **Reported month:** Sep 2026
- **Mentions:** 1
- **Source:** a reported Citadel interview (Sep 2026). Only a one-line summary of this problem was available. The record format, the ranking amount, the tie rule and all examples below were written for this bank.

## Problem

**What the source says:** You receive a data set of trades that you must parse. Return the top 10 buy trades and the top 10 sell trades. The report adds that the round tested class design, separate responsibilities and edge cases more than hard algorithms. It also says that money amounts must be exact.

**The version in this bank:** Each trade is one line with six fields separated by whitespace.

```text
id timestamp symbol side quantity price
```

The side is `BUY` or `SELL`. The timestamp is a whole number of microseconds. The **notional** of a trade is its price times its quantity. A top trade is one with a large notional, on both sides.

Write these pieces:

- `Trade(trade_id, timestamp, symbol, side, quantity, price)` is one immutable record. The price is a `Decimal`. Its `notional` property is exact.
- `parse_trade(line)` returns one `Trade`.
- `parse_trades(lines)` returns a list of trades in input order. It skips blank lines. Its errors name the line number, which starts at 1 and counts blank lines.
- `top_trades(trades, k=10)` returns `TopTrades(buys, sells)`. Each part is a list of at most `k` trades, best first.

A trade with a larger notional is better. When two notionals are equal, the earlier timestamp is better. When the timestamps are also equal, the smaller id in plain text order is better.

## Examples

The source shows no example. All three examples were written for this bank.

**Example 1:** both sides, with `k = 2`

```text
b1 1000 AAPL BUY 100 175.25
s1 1001 AAPL SELL 200 175.20
b2 1002 MSFT BUY 50 400.00
b3 1003 XYZ BUY 9000 1.10
s2 1004 MSFT SELL 10 401.50

buys  -> b2 (20000), b1 (17525)
sells -> s1 (35040), s2 (4015)
```

Trade `b3` has the largest quantity, but its notional is only 9900.

**Example 2:** ties, with `k = 3`

```text
b9 2000 AAA BUY 10 30.00
b2 2000 BBB BUY 20 15.0
b1 2001 CCC BUY 30 10
b4 1999 DDD BUY 300 1.00

buys  -> b4, b2, b9
sells -> (empty)
```

Every notional is 300. Trade `b4` is the earliest. Trades `b2` and `b9` share a timestamp, so the id decides. Trade `b1` is the latest and is left out.

**Example 3:** partial fills, which belong to Variant 4, with `k = 1`

```text
o1 10 AAPL BUY 100 10.10
o2 11 AAPL BUY 150 10.00
o1 12 AAPL BUY 100 10.20
o3 13 AAPL SELL 5 10.15

buys  -> o1 (quantity 200, notional 2030)
sells -> o3 (quantity 5, notional 50.75)
```

## Constraints

The source states no limits. These are the choices of this bank.

- There can be 200,000 trades, while `k` stays small.
- `id` and `symbol` contain no whitespace, and each `id` is unique in the file.
- `timestamp` is an integer of at least 0, and `quantity` is an integer of at least 1.
- `price` is a plain decimal number of at least 0, such as `175.25`. It has no sign, no exponent and no thousands separator.
- Amounts must never be rounded, even when they have more than 28 digits.
- `k` is an integer of at least 0.
- Invalid input raises `ValueError`.

## Variants

The source describes no variant. It does say that a candidate should ask about data size, time precision, streaming and partial fills. Variants 1 and 4 come from the last two points. Variants 2 and 3 were written for this bank.

1. **Live feed:** Trades arrive one at a time. `TopTradeTracker(k=10, rank_by="notional")` has `add(trade)` and `top()`, and `top()` can be called after any trade.
2. **Other ranking amounts:** `top_trades(trades, k, rank_by)` accepts `"notional"`, `"quantity"` or `"price"`, which are the constants `BY_NOTIONAL`, `BY_QUANTITY` and `BY_PRICE`. A larger amount is better in every case, and the tie rule stays the same.
3. **Many files:** Each file was processed on its own with at least the same `k` and the same ranking. `combine_top_trades(parts, k=10, rank_by="notional")` turns the separate `TopTrades` results into the overall result.
4. **Partial fills:** An order can be filled in several pieces, so one id can appear on several lines. `parse_fills(lines)` parses such a file. `top_orders(fills, k=10)` returns `TopOrders(buys, sells)`, which ranks orders by total notional. Each entry is an `OrderTotal(order_id, symbol, side, first_timestamp, quantity, notional)`.

## Follow-ups

Follow-ups 1, 2 and 6 come from the source material. It warns against floats, it describes the resume part, and it reports timestamps that differ slightly between records. The rest were written for this bank.

1. Why should you not add up money in floats, and what do you use?
2. The same round spent 30 minutes on resume details. How do you prepare for that part?
3. How does your method compare with sorting everything, and when would you choose another method?
4. How would you support trades that are cancelled or corrected later?
5. How would you report the top 10 of the last five minutes?
6. Two systems stamp the same event with slightly different times. Does that affect your tie rule?
7. The trades use several currencies. What changes?
8. Why did you split the code into these classes and functions?

## Assumptions

- **Meaning of top:** The source does not say what makes a trade a top trade. This bank uses the largest notional for both sides. Variant 2 covers the other natural readings.
- **Record fields:** The source does not list the fields for this problem. This bank uses the fields that the other problem in the same report uses.
- **Tie rule:** Equal amounts are ordered by earlier timestamp and then by smaller id. Ids are compared as text, so `t10` comes before `t2`. The result therefore does not depend on the input order.
- **Equal prices:** `15`, `15.0` and `15.00` are the same price.
- **Fewer than k trades:** The result holds all trades of that side. An empty side gives an empty list.
- **k of zero:** Both lists are empty. A negative, boolean or non-integer `k` raises `ValueError`.
- **Zero values:** A price of zero is valid and gives a notional of zero. A quantity of zero is invalid.
- **Side text:** Only the exact words `BUY` and `SELL` are accepted. Symbols and ids are case-sensitive.
- **Digits:** Only the ten ASCII digits are accepted. Leading zeros are allowed. A decimal point needs a digit on both sides.
- **Bad lines:** The first bad line stops the parse with an error. Nothing is skipped silently.
- **Repeated ids:** `parse_trades` rejects them. `top_trades` and `TopTradeTracker` trust that ids are unique. `combine_top_trades` rejects an id that appears in two parts.
- **Partial fills:** The time of an order is its earliest fill. Fills of one id must agree on symbol and side, or `ValueError` is raised.
- **Direct construction:** `Trade(...)` applies the same rules to its values, with one exception. It requires `trade_id` and `symbol` to be non-empty strings, but it does not check them for whitespace. It refuses a float or an integer as the price, because the type must be `Decimal`.
- **Extreme lengths:** An amount that needs more than 1000 significant digits raises `decimal.Inexact` in this bank's code. No amount is rounded silently.
- **One currency, one thread:** All prices use one currency, and one thread uses each object.
