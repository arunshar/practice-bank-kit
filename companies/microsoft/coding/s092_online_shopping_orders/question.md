# s092: Online shopping class design with order status transitions

- **Kind:** coding (object-oriented design with working code)
- **Topic:** arrays, hashing and prefix sums
- **Difficulty:** medium
- **Roles:** Software Engineer
- **Level:** not given for this prompt. The wider object-oriented design family also covers an SDE loop, Azure IC4, a Microsoft AI variant, and Senior or Principal loops.
- **Round:** phone screen for this prompt, 45 minutes. The family also appears as an onsite coding round.
- **Reported month:** Nov 2026
- **Mentions:** 1 (the family has 6 related discussions, which the source does not split by system)
- **Source:** a reported Microsoft interview (Nov 2026)

**What the source holds:** Only a one-line summary of this prompt was available. It names four parts, which are payment, inventory, ordering and order status transitions. It also says that a talk followed about how the answer would change as a system design question. The interface, the list of statuses, the rules, the limits and all the examples below are mine.

## Problem

Design the classes for a small online shop, and implement the main parts in memory. The interviewer expects running code, so a diagram alone is not enough.

The shop must cover four areas:

- **Inventory:** The shop knows how many units of each product it has. Two orders can never claim the same unit.
- **Ordering:** A customer orders one or more products. The order keeps the prices that were valid when it was placed.
- **Payment:** A customer can pay in different ways, and the shop will add more ways later. A payment can be declined.
- **Order status:** An order moves through fixed steps, and the shop refuses every step that is not allowed.

This file uses the following status rules.

| Status now | Event | Next status | Effect |
|---|---|---|---|
| PENDING | PAY | PAID | the total is charged |
| PENDING | CANCEL | CANCELLED | the held units become available |
| PAID | SHIP | SHIPPED | the units leave the warehouse |
| PAID | CANCEL | CANCELLED | the money is refunded and the held units become available |
| SHIPPED | DELIVER | DELIVERED | nothing else changes |
| DELIVERED | RETURN | RETURNED | the money is refunded and the units go back into stock |

Every other pair of status and event is refused with `InvalidTransition`.

**What to write:** Implement these parts. Money is a whole number of cents.

| Call | Result |
|---|---|
| `next_status(status, event)` | the next `OrderStatus`, or `InvalidTransition` |
| `Catalog(prices)` | current unit prices, with `price(sku)` and `set_price(sku, price)` |
| `Inventory()` | unit counts, with `add`, `hold`, `release` and `ship` on a map from product to quantity, plus `available(sku)` and `on_hand(sku)` |
| `PaymentMethod` | the common contract, with `charge(order_id, amount)` that returns a receipt and `refund(receipt)` |
| `Wallet(balance)`, `CreditCard(limit)` | two ways to pay, with public `balance` and `owed` amounts |
| `ShoppingService(catalog, inventory, clock)` | the shop itself |
| `place_order(customer_id, items)` | a new PENDING order that holds its units, or `OutOfStock` |
| `pay(order_id, method)` | the PAID order, or `PaymentDeclined` |
| `ship`, `deliver`, `cancel`, `return_order` (each takes `order_id`) | the order after the event |
| `get_order(order_id)` | the order as it is now |

The shop returns an order as a read-only `OrderView` with `order_id`, `customer_id`, `lines`, `total`, `status` and `history`. Each line is an `OrderLine(sku, quantity, unit_price)`. The history is a tuple of (status, time) pairs, with the oldest first.

## Examples

All examples are mine, because the source shows none. The catalog sells a pen for 150 cents and a book for 1200 cents. The stock at the start is 5 pens and 2 books.

**Example 1, a full life:** Ann has a wallet with 5000 cents.

| Time | Call | Status after | Pens available / on hand | Wallet |
|---|---|---|---|---|
| 0 | `place_order("ann", {"pen": 2, "book": 1})` | PENDING, order 1, total 1500 | 3 / 5 | 5000 |
| 10 | `pay(1, wallet)` | PAID | 3 / 5 | 3500 |
| 20 | `ship(1)` | SHIPPED | 3 / 3 | 3500 |
| 20 | `cancel(1)` | `InvalidTransition`, still SHIPPED | 3 / 3 | 3500 |
| 30 | `deliver(1)` | DELIVERED | 3 / 3 | 3500 |
| 40 | `return_order(1)` | RETURNED | 5 / 5 | 5000 |

