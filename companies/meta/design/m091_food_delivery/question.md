# m091: Food ordering and delivery platform

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer, Product | **Level:** E5 target | **Round:** onsite, AI-enabled system design | **Reported month:** May 2026 | **Mentions:** 1

**Source:** a reported Meta interview (May 2026). A trend table also lists the topic once, with the keywords ordering, dispatch and state.

## Problem

Design a service in the style of DoorDash. Customers order food, merchants prepare it, and drivers deliver it. The interviewer cares most about the choices you make and how well you defend them. The candidate remembered cart persistence and driver location updates as the main points of debate.

Cover three scenarios.

1. **Cart and checkout:** A customer reads menus, fills a cart and places an order. Decide how the cart is persisted.
   - Say whether the cart needs strong consistency.
   - Say which writes go to the database and which go to a cache.
   - Say how the cart follows the customer across devices and login sessions.
2. **Dispatch and fulfillment:** A high-level treatment is enough here.
   - Define the states of an order and the legal moves between them.
   - Show how a repeated request causes no second effect, and how every state change can be traced later.
3. **Driver location:** Drivers report their position at intervals, and customers watch the delivery in near real time.
   - Choose the update frequency and control write amplification, which is the number of stored writes that one report causes.
   - Handle hot keys, and choose a geographic index and a sharding scheme.
   - Choose between pushing updates and polling for them.

Produce four outputs.

- **Components:** Name the services, databases, caches, and queues or streams.
- **Data models:** Give Order, Cart, DriverLocation and MerchantMenu with their keys and indexes.
- **APIs:** Include operations such as AddToCart, Checkout, UpdateDriverLocation and GetOrderStatus.
- **Trade-offs:** Name two or three major ones and justify your side of each.

## Examples

The report gives no numeric example. It gives this sample order lifecycle as data:

```text
Created -> Paid -> Accepted -> PickedUp -> Delivered / Canceled
```

It also suggests an event log as one way to make the state changes traceable.

## Constraints

The report gives no traffic figures, so the candidate must propose them. It asks for these qualities:

- **Scale:** The system must survive the meal-time peak in orders and in location updates.
- **Reliability:** The design must cover degraded operation, retries and timeouts.
- **Consistency:** The design must state a separate consistency need for the cart, the order state and the location data.
- **Cost:** The design must name the largest storage and bandwidth costs and reduce them.
- **Time:** Design rounds are usually 45 minutes. In this report, more than 10 minutes went to setting up the environment.

## Variants

The sources show no variant of this question. The trend table entry has only a title and keywords, so it adds no different requirement.

Two nearby entries in this bank share parts of the design. They are separate questions: m095 (a taxi request offered to many drivers) and m092 (a message queue).

## Follow-ups

The sources show no follow-up beyond the prompts above. The source gave no hint and no solution.

The following practice follow-ups were written for this bank. They were not reported.

1. Two devices press Checkout on the same cart at the same moment. What happens?
2. The payment provider times out. Did the customer pay?
3. The customer cancels at the same instant that the merchant accepts. Who wins?
4. A stadium event puts thousands of drivers and orders into a few city blocks. What breaks first?
5. The live location cache loses a shard. What do customers and dispatch see?
6. One driver carries orders for three customers. What may each customer see?
7. How would you add scheduled orders?
8. How would you run the system in several regions?

## Assumptions

The report leaves these points open. This entry makes the following choices.

1. **Traffic:** The platform takes 10 million orders per day, and 20% of them arrive in the busiest hour.
2. **Drivers:** About 1 million drivers are online at the peak. About 800,000 of them are on a delivery.
3. **Scope:** Menu browsing, cart, checkout, order tracking and basic dispatch are in scope. Merchant onboarding, search ranking, ratings, refund policy and driver pay are out of scope.
4. **Cart rule:** A customer has at most one active cart per store, and one order contains items from one store.
5. **Payment:** An outside provider holds card data. It supports authorize, capture, void, status lookup and idempotency keys.
6. **Meaning of Paid:** Paid means that the payment is authorized. The money is captured after the merchant accepts.
7. **Cancellation:** A customer may cancel freely before Accepted. Support handles a later cancellation, and nobody can cancel after PickedUp. A failed handoff becomes a support case.
8. **Freshness:** A driver position on the customer screen should be under 10 seconds old in normal operation.
9. **Dispatch:** A simple nearest-driver offer is enough, because the report asks only for a high-level design.
10. **Market:** Each order belongs to one city market, and each market has one home region.
11. **AI use:** The round is labeled AI-enabled, but the answer must stand without an assistant.
