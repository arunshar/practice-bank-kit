# c055: Shop stock and orders without overselling

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** full-time, Master's tag, 4 years of experience according to a comment | **Round:** Citadel Securities technical phone screen, second half of a 60-minute call | **Reported month:** Jul 2026 | **Mentions:** 1 | **Difficulty:** moderate

**Source:** a reported Citadel interview (Jul 2026). The report is tagged for the April to June 2026 season and was posted in July. One full report and one trend guide row describe the same interview, so the count is 1.

**Round context:** The first 30 minutes covered the resume, mainly its trading-related content, with close questions on technical challenges and optimizations. The design took the other 30 minutes. The candidate wrote no code and passed. They declined the onsite, but the recruiter described it. Two rounds design parts of two trading systems, a two-hour round implements the design, and the last round is behavioral.

## Problem

Design the part of an online shop that tracks stock and accepts orders. It exposes two operations.

1. **Query availability:** The caller names a product and learns whether it can be bought, or how many units can still be sold.
2. **Place an order:** A user asks for some quantity of a product. The service takes those units out of stock and records an order.

Many buyers may go after the same popular product at the same moment. The service must never sell units that it does not have, and it must never deduct the wrong amount.

The interviewer spent most of the time on contention for the same data. Be ready to propose more than one way to control concurrent writes and to compare them.

The question page also lists these areas to cover:

- The inputs, outputs and error codes of both operations.
- The entities to store, including products, stock and orders.
- The full path of an order request, for both success and failure.
- The way reads and writes scale.

## Examples

A read of one product:

```text
GET /inventory/sku_123

{"sku_id": "sku_123", "available": 42, "status": "IN_STOCK"}
```

An order for one unit:

```text
POST /orders
Idempotency-Key: <key made by the client>

{"user_id": "user_1", "sku_id": "sku_123", "quantity": 1}
```

A race to reason about: a product has one unit left, and two users each order one unit at the same instant. Exactly one order may succeed. This race is a practice example written for this bank.

## Constraints

- The report gives no numbers. The candidate is expected to state assumptions for them.
- State the number of products, the rate of availability queries and the rate of orders.
- State how many buyers may compete for one hot product.
- State whether an availability answer may be slightly out of date.
- State whether overselling is strictly forbidden.
- About 30 minutes are available, and the round is spoken.

## Variants

The source reports no variants. These three are practice variants written for this bank.

- **Scarce hot item:** 100,000 buyers want 1,000 units. Most requests must fail quickly.
- **Deep hot item:** 100,000 units are on sale and nearly every request should succeed. One stock row becomes the limit.
- **Basket order:** One order holds several products, and it must take all of them or none.

## Follow-ups

1. When is pessimistic concurrency control the right choice, and when is optimistic control better? Give the costs of each.
2. How do you handle heavy contention on one hot product?
3. How do the availability query and order placement relate when the read may be out of date?
4. What happens after a network timeout, a duplicate request or a failed database write?
5. How do you scale reads and writes when the request rate grows?

## Assumptions

The source leaves these points open. Each one is settled here with a stated choice.

- **Overselling:** It is strictly forbidden. A false "sold out" is allowed for a short time, but the service should keep it rare.
- **Stale reads:** An availability answer may be up to about one second old. Only order placement decides who gets a unit.
- **Catalog:** The shop has 1 million SKUs. A SKU is one sellable version of a product, such as one size and color.
- **Reads:** 200 million availability queries arrive per day, and the peak is ten times the average.
- **Orders:** 1 million orders arrive per day, and the normal peak is 50 times the average.
- **Hot product:** One SKU can receive 100,000 order attempts in ten seconds.
- **Order shape:** One order names one SKU with a quantity of at least 1 and at most 10. The basket variant relaxes this.
- **Payment:** An outside provider takes payment after the order exists. Units are held for 10 minutes while the user pays.
- **Region and location:** One region owns all writes, and all stock sits in one logical warehouse.
- **Out of scope:** Search, pricing, shipping, returns and the payment provider itself are not designed here.
