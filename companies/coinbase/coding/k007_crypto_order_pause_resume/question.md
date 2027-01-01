# k007: Crypto order system with pause, resume and cancel

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** untagged | **Roles:** untagged, treated as SWE | **Level:** untagged | **Round:** untagged, listed under general coding | **Reported:** May 2026 | **Mentions:** 2

**Source:** a reported Coinbase interview (May 2026). Only a title and a few keywords were available. They say that a crypto order can be paused, resumed and canceled, that the order follows a state machine, and that the candidate parses the input and writes the test cases. The line format, the signatures, the status rules, the reason names, the limits and every example below were written for this bank.

## Problem

Build an in-memory order system for a crypto exchange. A user can place an order, pause it, resume it and cancel it. Each action is legal only in some statuses. You parse the input yourself, and you write your own tests.

Each input line is one action. Its fields are separated by commas, and spaces around a field do not matter.

| Line | Meaning |
|---|---|
| `PLACE,<id>,<side>,<symbol>,<quantity>` | Create an order. The side is `BUY` or `SELL`. |
| `PAUSE,<id>` | Stop the order for now. |
| `RESUME,<id>` | Continue a paused order. |
| `CANCEL,<id>` | End the order for good. |

These are the legal moves:

| Status | `PAUSE` | `RESUME` | `CANCEL` |
|---|---|---|---|
| `NEW` | `PAUSED` | illegal | `CANCELED` |
| `PAUSED` | illegal | `NEW` | `CANCELED` |
| `CANCELED` | illegal | illegal | illegal |

An accepted line gives the reply `OK <id> <new status>`. A rejected line changes nothing and gives `ERROR <id> <reason>`. When several reasons fit, report the first one in this list:

1. `UNKNOWN_ACTION`: the first field is not an action. The id prints as `-`.
2. `MALFORMED`: the number of fields is wrong, or the id or the symbol is empty or contains whitespace. The id prints as `-`.
3. `INVALID_SIDE`: the side is not `BUY` or `SELL`.
4. `INVALID_QUANTITY`: the quantity is not a positive decimal number in the allowed format.
5. `DUPLICATE_ORDER`: `PLACE` uses an id that already exists.
6. `UNKNOWN_ORDER`: another action uses an id that does not exist.
7. `INVALID_TRANSITION`: the action is illegal in the current status.

Write these parts:

- `parse_line(line) -> tuple[str, ...]` returns the clean fields. It raises `ValueError` with reason 1 or 2 as its message.
- `OrderSystem()` holds the orders.
- `place(order_id, side, symbol, quantity)`, `pause(order_id)`, `resume(order_id)` and `cancel(order_id)` return the new status. They take text arguments, and they raise `ValueError` with the reason as its message. Of these four, only `place` checks the shape of the id and the symbol. The other three report a badly shaped id as `UNKNOWN_ORDER`, because no order can have it.
- `status(order_id) -> str` returns the current status, or raises `ValueError("UNKNOWN_ORDER")`.
- `apply(line) -> str` runs one line and returns its reply.
- `run_lines(lines) -> list[str]` runs all lines on a new system and skips blank lines.

## Examples

The source shows no worked examples. These were written for this bank.

**Example 1:** a full life cycle

```text
PLACE,1234,BUY,BTC,10   -> OK 1234 NEW
PAUSE,1234              -> OK 1234 PAUSED
RESUME,1234             -> OK 1234 NEW
CANCEL,1234             -> OK 1234 CANCELED
RESUME,1234             -> ERROR 1234 INVALID_TRANSITION
```

**Example 2:** illegal actions and a paused order that is canceled

```text
PLACE,0000,SELL,ETH,0.5 -> OK 0000 NEW
RESUME,0000             -> ERROR 0000 INVALID_TRANSITION
PAUSE,0000              -> OK 0000 PAUSED
PAUSE,0000              -> ERROR 0000 INVALID_TRANSITION
CANCEL,0000             -> OK 0000 CANCELED
CANCEL,0000             -> ERROR 0000 INVALID_TRANSITION
PAUSE,0                 -> ERROR 0 UNKNOWN_ORDER
```

**Example 3:** bad input

```text
PLACE,7,BUY,BTC         -> ERROR - MALFORMED
PLACE,7,HOLD,BTC,1      -> ERROR 7 INVALID_SIDE
PLACE,7,BUY,BTC,0       -> ERROR 7 INVALID_QUANTITY
STOP,7                  -> ERROR - UNKNOWN_ACTION
PLACE,7,BUY,BTC,1       -> OK 7 NEW
PLACE,7,SELL,ETH,2      -> ERROR 7 DUPLICATE_ORDER
```

