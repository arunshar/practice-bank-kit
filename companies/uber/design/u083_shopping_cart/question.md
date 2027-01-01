# u083: Shopping cart for food delivery or e-commerce

**Kind:** system-design | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** virtual onsite, system design | **Reported month:** Feb 2026 and May 2026 | **Mentions:** 2

**Source:** two reported Uber interviews (Feb 2026 and May 2026). In the May 2026 report the candidate gave only a short name, "Uber Cart", and the six areas below come from the question card attached to it. The Feb 2026 page is an onsite system design question with a full statement, and its frequency label is "single report". Its form stands under "Marketplace form" below. The cart section of m091 (Meta bank) and the stock hold section of b104 (ByteDance bank) supplied starting points for the answer.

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

**Marketplace form (Feb 2026):** A user browses products of many merchants. The key rule is that a user has at most one active cart for each merchant, so one user can have several active carts.

- **Operations:** The user adds an item, changes a quantity, removes an item and loads the current cart quickly. The user also hands one merchant's cart to checkout, where price and stock are checked for the last time.
- **Totals:** The cart response shows the lines, the subtotal, the fees and an estimated total.
- **Points that the interviewer examines:** You model one cart per merchant, and you handle edits that arrive at the same time from two devices or from retries. You choose the database and its indexes. You also decide whether the cart stores a copy of the price and the product details or reads them fresh each time.
- **First scope:** The first version covers users with an account, and the server keeps their carts. The merge of an anonymous cart, coupons, bundles, stock reservation and messages about abandoned carts are extensions.

## Examples

Examples 1 to 3 were written for practice, and they make the main requirements concrete. Example 4 uses the data of the Feb 2026 page.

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

**Example 4, one edit in the marketplace form (from the source):** The cart `c_1` of merchant `m_123` is at version 17. It holds 2 units of `sku_1` at 12.50, so the subtotal is 25.00.

| Request | Required result |
|---|---|
| Set the quantity of `sku_1` to 3, expecting version 17. | The cart moves to version 18, and the subtotal is 37.50. |
| Another device sends an edit that still expects version 17. | The server refuses the edit with 409 and returns the latest cart. |

## Constraints

- **Load:** The service must take a high request rate at low latency. The May 2026 report gives no numbers, so propose them. The Feb 2026 page gives the numbers in the next table.
- **Durability:** The cart must be reliable and persistent.
- **Devices:** The same cart must appear on every device of the customer.
- **Money and stock:** Prices need a stated confirmation rule, and stock needs a stated reservation rule.
- **Time:** Uber design rounds last 45 or 60 minutes. The interviewer may add requirements in the middle, and the candidate should lead.

**Numbers of the marketplace form (from the source):**

| Item | Value |
|---|---|
| Shoppers and carts | 10M daily shoppers and 50M active carts |
| Edits | 3 per shopper per day, with a peak of 20 times the average |
| Reads | 20 per shopper per day, with a peak of 10 times the average |
| Cart size | 5 items on average, at about 250 bytes each |
| Latency, 95th percentile | under 100 ms for a read and under 200 ms for an edit |
| Availability | 99.95% |
| Consistency | strong inside one merchant cart |
| Durability | an edit that was confirmed is never lost |

## Variants

The May 2026 card names forms 1 and 2, and the report does not say which one was used.

1. **Food delivery cart:** One cart belongs to one store. Many items have only an "available" flag, because a kitchen does not count its burgers.
2. **E-commerce cart:** One cart can hold items from many merchants, and each item has a counted stock.

Two nearby questions are separate entries in this bank:

- u016 asks for the classes of the cart and the pricing engine. It is a coding question.
- u071 asks for rider and driver matching, which starts after the order exists.

The Feb 2026 page reports form 3.

3. **Marketplace cart:** One user has one active cart per merchant, as in form 1, and the items have SKUs with counted stock. The interviewer may ask for tables and indexes.

These variants were written for practice:

4. **Flash sale:** One item has 1,000 units, and 200,000 people try to add it within a minute.
5. **Group order:** Ten people edit one cart from ten phones, and one host pays.

## Follow-ups

Follow-ups 11 to 16 come from the Feb 2026 page. Follow-ups 1 to 10 were written for practice, because the May 2026 report shows none.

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
11. A page ranks products by their average rating for the last hour, the last day or any other period. How do you build it?
12. Write the tables, keys and indexes. How does the database itself prevent a second active cart for the same user and merchant?
13. Does the cart store a copy of the price, title and image, or does it read them fresh?
14. Many edits hit one cart at the same time, and version conflicts become common. What do you change?
15. Do you split the data by user or by cart?
16. What happens to carts that nobody opens again?

## Assumptions

Each item resolves an open point with a stated choice. The numbers are planning assumptions, and they do not describe a real Uber system.

1. **Main form:** The answer designs the food delivery cart first and then shows what changes for e-commerce.
2. **Cart rule:** A customer has at most one active cart per store. One order contains items from one store.
3. **Traffic:** These figures are the bank's own plan for the May 2026 form, and the Feb 2026 numbers stand under Constraints. There are 10 million orders a day, and 20% arrive in the busiest hour. The design target is 3 times the average rate of that hour.
4. **Carts:** Customers edit 3 carts for each order. Each cart gets 5 edits and 20 views.
5. **Retention:** An account cart expires 30 days after its last edit. An anonymous cart expires after 7 days. About 30% of carts are anonymous.
6. **Price rule:** The cart shows live prices and promises nothing. The checkout page creates a quote that holds the total for 10 minutes.
7. **Stock rule:** Adding an item reserves nothing. Counted stock is held for 10 minutes when the customer places the order, before payment is authorized.
8. **Merge rule:** The merged cart holds the union of the lines and takes the larger quantity for a matching line.
9. **Scope:** The cart, quotes and checkout are in scope. The catalog, pricing rules, inventory, orders and payment are existing services, and we define their contracts.
10. **Payment:** An outside provider supports authorize, capture, void, status lookup and idempotency keys.
11. **Latency:** The 99th percentile target is 100 ms for a view and 150 ms for an edit. This is stricter than the reported 95th percentile targets. Checkout should finish within 2 seconds at the 95th percentile when the bank asks for no extra step.
12. **Availability:** The target is 99.99% for views and edits, and the Feb 2026 page asks for 99.95%. Checkout prefers a refusal to a wrong charge.
13. **Limits:** A cart holds at most 100 lines and 99 units per line.
