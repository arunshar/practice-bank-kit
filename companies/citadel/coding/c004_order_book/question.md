# c004: Limit order book for one symbol

**Metadata:** Kind: coding. Topic: trading data structures. Roles: SWE, and Python quant developer on EQR. Level: not stated. Round: phone screen, and onsite round 1 for HFT in Singapore, 60 minutes. One first-round version runs 45 minutes on CoderPad. Difficulty: medium. Reported month: Jul 2026. Mentions: 3 related discussions.

**Source:** a reported Citadel interview (Jul 2026). The full question page was available. It gave the operations and the variants, but no sample input.

## Problem

Build an order book for a single symbol. A buy order (a bid) states the most that a trader will pay. A sell order (an ask) states the least that a trader will accept. An order that waits in the book is called a resting order.

The interviewer opens with "What APIs do you need?" and expects you to lead. Name four to six methods in about a minute, and then write them. The onsite version is reported to grade this step.

The reports agree on this core, which the class `OrderBook` must provide:

- `add_order(side, price, quantity, order_id)` puts a limit order into the book. The side is `BUY = "buy"` or `SELL = "sell"`.
- `cancel_order(order_id)` removes a resting order. It returns `True`, or `False` when no such order is resting.
- `best_bid()` returns the highest resting buy price, and `best_ask()` returns the lowest resting sell price. Each returns `None` when its side is empty.
- `top_of_book_volume()` returns the pair (total quantity at the best bid, total quantity at the best ask). An empty side counts as 0.

In the base problem the book never trades. At least one round left matching out on purpose, so that the talk could stay on storage layout and complexity. Be ready to state the cost of every method.

## Examples

The source shows no examples. All three examples below are ours.

**Example 1:** This one uses the base `OrderBook`.

| Call | Result |
|---|---|
| `add_order("buy", 100, 10, 1)` | |
| `add_order("buy", 101, 5, 2)` | |
| `add_order("buy", 101, 7, 3)` | |
| `add_order("sell", 103, 4, 4)` | |
| `add_order("sell", 105, 9, 5)` | |
| `best_bid()`, `best_ask()` | `101`, `103` |
| `top_of_book_volume()` | `(12, 4)` |
| `cancel_order(2)` | `True` |
| `top_of_book_volume()` | `(7, 4)` |
| `cancel_order(3)` | `True` |
| `best_bid()`, `top_of_book_volume()` | `100`, `(10, 4)` |
| `cancel_order(3)` | `False` |

**Example 2:** This one uses `MatchingEngine()` from Variant 2. A trade is written as (maker, taker, price, quantity).

| Call | Result |
|---|---|
| `add_order("sell", 101, 5, 1)` | `[]` |
| `add_order("sell", 100, 4, 2)` | `[]` |
| `add_order("sell", 100, 6, 3)` | `[]` |
| `add_order("buy", 100, 7, 4)` | `[(2, 4, 100, 4), (3, 4, 100, 3)]` |
| `best_bid()`, `best_ask()`, `top_of_book_volume()` | `None`, `100`, `(0, 3)` |
| `add_order("buy", 102, 10, 5)` | `[(3, 5, 100, 3), (1, 5, 101, 5)]` |
| `best_bid()`, `best_ask()`, `top_of_book_volume()` | `102`, `None`, `(2, 0)` |

**Example 3:** This one uses Variant 3. Sell orders 1, 2 and 3 rest at price 100 with quantities 50, 30 and 17. A buy order for 60 at price 100 arrives.

| `fifo_percent` | Order 1 | Order 2 | Order 3 |
|---|---|---|---|
| 100 | 50 | 10 | 0 |
| 0 | 32 | 18 | 10 |
| 40 | 38 | 14 | 8 |

## Constraints

The source states no limits. We use these:

- A price is a positive integer number of ticks, where a tick is the smallest price step.
- A quantity is a positive integer, and an order id is a non-negative integer.
- The number of orders and the number of distinct prices can each reach about 100,000, so a full rescan on each query is too slow.
- The class serves one symbol and one thread.

## Variants

1. **Known price range (ours, based on follow-up 2):** `BoundedOrderBook(min_price, max_price)` has the same methods and the same results as `OrderBook`. Every price lies in the closed range from `min_price` to `max_price`, and any other price raises `ValueError`.
2. **Matching engine (source):** The 45-minute CoderPad version asks for matching. The prompt is short, so agree on the rules before you write code. Here `MatchingEngine().add_order(...)` trades the incoming order against the other side, rests what is left, and returns a list of `Trade(maker_id, taker_id, price, quantity)`. The other methods stay the same.
3. **Other matching policies (source, as a follow-up):** `MatchingEngine(fifo_percent=p)` shares each price level in a different way. With `p = 100` the oldest order fills first, which is the default. With `p = 0` the fill is pro-rata, so each order gets a share in proportion to its size. A value in between is a hybrid.

## Follow-ups

1. What APIs do you need? (source, the opening question)
2. Compare `std::map`, `std::unordered_map` and a flat array indexed by price tick. (source)
3. How would you support pro-rata or hybrid matching in place of price-time priority? (source)
4. How would you change the price or the quantity of a resting order? (ours)
5. How would you add market orders, immediate-or-cancel orders and fill-or-kill orders? (ours)
6. How would you make the book safe and fast when many threads send orders? (ours)

## Assumptions

- **Return values:** `OrderBook.add_order` returns `None`. A cancel of an unknown, filled or already canceled id returns `False`, because a cancel can race with a fill in normal trading. A value that is not an integer, such as `True`, is never a resting id, so it also returns `False`.
- **Bad input:** A wrong side, a price or quantity that is not a positive integer, or an id that is not a non-negative integer raises `ValueError`. Booleans and floats are refused. A refused order changes nothing and trades nothing.
- **Duplicate ids:** An id that is resting now raises `ValueError`, on either side. An id may be used again after its order has left the book.
- **Crossed book:** `OrderBook` does not match, so a bid may rest at or above the best ask. Both prices are reported as they are.
- **Touching prices:** In `MatchingEngine`, a buy trades when its price is greater than or equal to the best ask. A sell trades when its price is less than or equal to the best bid. An equal price does trade.
- **Trade price:** Each trade happens at the resting order's price.
- **Priority:** A better price goes first. Within a price, the order that arrived first goes first. A partly filled resting order keeps its place.
- **Trade list:** An incoming order makes at most one trade with each resting order. Trades are listed from the best price outward, and from the oldest maker to the newest within a price.
- **Policy arithmetic:** Let $V$ be the volume at the level and let $T$ be the smaller of $V$ and the incoming quantity. First, $\lfloor T p / 100 \rfloor$ lots go to the oldest orders in turn. The other $R$ lots are split over the quantities that are still open, and each order gets its exact share rounded down. The lots lost to rounding go to the oldest orders in turn, up to what each still has open.
- **Policy range:** `fifo_percent` is an integer from 0 to 100, and anything else raises `ValueError`.
- **Bounded range:** `BoundedOrderBook` needs integers with `0 < min_price <= max_price`. Both ends are legal prices.
- **Self-trades:** Orders carry no owner, so the engine does not stop a trader from trading with himself or herself.