## Constraints

The source states no limits. These were written for this bank.

- There are up to 200,000 lines.
- A quantity has 1 to 10 digits, and then an optional point with 1 to 18 digits. Only the ten ASCII digits count.
- The lines arrive in order, and one thread handles them.

## Variants

The source describes no variants. It does list a sibling question about order messages with fills and cancel, which is k005 in this bank. The two entries share one sample report, so an interviewer may move from one to the other. Variant 1 joins them, and variants 2 and 3 are practice extensions.

1. **Fills:** `OrderSystem(fills=True)` also accepts `FILL,<id>,<quantity>`, and `fill(order_id, quantity)` does the same. The order is `IN_PROGRESS` after a partial fill and `COMPLETED` when nothing is left. A paused order cannot be filled. `RESUME` brings back `NEW` or `IN_PROGRESS`, whichever is true. A fill above the open quantity gives `QUANTITY_TOO_LARGE`, which comes last in the list of reasons. `CANCEL` is illegal once any part is filled. With `cancel_partial=True`, it cancels the part that is left. `remaining(order_id) -> Decimal` returns the open quantity.

   **Example 4:** fills on one order

   ```text
   PLACE,1,BUY,BTC,10   -> OK 1 NEW
   FILL,1,4             -> OK 1 IN_PROGRESS
   PAUSE,1              -> OK 1 PAUSED
   FILL,1,1             -> ERROR 1 INVALID_TRANSITION
   CANCEL,1             -> ERROR 1 INVALID_TRANSITION
   RESUME,1             -> OK 1 IN_PROGRESS
   FILL,1,7             -> ERROR 1 QUANTITY_TOO_LARGE
   FILL,1,6             -> OK 1 COMPLETED
   PAUSE,1              -> ERROR 1 INVALID_TRANSITION
   ```

2. **Retried requests:** `apply_once(request_id, line) -> str` runs a line once for each request id. A repeat returns the first reply and changes nothing. The same id with different fields returns `ERROR - REQUEST_ID_REUSED`.

3. **One action for a whole symbol:** `apply_to_symbol(action, symbol) -> list[str]` pauses, resumes or cancels every order of that symbol that allows the action. It returns the changed ids in placement order.

   **Example 5:** `b` and `a` are BTC orders placed in that order, and `a` is already paused. Pausing BTC returns `["b"]`. Resuming BTC then returns `["b", "a"]`.

## Follow-ups

The source reports no follow-ups. These were written for this bank.

1. What must change before this runs in production?
2. A user cancels while the exchange is matching the same order. What should happen?
3. Two threads act on the same order. How do you keep it correct?
4. The exchange halts BTC trading and later lifts the halt. Is variant 3 the right tool?
5. The messages can arrive out of order. How do you handle that?
6. Support asks how an order reached its status. What do you store?
7. Which tests would you write first?

## Assumptions

- **Statuses:** An order that is not paused, canceled or filled is `NEW`. The name matches the sibling question k005.
- **Paused orders:** A paused order can be canceled, and it cannot be filled.
- **Repeated actions:** A second `PAUSE`, `RESUME` or `CANCEL` is illegal. Variant 2 handles true retries.
- **Illegal actions:** They produce a reply, they change nothing, and the run continues.
- **Final statuses:** `CANCELED` and `COMPLETED` accept no action.
- **Reused order ids:** An id stays taken after its order is canceled or completed.
- **Ids:** Ids are text, so `0000` and `0` are different orders. They contain no comma and no whitespace.
- **Letter case:** Actions, sides, symbols and ids are case-sensitive.
- **Exact fills:** A fill equal to the open quantity completes the order. A larger fill is rejected whole, and no part of it counts.
- **Zero:** A quantity of zero is invalid for `PLACE` and for `FILL`.
- **Quantity text:** Leading zeros are fine. Signs, exponents, `1.` and `.5` are invalid.
- **Fills switched off:** Every line that starts with `FILL` gives `ERROR - UNKNOWN_ACTION`, as for any other unknown action. The method `fill` raises the same reason. `parse_line` does not know the setting, so it accepts a `FILL` line in the right shape.
- **Canceled orders:** `remaining` returns 0 for them.
- **Repeated requests:** The first reply is kept even when it was a rejection. Spaces around fields do not make two lines different. A bad request id raises `ValueError("MALFORMED")`.
- **Symbol actions:** Orders that do not allow the action are skipped. An unknown symbol gives an empty list. Any action except the three named ones raises `ValueError("UNKNOWN_ACTION")`.
