# b104: E-commerce platform

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE (one report is marked not USDS) | **Level:** experienced hire | **Round:** round 2, video interview | **Reported month:** Aug to Oct 2026 | **Mentions:** 2

**Source:** This is a reported ByteDance interview (Aug to Oct 2026). Only the topic and the keywords "order flow" and "inventory" were available. The scope below follows the standard form of the problem.

## Problem

Design the backend of an online shopping platform. Shoppers browse and search products, keep a cart, and place orders. The platform must hold stock for an order, hand the payment to an outside provider, and show the shopper what is happening to the order.

The standard scope has six parts:

1. The product catalog and product search.
2. The shopping cart.
3. Checkout and the order flow.
4. Inventory reservation.
5. The handoff to a payment provider.
6. Order status and order history.

The reported keywords point to the order flow and inventory, so expect the interviewer to spend most of the time there.

## Examples

The source shows no example. This small case was written for the bank, and it makes the central requirement concrete.

| Step | Event | Required result |
|---|---|---|
| 1 | One unit of SKU `K1` is left. | Available stock is 1. |
| 2 | Buyers A and B place an order for `K1` at the same moment. | One order holds the unit, and the other buyer is told that it is sold out. |
| 3 | Buyer A's app times out and sends the same request again. | Buyer A still has one order and is charged at most once. |
| 4 | Buyer A never pays. | The unit goes back on sale after a time limit. |

## Constraints

- The source gives no scale, latency target or availability target. Ask for them, or propose numbers and get agreement.
- The source does not say whether the platform has one seller or many. Ask.
- The source does not say whether the payment system itself is in scope. Ask.
- The design round may last 45 to 60 minutes. Some reported rounds gave a design part only 10 to 15 minutes.

## Variants

The source shows no variant. These variants were written for practice.

1. **Flash sale:** One SKU has 10,000 units, and 1,000,000 buyers press the button within 10 seconds.
2. **Many sellers in one cart:** One checkout holds items from several sellers, and each seller ships separately.
3. **Order service only:** The interviewer gives you 15 minutes and asks only for the order flow and inventory.
4. **Live shopping:** A host shows a product in a live stream, so traffic for one SKU rises within seconds and without warning.

## Follow-ups

The source shows no follow-up. These follow-ups were written for practice.

1. How do you stop overselling when many buyers want the last unit?
2. The payment provider times out. Did the buyer pay, and what do you do next?
3. A payment succeeds just as the reservation expires. What happens?
4. An order has three SKUs on three database shards, and the third is sold out. How do you undo the first two?
5. When should stock be deducted: at add to cart, at order, or at payment?
6. The price changes between the cart and the payment. Which price does the buyer pay?
7. How does a seller list its orders when the order table is sharded by buyer?
8. How do you prevent one coupon from being used twice?
9. How would you run the platform in several regions?
10. How do you prove that no money or stock went missing yesterday?

## Assumptions

Each item resolves an open point with a stated choice. The numbers are planning assumptions and do not describe any real ByteDance system.

1. **Focus:** The deep dives cover the order flow and inventory. Catalog, search and cart get a short treatment.
2. **Sellers:** The platform is a marketplace with many sellers. One checkout can hold items from several sellers.
3. **Payment scope:** An outside provider handles cards and authorization. We own the payment record, the callbacks, refunds and reconciliation.
4. **Shoppers:** There are 50 million daily active users. Each one makes 20 product views, 5 searches and 2 cart writes a day.
5. **Orders:** There are 5 million orders a day with 2 lines each. The system must accept 10,000 orders per second during a planned sale.
6. **Catalog:** There are 100 million products and 200 million SKUs. A SKU is one buyable version of a product, such as one size and color.
7. **Correctness:** The platform must not confirm more units than the stock record shows. It must not charge a buyer twice for one order.
8. **Staleness:** Product pages and search may be a few seconds old. Checkout must read the current price and stock.
9. **Stock hold:** Stock is held when the order is placed, for 15 minutes. Adding an item to the cart holds nothing.
10. **Latency:** The p99 target is 200 ms for a product page, 300 ms for search, and 1 second for placing an order. The last figure excludes the time the buyer spends on the payment page.
11. **Availability:** The target is 99.95% for browsing and for placing orders. When the two goals conflict, the order path prefers correctness and rejects the request.
12. **Out of scope:** Recommendations, ads, search ranking models, seller onboarding and delivery routing are out of scope.
