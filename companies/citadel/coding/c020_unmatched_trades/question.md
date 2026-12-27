# c020: Find trades with no matching counterpart

**Metadata:** kind: coding | topic: two pointers and sliding window | roles: SWE | level: experienced hire, tagged with a Bachelor's degree | round: Citadel Securities technical round 1, 60 min | reported: Sep 2026 | mentions: 1

**Source:** a reported Citadel interview (Sep 2026). The candidate gave only a short summary: receive trade data and return the buys and sells that do not pair up. The candidate said that the timestamps were not exact, so matching needed a time tolerance. The round was about reading a data set and designing clean code, and the algorithm was not the hard part. The source page then built the detailed rules, limits and first example around that summary. The exact rules of the real interview are not confirmed.

## Problem

You receive a batch of trade records. Some are buys and some are sells. Each record should have a counterpart on the other side. Report the records that have none. Operations teams call these records breaks.

A record has six fields:

| Field | Meaning |
|---|---|
| `id` | unique string without spaces |
| `timestamp` | integer, in microseconds |
| `symbol` | ticker |
| `side` | `BUY` or `SELL` |
| `quantity` | integer number of units filled |
| `price` | decimal number written as a string |

Two records may be paired when all of these conditions hold:

- One is a buy and the other is a sell.
- Their symbols, quantities and prices are equal.
- Their timestamps are at most `tolerance` microseconds apart.

A record belongs to at most one pair, and a pair uses up both records completely. Return the ids of all records without a pair, in the order of the input.

**Input:** The first line holds `n tolerance`. Each of the next `n` lines holds `id timestamp symbol side quantity price`.

**Output:** One line with the unpaired ids, separated by spaces. Print an empty line when every record has a pair.

In Python, a record is the named tuple `Trade(trade_id, timestamp, symbol, side, quantity, price)`. Write these functions:

- `unmatched_trade_ids(trades, tolerance)` returns the list of unpaired ids.
- `parse_trades(text)` returns the pair `(trades, tolerance)`. It keeps each price string as it was written.
- `normalize_price(price)` returns the shortest spelling of the same amount, so `0400.00` gives `400` and `0.50` gives `0.5`.
- `reconcile_text(text)` returns the output line without a newline at the end.

Some inputs allow several pairings, and these can leave different ids over. The source does not say which one to use. Ask about it. The bank's rule is under Assumptions.

## Examples

Example 1 comes from the source. Examples 2 and 3 are mine.

**Example 1:**

```text
5 1000
t1 1000000 AAPL BUY 100 175.25
t2 1000500 AAPL SELL 100 175.25
t3 2000000 MSFT BUY 50 400.00
t4 2002000 MSFT SELL 50 400.00
t5 3000000 AAPL BUY 10 176.00

output: t3 t4 t5
```

The records `t1` and `t2` are 500 apart, so they pair. The records `t3` and `t4` are 2000 apart, which is too far. Nothing else has the symbol, quantity and price of `t5`.

**Example 2:**

```text
3 5
a 0 X BUY 1 10
b 4 X BUY 1 10.0
c 5 X SELL 1 10.00

output: b
```

Both buys could pair with `c`. The gap between `a` and `c` is exactly 5, and that is allowed. The older buy has priority under the bank's rule.

**Example 3:**

```text
4 6
a 6 X BUY 7 0.5
b 0 X BUY 7 0.50
c 12 X SELL 7 00.5
d 5 X SELL 7 0.500

output: (an empty line)
```

## Constraints

- $1 \le n \le 200000$
- $0 \le$ `tolerance` $\le 10^{12}$
- $0 \le$ `timestamp` $\le 10^{18}$
- $1 \le$ `quantity` $\le 10^9$
- `price` is not negative. Prices must not be compared as binary floating point numbers.
- Partial fills are out of scope in the base problem.
- The records may arrive in any time order.

## Variants

The source describes no second version. Its candidate advises asking about partial fills and streaming data before coding, so I wrote one variant for each.

1. **Partial fills (mine):** Quantities no longer need to be equal, and one record may trade against several records of the other side. Return `(id, open quantity)` for every record that is not completely filled, in input order. In Python this is `unfilled_quantities(trades, tolerance)`.

   **Example 4 (mine):** With tolerance 5, one symbol and one price, the records are `a` (time 0, BUY 100), `b` (time 2, SELL 60), `c` (time 3, SELL 30) and `d` (time 20, SELL 10). The result is `[("a", 10), ("d", 10)]`.

2. **Live stream (mine):** Records arrive one at a time in timestamp order. Report each break as soon as the arrivals prove it. In Python this is the class `StreamingReconciler(tolerance)`. The method `add(trade)` returns the ids that this arrival proves unpaired, and `finish()` returns the ids that are still open.

   **Example 5 (mine):** With tolerance 5 and equal quantities and prices, the arrivals are `a` (time 0, X, BUY), `b` (time 4, X, BUY), `c` (time 5, X, SELL), `d` (time 9, Y, BUY) and `e` (time 10, Z, BUY). The first four calls return nothing. The fifth call returns `["b"]`, and `finish()` returns `["d", "e"]`.

The source also lists a coding title about reconciling buys and sells that do not match. Only the title was available, and it appears to be this problem.

## Follow-ups

The report says that behavioral and system design follow-ups came after the code, but it gives no details. It does say that the round tested object design, separation of responsibilities and boundary cases.

1. Why should money not be added or compared as floating point? This one comes from the discussion under the report.

The rest are mine, for practice.

2. Which questions do you ask before you write code?
3. How do you split the code into parts with one responsibility each?
4. The file does not fit in memory. What do you do?
5. Prices may now differ by one tick. Does the method still work?
6. How do you choose the tolerance, and what if one system's clock is always 3 ms late?
7. Design a reconciliation service for the whole firm.

## Assumptions

- **Which records stay unpaired:** The pairing has as many pairs as possible. When there is a choice of who is left over, older records have priority within each side. Older means a smaller timestamp, and then an earlier input row.
- **Touching:** A gap equal to `tolerance` is allowed. With tolerance 0, the timestamps must be equal.
- **Who comes first:** The buy may come before or after the sell.
- **Equal prices:** Prices are equal when their amounts are equal, so `400`, `400.0` and `0400.00` are the same.
- **Price format:** A price has at least one digit, optionally followed by a point and at least one more digit. A sign, an exponent, a comma, `.5` and `5.` raise `ValueError`. Only the digits 0 to 9 count.
- **Symbols and sides:** Both are case sensitive. A side other than `BUY` or `SELL` raises `ValueError`.
- **Bad values:** A negative timestamp, a quantity below 1, a negative tolerance and a repeated id raise `ValueError`. So does an id or symbol that is empty or contains whitespace. The code does not enforce the upper limits.
- **Text input:** Blank lines are ignored. A row count that differs from `n` raises `ValueError`. An empty batch is accepted and gives an empty result.
- **Partial fills:** The total matched quantity is as large as possible, with the same priority for older records.
- **Stream order:** Timestamps never go backward, and a step backward raises `ValueError`. Equal timestamps count as older in arrival order. A break is reported by the first arrival that is more than `tolerance` later than it.
- **Stream ids:** The class rejects an id that is still open. It does not remember closed ids, because that memory would grow without a limit. The check comes first, so an id is rejected even when the same arrival would have closed the older record.
- **Stream errors and end:** A rejected record changes nothing. After `finish()`, a second `finish()` returns an empty list and `add` raises `ValueError`.
