# a199: Order matching engine for buy and sell orders

**Metadata:** Kind: coding. Topic: heaps, top-k, intervals and sweep line. Roles: software engineer (from the title of the linked post). Level: not stated. Round: phone screen (from the same title). Difficulty: not tagged. Reported month: Dec 2026. Mentions: 1.

**Source:** a reported Amazon interview (Dec 2026). The question page says that the original report only linked the problem. The page filled in the rules, formats, limits and example from a common version. Treat all of them as unconfirmed, and confirm them with the interviewer.

## Problem

Design and implement a small engine that matches buy orders with sell orders for one product.

Each order has a side (`BUY` or `SELL`), a price and a quantity. Orders are numbered 1, 2, 3 and so on as they arrive. An order that still has quantity left and waits for a partner is a resting order.

A new order first trades against resting orders on the other side:

- A buy order can trade with a sell order whose price is at most the buy price. The cheapest sell order goes first.
- A sell order can trade with a buy order whose price is at least the sell price. The highest buy order goes first.
- Among resting orders with the same price, the one that arrived first goes first.

A trade happens at the price of the resting order. Its quantity is the smaller of the two quantities that are still open. The new order keeps trading while it has quantity left and a partner qualifies. Whatever is left of it then rests.

**Input:** The first line holds `n`, the number of orders. Each of the next `n` lines holds `SIDE price qty`.

**Output:** One line `buy_id sell_id price qty` per trade, in the order in which the trades happen. The output is `NO TRADES` when there is none.

The Python entry points are:

- `solve(text)` takes the whole input as one string and returns the output as one string with no trailing newline.
- `match_orders(orders)` takes a list of `(side, price, quantity)` tuples and returns a list of `(buy_id, sell_id, price, quantity)` tuples.

## Examples

**Example 1 (from the source):**

```
Input        Output
3            2 1 10 3
SELL 10 5    3 1 10 2
BUY 10 3
BUY 11 5
```

Order 3 still has quantity 3 after these trades, so it rests as a buy at 11.

**Example 2 (ours):** One sell order trades with three buy orders.

```
Input        Output
4            2 4 10 2
BUY 9 4      3 4 10 5
BUY 10 2     1 4 9 1
BUY 10 5
SELL 9 8
```

**Example 3 (ours):** The prices do not cross.

```
Input        Output
2            NO TRADES
SELL 12 1
BUY 11 1
```

## Constraints

These limits come from the filled-in version on the page.

- $1 \le n \le 10^5$
- $1 \le price, qty \le 10^9$

## Variants

The source shows no variants. Both are ours, and they suit the object-design tag on the page.

1. **Engine object with cancel:** Build a class `MatchingEngine` with these members.
   - `submit(side, price, quantity)` accepts one order and returns the list of `Trade(buy_id, sell_id, price, quantity)` that it causes.
   - `cancel(order_id)` removes a resting order. It returns `True`, or `False` when that order is not resting.
   - `open_quantity(order_id)` returns the quantity still resting, or 0.
   - `best_bid()` and `best_ask()` return the highest resting buy price and the lowest resting sell price, or `None`.
   - `last_order_id` is the number of the latest accepted order, or 0 before the first one.
2. **Orders that never rest:** Add `submit_immediate(side, price, quantity)` and `submit_market(side, quantity)`. An immediate order trades what it can within its price and drops the rest. A market order has no price limit and drops what it cannot fill.

**Variant example (ours):**

| Call | Result |
|---|---|
| `submit("SELL", 101, 5)` | `[]` |
| `submit("SELL", 100, 4)` | `[]` |
| `submit_immediate("BUY", 100, 6)` | `[(3, 2, 100, 4)]` |
| `best_bid()`, `best_ask()` | `None`, `101` |
| `cancel(1)` | `True` |
| `submit_market("BUY", 1)` | `[]` |
| `last_order_id` | `4` |

## Follow-ups

The source shows no follow-ups. All of these are ours.

1. How do you cancel a resting order?
2. A trader changes the price or quantity of a resting order. What happens to its place in line?
3. How would you add a fill-or-kill order, which fills completely or does nothing?
4. How would you handle many products?
5. How would you make the engine safe when many threads send orders?
6. How would you recover the resting orders after a crash?
7. How would you stop a trader from trading with himself or herself?

## Assumptions

The source states the matching rules. These choices are ours and settle what it leaves open.

- **Touching prices:** Equal buy and sell prices do trade.
- **Priority:** A better price goes first, and then the smaller order number. A partly filled resting order keeps its place.
- **Order numbers:** The engine assigns them. Every accepted order gets the next number, including immediate and market orders. A refused order uses no number.
- **Bad values:** The side must be exactly `BUY` or `SELL`. The price and the quantity must be integers from 1 to $10^9$. Booleans and floats are refused. A bad value raises `ValueError` and changes nothing.
- **Bad text:** `solve` raises `ValueError` for an empty input, a line without exactly three fields, or a line count that differs from `n`. Numbers use only the ten ASCII digits. Blank lines and extra spaces are ignored.
- **Zero orders:** The source limit starts at 1. We still accept `n = 0` and return `NO TRADES`, and `match_orders([])` returns `[]`.
- **Cancel:** An unknown, filled, already canceled or non-integer order number returns `False`.
- **Trade list:** A new order makes at most one trade with each resting order.
- **Owners:** Orders carry no owner, so the base engine does not block self-trades.
- **Threads:** The engine serves one product and one thread.
