# k005: Consume crypto order messages and report order status

**Metadata:** Kind: coding. Topic: arrays, hashing and prefix sums. Roles: SWE. Level: a candidate with a master's degree. Round: coding round, from a report titled as a tech phone screen, and also a recurring onsite question. Difficulty: not tagged, but described as simple and long. Reported month: Dec 2025 (interview held Apr to Jun 2025), and again in a May 2026 guide. Mentions: 3.

**Source:** a reported Coinbase interview (Dec 2025). The full question was available. Its hint and its test cases were not.

## Problem

An exchange publishes a message to a Kafka topic each time a customer places an order and each time some or all of an order is executed. Write the service that reads these messages, stores the orders in memory, and reports on any order by id. No real Kafka or database is needed. The lines arrive as input, and any in-memory structure may hold the orders.

One message is one text line with five fields:

```
orderId, operation, symbol, quantity, orderType
```

- `operation` is `BUY` or `SELL`.
- `symbol` names the asset, such as `BTC`.
- `orderType` says what happened. A `NEW` line places an order for `quantity` units. A `FILLED` line says that `quantity` more units were executed.

An order moves through three states:

- `NEW`: nothing has been executed.
- `IN_PROGRESS`: part of the quantity has been executed.
- `COMPLETED`: the whole quantity has been executed.

**Part 1:** Write a class `OrderConsumer` with these methods:

- `consume_messages(lines)` processes the lines in order. The source calls it `consumeMessages`. Ours returns one outcome for each line. It raises `ValueError` when `lines` is a single string.
- `get_order_status(order_id)` returns the status. The source calls it `getOrderStatus`.
- `get_order(order_id)` returns the stored details of the order, or `None`. The details are the named tuple `OrderView(order_id, operation, symbol, total, filled, status)`.

The function `parse_message(line)` is also ours. It returns the named tuple `Message(order_id, operation, symbol, quantity, order_type)` with an exact `Decimal` quantity.

**Part 2:** Support a third order type, `CANCEL`. A cancel is allowed only while no part of the order has been executed. The reported candidate wrote a class with functions such as fill, cancel and get_status.

`consume(line)` processes one line and returns its outcome. A line that changes an order returns `APPLIED`. The other outcomes (the source does not define any) are listed under Assumptions. Each outcome and status is a module constant whose value is its own name. In an interview you would agree on them aloud.

## Examples

**Example 1 (from the source):** The input lines are these.

```
1234, BUY, BTC, 10, NEW
1234, BUY, BTC, 5, FILLED
1234, BUY, BTC, 3, FILLED
1234, BUY, BTC, 2, FILLED
5678, SELL, BTC, 20, NEW
5678, SELL, BTC, 10, FILLED
5678, SELL, BTC, 10, FILLED
0000, BUY, BTC, 10, NEW
1111, BUY, BTC, 10, NEW
1111, BUY, BTC, 5, FILLED
```

| Call | Result |
|---|---|
| `get_order_status("1234")` | `COMPLETED` |
| `get_order_status("5678")` | `COMPLETED` |
| `get_order_status("0000")` | `NEW` |
| `get_order_status("1111")` | `IN_PROGRESS` |

**Example 2 (input from the source):** The source marks the first cancel as not allowed and the second one as allowed. It shows no output lines, so the two statuses were written for this bank.

```
1234, BUY, BTC, 10, NEW
1234, BUY, BTC, 5, FILLED
1234, BUY, BTC, 3, FILLED
1234, BUY, BTC, 10, CANCEL
5678, SELL, BTC, 20, NEW
5678, SELL, BTC, 20, CANCEL
```

| Call | Result |
|---|---|
| `get_order_status("1234")` | `IN_PROGRESS` |
| `get_order_status("5678")` | `CANCELED` |

**Example 3 (added for practice):** An order for `0.3` receives fills of `0.1` and `0.2`. Its status is `COMPLETED`.

## Constraints

- The source gives a limit of 4 seconds for Python 3 and 2 GB of memory. It gives no input size.
- A quantity is positive and has at most 18 digits before the decimal point and 18 after it. This bound was written for this bank.

## Variants

1. **Cancel:** This is Part 2 above, and it comes from the source.
2. **Idempotency key:** The guide lists an idempotency key among the keywords of this problem and gives no details. In our version, `KeyedOrderConsumer` reads lines with a sixth field, such as `1234, BUY, BTC, 5, FILLED, m-17`. A line that is delivered twice must count once. `parse_keyed_message(line)` returns the key and the `Message`.
3. **Pause and resume:** A related question, k007, adds actions that pause and resume an order. It has its own entry.

## Follow-ups

1. What would you consider before you deploy this to production? (from the source)
2. How would you page through the stored data, and how do offset and cursor pagination compare? (from the source) The interviewer confirmed that this was the intended topic. The candidate then wrote code for a separate set of transaction records, which is k001. Here, write `list_orders(limit, cursor)` for the stored orders, newest first.
3. What happens when a fill arrives before its `NEW` line? (added for practice)
4. How would you run several consumers at once? (added for practice)
5. How long do you keep the idempotency keys? (added for practice)

## Assumptions

- **Order ids:** An id is a string. `0000` and `0` are different orders. A lookup with a value that is not a string raises `ValueError`.
- **The word TRUE:** The source shows one format line that ends in `TRUE`, and it never explains the word. Every sample line ends in an order type, so we treat `TRUE` as malformed.
- **Notes in the samples:** Some source lines carry a trailing `//` note for the reader. We treat the notes as page annotations and leave them out of the data.
- **Parsing:** Spaces around a field are ignored. Words are matched in upper case only. `parse_message` raises `ValueError` for a malformed line. `consume` returns `MALFORMED` for that line and the stream continues.
- **Quantities:** A quantity uses the ten ASCII digits and may have a decimal part. Zero, signs and exponents are malformed. Sums are exact.
- **Exact fill:** Fills that sum to exactly the total complete the order. A fill that would pass the total is refused whole with `OVERFILL`, and the order keeps its old state.
- **Unknown order:** A `FILLED` or `CANCEL` line for an unknown id returns `UNKNOWN_ORDER` and stores nothing.
- **Second NEW line:** It returns `ORDER_EXISTS` and changes nothing, even when the first order was canceled.
- **Mismatch:** A later line must repeat the operation and the symbol of its order. A `CANCEL` line must repeat the original quantity, as both source samples do. Otherwise the outcome is `MISMATCH`. This check comes before the checks for a canceled or filled order, so a wrong field always gives `MISMATCH`.
- **Canceled orders:** We keep the order with the status `CANCELED`, which is final. A later fill or cancel returns `ORDER_CANCELED`.
- **Refused cancel:** A cancel after any fill returns `CANCEL_REFUSED`, and the status does not change.
- **Missing order:** `get_order_status` returns `NOT_FOUND` for an unknown id.
- **Without keys:** Two equal `FILLED` lines are two real fills, because the source sample for order 5678 contains exactly that case.
- **With keys:** A repeated key with equal order fields returns `DUPLICATE`, and one with different fields returns `KEY_CONFLICT`. Only an applied line uses up its key.
- **Paging:** Orders are numbered 1, 2, 3 and so on as they are placed. A page holds the orders whose number is below the cursor. The next cursor is `None` when no older order remains. A cursor of `None` starts at the newest order. Any other cursor and every limit must be a positive integer, or `list_orders` raises `ValueError`.