**Example 2, all or nothing:** An order for 1 pen and 3 books raises `OutOfStock`, and 5 pens stay available. An order for 5 pens and 2 books then succeeds as order 1.

**Example 3, a declined payment:** Order 1 is for 1 book. A wallet with 1199 cents is declined, and the order stays PENDING with its book held. A card with a limit of 1200 then succeeds and owes 1200. After `cancel(1)`, the card owes 0 and 2 books are available.

**Example 4, for the expiry follow-up:** Unpaid orders expire after 60 seconds. Ann orders 2 books at time 0. At time 59, Bob's order for 1 book raises `OutOfStock`. At time 60, Bob's order succeeds as order 2, and order 1 is CANCELLED.

## Constraints

The source gives no limits. This file uses these.

- Quantities, prices and charge amounts are positive integers. Booleans are refused.
- All data fits in memory, and it is lost when the program stops.
- Several threads may call the same shop.

## Variants

- **Two ways to code the status rules (from the source):** The interviewer looks at how the rules are coded. One form uses an enum with a lookup or a switch, and the other form uses state objects with a `transition()` method. Write both, and say when you would choose each one. The second form here is `state_for(status).transition(event)`.
- **Spoken version (from the source, reported for Azure IC4):** The interviewer asks short theory questions and wants little code. The topics are abstract class against interface, how polymorphism works, memory layout and the cost of a vtable, and what idempotency guarantees. The source advises you to prepare a definition of about two sentences for each topic.

## Follow-ups

The source gives the first two in general form. The concrete requirements in items 3 to 6 are mine.

1. The interviewer adds a new requirement during the round, and the design must absorb it.
2. The prompt turns into a system design question. How do the classes change when the shop runs on many servers?
3. An unpaid order must not hold units forever. Add `hold_seconds` and `expire_unpaid()`, which cancels overdue orders and returns their ids.
4. A customer's app sends the same order twice after a network error. Add a `request_id` to `place_order`, so that the second call returns the first order.
5. The payment provider times out, and the shop does not know whether the charge went through. What should happen?
6. How would you add email notices, or an order that ships in several parcels?

## Assumptions

- **Statuses:** The six statuses and six moves in the table are my choice, because the source does not list any.
- **When units are held:** Units are held when the order is placed. They leave the on-hand count when the order ships.
- **No partial orders:** If one product is short, the whole order fails and nothing is held.
- **Known products:** An unknown product raises `ValueError`. A known product with no stock raises `OutOfStock`.
- **Prices:** A later price change does not affect an order that already exists.
- **Order ids:** Ids are 1, 2, 3 and so on. A failed attempt does not use up an id. An unknown id raises `ValueError`.
- **Declined payment:** The order stays PENDING and keeps its units, so the customer can try another method.
- **Exact limits:** A charge equal to the wallet balance or to the remaining card limit is accepted.
- **Repeated charge:** A payment method that is charged twice for one order returns the first receipt and takes no more money. A different amount for the same order raises `ValueError`. Order ids are unique for each payment method.
- **Refund:** A refund covers the full charge and works once. If the refund call fails, the order and the stock stay unchanged.
- **Returns:** Returned units can be sold again at once. There is no deadline for a return.
- **Expiry limit:** An order expires when its age is equal to `hold_seconds` or greater. Without `hold_seconds`, orders never expire.
- **When expiry runs:** `place_order` and `pay` first cancel overdue orders. Until one of them or `expire_unpaid()` runs, an overdue order still shows as PENDING. The overdue orders stay cancelled even when the new order or the payment is then refused. The clock never goes backward.
- **Request ids:** Reusing a request id for a different customer or different items raises `ValueError`. A failed attempt does not record its request id.
- **Out of scope:** The cart, discounts, tax, shipping cost and login are left out. I would say so at the start of the round.
