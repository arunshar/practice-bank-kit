# u083: Shopping cart for food delivery or e-commerce

**Kind:** system-design | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** virtual onsite, system design | **Reported month:** May 2026 | **Mentions:** 1

**Source:** a reported Uber interview (May 2026). The candidate gave only a short name, "Uber Cart". The detailed scope below comes from the question card attached to that report. The cart section of m091 (Meta bank) and the stock hold section of b104 (ByteDance bank) supplied starting points for the answer.

## Problem

Design the cart service behind a product such as Uber Eats or an online store. A customer collects items in the cart, returns to it later, perhaps on another device, and then turns it into an order.

The design must cover six areas.

1. **Core operations:** A customer can add an item, change its quantity, remove it, view the cart, clear the cart and check out.
2. **Ownership:** A cart belongs to a signed-in user or to an anonymous session. When the anonymous customer signs in, the two carts must become one.
3. **Pricing:** Prices can change while an item sits in the cart. Decide which price the customer pays at checkout. The options to compare are a price locked for a time, the live price, and the effect of promotions.
4. **Inventory:** Explain how the cart talks to the inventory service. State the exact moment at which stock is reserved.
5. **Data model and API:** Define Cart, CartItem, and Price or Promotion. Merchant or Store is optional. Define calls such as AddItem, UpdateItem, RemoveItem, GetCart and Checkout.
6. **Architecture:** Choose the storage (Redis, a database, or both), the expiry times and the caching. Show how price changes and delisted items reach carts through asynchronous events. Explain idempotency and concurrency control.

Finish by defending the architecture and its trade-offs.

## Examples

The report gives no examples. The cases below were written for practice, and they make the main requirements concrete.

**Example 1, sign-in merge for one store:**

| Line | Anonymous cart | Account cart | Merged cart |
|---|---|---|---|
| Burger, extra cheese | 2 | 1 | 2 |
| Burger, plain | 1 | none | 1 |
| Fries | none | 3 | 3 |

Sending the same merge request twice must give the same merged cart.

**Example 2, price change:** Amounts are in cents.

| Time | Event | Required result |
|---|---|---|
| 12:00 | The customer adds one burger at 1000. | The cart shows 1000. |
| 12:05 | The store raises the price to 1100. | The next view shows 1100 and says that the price rose. |
| 12:06 | The customer opens the checkout page. | A quote for 1100 is valid until 12:16. |
| 12:08 | The store raises the price to 1200. | The quote does not change. |
| 12:10 | The customer places the order. | The customer pays 1100. |

**Example 3, two devices:** The phone and the laptop both hold cart version 7.

| Step | Event | Required result |
|---|---|---|
| 1 | The phone sets fries to 2. | The cart moves to version 8. |
| 2 | The laptop, still at version 7, removes the soda. | The lines differ, so both edits survive in version 9. |
| 3 | Both devices press Checkout at the same moment. | One order exists, and the other device is shown that order. |

## Constraints

- **Load:** The service must take a high request rate at low latency. The report gives no numbers, so propose them.
- **Durability:** The cart must be reliable and persistent.
- **Devices:** The same cart must appear on every device of the customer.
- **Money and stock:** Prices need a stated confirmation rule, and stock needs a stated reservation rule.
- **Time:** Uber design rounds last 45 or 60 minutes. The interviewer may add requirements in the middle, and the candidate should lead.

## Variants

The question itself names two forms, and the report does not say which one was used.

1. **Food delivery cart:** One cart belongs to one store. Many items have only an "available" flag, because a kitchen does not count its burgers.
2. **E-commerce cart:** One cart can hold items from many merchants, and each item has a counted stock.

Two nearby questions are separate entries in this bank:

- u016 asks for the classes of the cart and the pricing engine. It is a coding question.
- u071 asks for rider and driver matching, which starts after the order exists.

These variants were written for practice:

3. **Flash sale:** One item has 1,000 units, and 200,000 people try to add it within a minute.
4. **Group order:** Ten people edit one cart from ten phones, and one host pays.

## Follow-ups

The source shows no follow-up. The source gave no hint and no solution. These follow-ups were written for practice.

1. Why not keep carts only in Redis?
2. When do you reserve stock, and what would make you reserve it earlier?
3. A customer adds an item and the response is lost. How does a retry avoid adding it twice?
4. The payment provider times out during checkout. What happens to the cart, the stock and the price?
5. The service crashes halfway through merging an anonymous cart. What does the customer see?
6. A store changes 500 prices at once while 50,000 people have its carts open. What happens?
7. A coupon may be used 10,000 times in total and once per customer. How do you enforce both limits?
8. How would you support a group order?
9. How would you run the cart in several regions?
10. How would you handle one million concurrent checkouts?

## Assumptions

Each item resolves an open point with a stated choice. The numbers are planning assumptions, and they do not describe a real Uber system.

1. **Main form:** The answer designs the food delivery cart first and then shows what changes for e-commerce.
2. **Cart rule:** A customer has at most one active cart per store. One order contains items from one store.
3. **Traffic:** There are 10 million orders a day, and 20% arrive in the busiest hour. The design target is 3 times the average rate of that hour.
4. **Carts:** Customers edit 3 carts for each order. Each cart gets 5 edits and 20 views.
5. **Retention:** An account cart expires 30 days after its last edit. An anonymous cart expires after 7 days. About 30% of carts are anonymous.
6. **Price rule:** The cart shows live prices and promises nothing. The checkout page creates a quote that holds the total for 10 minutes.
7. **Stock rule:** Adding an item reserves nothing. Counted stock is held for 10 minutes when the customer places the order, before payment is authorized.
8. **Merge rule:** The merged cart holds the union of the lines and takes the larger quantity for a matching line.
9. **Scope:** The cart, quotes and checkout are in scope. The catalog, pricing rules, inventory, orders and payment are existing services, and we define their contracts.
10. **Payment:** An outside provider supports authorize, capture, void, status lookup and idempotency keys.
11. **Latency:** The 99th percentile target is 100 ms for a view and 150 ms for an edit. Checkout should finish within 2 seconds at the 95th percentile when the bank asks for no extra step.
12. **Availability:** The target is 99.99% for views and edits. Checkout prefers a refusal to a wrong charge.
13. **Limits:** A cart holds at most 100 lines and 99 units per line.
